"""Architecture rules of rules/backend-architecture.md, checked on the source code."""

import ast
import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
MODULES = sorted(p.name for p in (SRC / "modules").iterdir() if p.is_dir() and p.name != "__pycache__")


def _python_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)


def _imported_modules(path: Path) -> Iterator[tuple[int, str]]:
    """Absolute imports of a file as (line, dotted module path)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.lineno, node.module
            # `from src.modules.auth import public` imports the submodule itself
            for alias in node.names:
                yield node.lineno, f"{node.module}.{alias.name}"


def _where(path: Path, line: int) -> str:
    return f"{path.relative_to(SRC.parent).as_posix()}:{line}"


def test_core_never_imports_modules():
    violations = [
        f"{_where(path, line)} imports {name}"
        for path in _python_files(SRC / "core")
        for line, name in _imported_modules(path)
        if name == "src.modules" or name.startswith("src.modules.")
    ]

    assert violations == []


@pytest.mark.parametrize("module", MODULES)
def test_modules_import_each_other_only_through_public(module):
    violations = []
    for path in _python_files(SRC / "modules" / module):
        for line, name in _imported_modules(path):
            parts = name.split(".")
            if parts[:2] != ["src", "modules"] or len(parts) < 3 or parts[2] == module:
                continue
            # Only the other module's public contract (or names imported from it)
            if len(parts) > 3 and parts[3] != "public":
                violations.append(f"{_where(path, line)} imports {name}")

    assert violations == []


AUTH_SECURITY_API = {
    "AdminContext",
    "CompanyRole",
    "CurrentContext",
    "SecurityContext",
    "get_security_context",
    "require_roles",
}

# Spec 13 §6.6: what the team module uses to manage members
# Auth 16: reauthentication for sensitive actions (stock reversal)
AUTH_REAUTH_API = {"verify_user_password"}

# Auth 17: what the operational module uses (origin check, PIN hash, member able to operate)
AUTH_OPERATIONAL_API = {"get_active_member_by_user", "hash_password", "verify_origin", "verify_password"}

AUTH_MEMBERS_API = {
    "MemberInfo",
    "IssuedTemporaryPassword",
    "EmailStatus",
    "MemberStatusFilter",
    "MemberFilters",
    "MemberContractError",
    "EmailAlreadyInUseError",
    "MemberAlreadyVerifiedError",
    "get_email_status",
    "create_member_user",
    "get_member",
    "list_members",
    "count_active_members_by_role",
    "lock_active_admins",
    "update_member_role",
    "set_member_active",
    "update_member_profile",
    "reset_temporary_password",
    "delete_pending_member",
    "revoke_member_sessions",
}


def test_auth_public_contract_exposes_the_security_and_members_api():
    """Spec 13 · case 39; Auth 16; Auth 17."""
    public = importlib.import_module("src.modules.auth.public")

    assert set(public.__all__) == AUTH_SECURITY_API | AUTH_MEMBERS_API | AUTH_REAUTH_API | AUTH_OPERATIONAL_API
    for name in public.__all__:
        assert getattr(public, name) is not None


def test_auth_public_contract_exposes_no_model_nor_password_function():
    """Spec 13 · case 40: no module handles ORM models nor generates passwords (team decision 2).
    Auth 17 exposes hash_password and verify_password only for the operational PIN (decision 16)."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.auth.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]
    for forbidden in ("generate_temporary_password",):
        assert forbidden not in public.__all__
        assert not hasattr(public, forbidden)


# Inventory 12 §6.1: what the recipes module reads and writes in the inventory; Inventory 14:
# what the production module reserves
INVENTORY_PUBLIC_API = {
    # Reads for the stock count module (Inventory 27 §6.4)
    "StockMarker",
    "ItemPackageInfo",
    "get_stock_markers",
    "get_unlotted_balances",
    "get_item_packages",
    "list_active_item_ids",
    "list_countable_item_ids",
    # Ledger of validated counts (Inventory 28 §6.10)
    "CountBalanceNegativeError",
    "CountLabelStateError",
    "CountLine",
    "CountLotLine",
    "CountPosting",
    "CountReversal",
    "CountReversalBalanceError",
    "CountReversalConflictError",
    "CountReversalLabelError",
    "CountSupersededError",
    "CountSurplusWithoutCostError",
    "LedgerLineInfo",
    "MovementType",
    "PostedCountLine",
    "ReversedCountLine",
    "get_lines_since",
    "lock_stock_items",
    "post_stock_count",
    "reverse_stock_count",
    # Labels (Inventory 30 §6.9)
    "CountLabel",
    "ExpiryAlert",
    "LabelInfoOut",
    "LabelLeftoverOut",
    "LabelLeftoverRequest",
    "LabelQuery",
    "LabelReturnOut",
    "LabelReturnRequest",
    "LabelUseInfo",
    "LabelUseOut",
    "LabelUseRequest",
    "LotPortionOut",
    "MovementQuantity",
    "PortionNumber",
    "PortionStatus",
    "acknowledge_expiry_alert",
    "get_count_labels",
    "get_label",
    "get_reference_label_uses",
    "list_lots_to_use",
    "list_reference_uses",
    "label_leftover",
    "list_expiry_alerts",
    "list_lot_uses",
    "register_label_use",
    "resolve_label",
    "return_label",
    "use_label",
    # Resale items (Inventory 24 · case 18)
    "ResaleMark",
    "mark_resale",
    "BaseUnit",
    "ItemKind",
    "StockLevel",
    "Unit",
    "clean_name",
    "normalize_name",
    "StockItemInfo",
    "get_stock_items",
    "search_item_ids",
    "InventoryContractError",
    "SemiPreparedNameTakenError",
    "SemiPreparedRequest",
    "create_semi_prepared",
    "rename_semi_prepared",
    "set_semi_prepared_status",
    "base_unit_of",
    "factor_to_base",
    "format_quantity",  # Production 01 §6.9
    "is_compatible",
    "round_to_base",  # Sales 20
    "to_base",
    "to_display",
    # Stock-Count 22 D3: the reference of a write and the shortage of a check
    "StockOrigin",
    "StockReference",
    "StockShortage",
    # Transactions 11 §6.5 and Stock-Count 17: declared losses
    "LossCause",
    "DeclaredLossOut",
    "DeclareLossRequest",
    "UpdateLossRequest",
    "DeclaredLossInfo",
    "DeclaredLossRow",
    "LossLine",
    "LossRowFilters",
    "LossWindow",
    "cancel_declared_loss",
    "declare_losses",
    "get_declared_losses",
    "list_declared_loss_actors",
    "list_declared_loss_rows",
    # Stock-Count 18 §6.1: ledger totals for the count report and the week CMV
    "EntryWindow",
    "LedgerTotal",
    "get_item_ledger_totals",
    "get_period_ledger_totals",
    # Stock-Count 23 §6.1: by operational day, for the period CMV
    "DailyLedgerTotal",
    "get_daily_ledger_totals",
    "register_declared_loss",
    "update_declared_loss",
    "EstimateLine",
    "EstimatedLine",
    "ProductionOutput",
    "post_production_output",
    # Inventory 16 §6.6: conservation modes and shelf lives
    "ConservationModeInfo",
    "ConservationModeUsage",
    "ShelfLife",
    "ShelfLifeOut",
    "ShelfLifeUnit",
    "check_shelf_life_hours",
    "describe_shelf_life",
    "get_conservation_modes",
    "register_usage_check",
    "shelf_life_out",
    "to_hours",
    # Inventory 17 §6.6 and production decision 93 C: lots for the production orders
    "CreatedLot",
    "LotAllocationInfo",
    "LotInfo",
    "LotModeOut",
    "LotRef",
    "LotRefOut",
    "LotRequest",
    "LotStatus",
    "PortioningKind",
    "ReferenceAllocation",
    "get_lots",
    "get_reference_allocations",
    # Inventory 22: what the operational device reads and writes
    "list_lots",
    "get_lots_summary",
    "get_lot_out",
    "get_lot_by_code_out",
    "get_lot_labels",
    "list_lot_movements",
    "list_lot_inputs",
    "list_items",
    "list_category_options",
    "register_label_prints",
    "discard_lot",
    "ListLotsQuery",
    "LotByCodeQuery",
    "AnyLotListOut",
    "AnyLotOut",
    "LotCookListOut",
    "LotCookOut",
    "ItemCookOut",
    "KitchenMovementOut",
    "list_kitchen_movements",
    "LotListOut",
    "LotOut",
    "LotsSummaryOut",
    "LabelPrintRequest",
    "LotInputOut",
    "LotLabelsOut",
    "LotMovementOut",
    "ListItemsQuery",
    "ItemListOut",
    "CategoryOptionOut",
    # Inventory 37 · case 31: reads of today for the dashboard
    "CategoryPosition",
    "ExpiryRisks",
    "LevelCounts",
    "StockPosition",
    "get_expiry_risks",
    "get_level_counts",
    "get_stock_position",
    # Inventory 38 · case 15: the value at an instant
    "PositionAt",
    "get_stock_position_at",
    # Inventory 39 · case 23: declared losses of a period
    "CauseTotal",
    "DeclaredLossTotals",
    "get_declared_loss_totals",
}


def test_inventory_public_contract_exposes_the_recipes_api_and_no_model():
    """Inventory 12 · case 18; Inventory 14 · case 20; Transactions 11 · case 19; Inventory 22."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.inventory.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == INVENTORY_PUBLIC_API
    assert len(public.__all__) == len(INVENTORY_PUBLIC_API)
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


# Tech-spec 09 §6.1: what the production module reads of the recipes
RECIPES_PUBLIC_API = {
    "ProductionRecipe",
    "ProductionRecipeLine",
    "ProductionRecipeType",
    "ProductionShelfLife",  # Tech-spec 10 §6.4
    "TheoreticalCost",
    "get_production_recipes",
    "get_recipe_ids_in_category",
    "get_theoretical_costs",
    "ItemRecipeUse",  # Tech-spec 17
    "get_item_recipe_use",
    "conservation_mode_usage",  # Tech-spec 10 §6.5
    # Tech-spec 15: the recipe reads of the operational device
    "ListRecipesQuery",
    "RecipeCategoryOptionOut",
    "RecipeCookOut",  # Tech-spec 18
    "RecipeListOut",
    "RecipeOut",
    "get_recipe_out",
    "list_recipe_category_options",
    "list_recipes",
    # Tech-spec 20 · case 13: the unit CMV of the menu for the dashboard
    "DishRef",
    "MenuCosts",
    "MenuDish",
    "get_active_dishes",
    "get_menu_costs",
}


def test_recipes_public_contract_exposes_the_production_api_and_no_model():
    """Tech-spec 09 · case 09; Tech-spec 15."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.recipes.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == RECIPES_PUBLIC_API
    assert len(public.__all__) == len(RECIPES_PUBLIC_API)
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


# Production 17: what the operational device reads and writes (operational decision 51)
PRODUCTION_PUBLIC_API = {
    "get_order_out",
    "get_orders_summary",
    "list_orders",
    "preview_orders",
    "cancel_order",
    "complete_order",
    "open_orders",
    "CancellationRequest",
    "ClosedOrderOut",
    "CompletionRequest",
    "CreatedOrderOut",
    "OrderListOut",
    "OrderOut",
    "OrderPreviewOut",
    "OrderSelectionRequest",
    "OrdersQuery",
    "OrdersSummaryOut",
    "OrdersSummaryQuery",
    # Production 20: the reading inside an order, the cook's schemas and what the stock count reads
    "read_label",
    "AnyClosedOrderOut",
    "AnyOrderOut",
    "ClosedOrderCookOut",
    "OrderCookOut",
    "CompletedOrderCosts",
    "CountOrders",
    "EstimateWindow",
    "OrderRefInfo",
    "get_cancelled_loss_orders",
    "get_completed_order_costs",
    # Production 22 · case 21: the yield of a period, for the dashboard
    "YieldFilter",
    "YieldSummary",
    "get_yield_summary",
    "get_count_orders",
    "get_item_estimates",
}


def test_production_public_contract_exposes_the_operational_api_and_no_model():
    """Production 01 · case 25, revised by Production 17: only the operational module uses it."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.production.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == PRODUCTION_PUBLIC_API
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


# Sales 20: what the stock count reads of the sales (write-off decision 76)
SALES_PUBLIC_API = {
    "DayItem",
    "ExpectedConsumption",
    "SalesDay",
    "SalesGap",
    "SalesPeriod",
    "SalesWindow",
    "get_expected_consumption",
    "get_sales_period",
    # Sales 22 · case 18: what the dashboard reads
    "MenuGroup",
    "MenuKind",
    "MenuRanking",
    "Rhythm",
    "SalesStatusOut",
    "SalesTotal",
    "get_menu_ranking",
    "get_sales_status",
    "get_sales_totals",
}


# Stock-Count 29 §6.4: what the dashboard reads of the stock count
STOCK_COUNT_PUBLIC_API = {
    "CmvQuery", "CmvPeriodOut", "CmvDayOut", "CmvWindowOut", "CmvSeal", "CmvDayStatus", "CmvSpread",
    "CountReportOut", "ReportItemOut", "WeekCmvOut", "ReportBand",
    "CountRef", "CountPendings",
    "OPERATIONAL_DAY_START_HOUR", "DEFAULT_TIMEZONE", "CMV_PERIOD_MAX_DAYS", "operational_day", "keep_last_cut_per_day",
    "get_period_cmv", "get_count_report", "get_recent_counts", "get_count_pendings",
}  # fmt: skip


def test_stock_count_public_contract_exposes_the_readings_and_no_model():
    """Stock-Count 29 · case 11."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.stock_count.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == STOCK_COUNT_PUBLIC_API
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


def test_sales_public_contract_exposes_the_readings_and_no_model():
    """Sales 20 · §5.2."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.sales.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == SALES_PUBLIC_API
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]
