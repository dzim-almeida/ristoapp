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
    # Catalogs matched by name, for the import of recipes (Inventory 68)
    "ItemCatalogEntry",
    "get_conservation_mode_catalog",
    "get_item_catalog",
    # The change of the unit of an item (Inventory 62 §6)
    "CountItemReplacedError",
    "ItemLineage",
    "NewItem",
    "RecipeChange",
    "ReplacedItem",
    "ReplacementBlock",
    "ReplacementChoices",
    "ReplacementHandler",
    "ReplacementPlan",
    "UnitConversion",
    "get_item_lineage",
    "hold_item_references",
    "register_replacement_handler",
    # Reads for the stock count module (Inventory 27 §6.4)
    "StockMarker",
    "ItemPackageInfo",
    "get_stock_markers",
    "get_unlotted_balances",
    "get_item_packages",
    "list_active_item_ids",
    "list_countable_item_ids",
    "list_cmv_countable_item_ids",
    "has_cmv_group",
    "ItemGroupRef",
    "get_item_groups",
    "get_group_refs",
    "list_countable_item_ids_of_groups",
    # Purchases, for the purchasing module (Inventory 54 §6.5)
    "PurchaseRequest",
    "PostedPurchase",
    "ReversedPurchase",
    "post_purchase_entry",
    "reverse_purchase_entry",
    # Ledger of validated counts (Inventory 28 §6.10)
    "CountBalanceNegativeError",
    "CountDiscard",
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
    "post_count_discards",
    "post_stock_count",
    "reverse_stock_count",
    # Labels (Inventory 30 §6.9)
    "CountLabel",
    "LabelExit",
    "LabelExitKind",
    "LabelInfoOut",
    "LabelQuery",
    "LabelUseOut",
    "LabelUseRequest",
    "LabelUseReversalRequest",
    "LotPortionOut",
    "MovementQuantity",
    "PortionNumber",
    "PortionStatus",
    "get_count_labels",
    "get_label",
    "get_label_exits",
    "list_lots_to_use",
    "list_lot_uses",
    "register_label_use",
    "resolve_label",
    "reverse_label_reading",
    "reverse_label_use",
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
    "SemiPreparedInUseError",  # Inventory 69
    "SemiPreparedNameTakenError",
    "SemiPreparedRequest",
    "claim_item_references",  # Inventory 69
    "create_semi_prepared",
    "delete_semi_prepared",  # Inventory 69
    "rename_semi_prepared",
    "set_semi_prepared_category",  # Tech-spec 20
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
    "LossLine",
    "declare_losses",
    # Stock-Count 18 §6.1: ledger totals for the count report and the week CMV
    "EntryWindow",
    "LedgerTotal",
    "get_item_ledger_totals",
    # Stock-Count 23 §6.1: by operational day, for the period CMV
    "register_declared_loss",
    "register_lot_loss",
    "post_order_loss",
    "OrderLoss",
    "LotLossRequest",
    "DiscardRequest",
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
    # Reads for the CMV by closings (Inventory 37 §6.2 and §6.3)
    "CycleLedgerTotal",
    "DatedReversal",
    "get_cycle_ledger_totals",
    "get_dated_reversals",
    # Reads for the purchasing module (Inventory 55)
    "ItemSupplierLink",
    "LastPurchase",
    "SupplierSummary",
    "get_item_supplier_links",
    "get_last_purchases",
    "get_supplier_summaries",
    # Losses by cause, for the dashboard (Inventory 71)
    "LossReason",
    "LossTotal",
    "get_loss_totals",
    # The two latest purchases of each item, for the dashboard (Inventory 72)
    "RecentPurchase",
    "get_recent_purchases",
    # Purchases by item and supplier, for the dashboard (Inventory 67)
    "PurchaseTotal",
    "SupplierLastPurchase",
    "get_purchase_totals",
    "get_supplier_last_purchases",
}


def test_inventory_public_contract_exposes_the_recipes_api_and_no_model():
    """Inventory 12 · case 18; Inventory 14 · case 20; Transactions 11 · case 19; Inventory 22."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.inventory.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == INVENTORY_PUBLIC_API
    assert len(public.__all__) == len(INVENTORY_PUBLIC_API)
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


# Inventory 37 §6.4 (count decision 149): the services that pass a date of the fact to ledger.append.
# One entry is not in the decision's list: post_production_output already dated its lines by the fact (tested
# in test_an_order_is_one_instant). It is kept here as a recorded divergence, not as a decision.
LEDGER_DATE_OF_THE_FACT = {
    ("movements.py", "stage_movement"),  # Entrada: the receipt (149); called by `create_movement` and the spreadsheet import
    ("movements.py", "stage_reversal"),  # reversal: the rule of Inventory 37 §6.1 (148)
    ("label_uses.py", "_reverse_reading"),  # the reversal of a reading takes the same rule (Inventory 38 §6.3); `reverse_label_use` and the contract `reverse_label_reading` call it
    ("count_ledger.py", "_write_part"),  # count: the cut
    ("count_ledger.py", "reverse_stock_count"),  # reversal of a count: its cut
    ("compensation.py", "stage_compensation"),  # Transactions 25 D4: the adjustment it corrects, or the reversal when later
    ("replacement.py", "stage_replacement"),  # both lines at the moment of the change (Inventory 62 §6.4)
    ("production_output.py", "post_production_output"),  # DIVERGENCE (Inventory 37 §6.4): lot.produced_at
}


class _DatedAppendFinder(ast.NodeVisitor):
    """Collects the enclosing function of each ledger.append(..., effective_at=...) of one file."""

    def __init__(self) -> None:
        self.scopes: list[str] = []
        self.found: set[str] = set()

    def _enter(self, node) -> None:
        self.scopes.append(node.name)
        self.generic_visit(node)
        self.scopes.pop()

    visit_FunctionDef = _enter
    visit_AsyncFunctionDef = _enter

    def visit_Call(self, node: ast.Call) -> None:
        func = node.func
        if (
            isinstance(func, ast.Attribute)
            and func.attr == "append"
            and isinstance(func.value, ast.Name)
            and func.value.id == "ledger"
            and any(keyword.arg == "effective_at" for keyword in node.keywords)
        ):
            self.found.add(self.scopes[-1] if self.scopes else "<module>")
        self.generic_visit(node)


def _ledger_calls_with_the_date_of_the_fact() -> set[tuple[str, str]]:
    """(file, function) of every ledger.append(..., effective_at=...) in the inventory services."""
    services = SRC / "modules" / "inventory" / "services"
    found: set[tuple[str, str]] = set()
    for path in _python_files(services):
        finder = _DatedAppendFinder()
        finder.visit(ast.parse(path.read_text(encoding="utf-8")))
        found.update((path.relative_to(services).as_posix(), scope) for scope in finder.found)
    return found


def test_only_the_named_paths_choose_the_date_of_the_fact():
    """Inventory 37 §6.4 (count decision 149). A new caller fails here: it decides whether its line
    has the date of the fact or the date of now."""
    assert _ledger_calls_with_the_date_of_the_fact() == LEDGER_DATE_OF_THE_FACT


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
    "recipe_replacement",  # Tech-spec 23
    # Tech-spec 24: cost, price and CMV % of the dishes
    "DishFinancials",
    "Health",
    "get_dish_financials",
    # Tech-spec 39: the CMV % and the band of any cost and price, for the dashboard
    "DishCmv",
    "dish_cmv",
    # Tech-spec 15: the recipe reads of the operational device
    "ListRecipesQuery",
    "RecipeCategoryOptionOut",
    "RecipeCookOut",  # Tech-spec 18
    "RecipeListOut",
    "RecipeOut",
    "get_recipe_out",
    "list_recipe_category_options",
    "list_recipes",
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
    # Production 20: the cook's schemas and what the stock count reads (the reading inside an order left in Production 22)
    "AnyClosedOrderOut",
    "AnyOrderOut",
    "ClosedOrderCookOut",
    "OrderCookOut",
    "CountOrders",
    "EstimateWindow",
    "OrderRefInfo",
    "get_cancelled_loss_orders",
    "get_count_orders",
    "get_item_estimates",
    # Production 27: semi-prepared items used in other ones, for the dashboard
    "NestedSemiUse",
    "get_nested_semi_use",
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
    # How much each dish sold, for the dashboard (Sales 44)
    "DishSales",
    "WindowDishSales",
    "get_dish_sales",
    "get_posted_days",
    "ItemSales",
    "PostingRef",
    "SalesGap",
    "SalesSummary",
    "SalesWindow",
    "get_sales_summaries",
    "sales_replacement",  # Sales 22: registered by main.py
}


def test_sales_public_contract_exposes_the_readings_and_no_model():
    """Sales 20 · §5.2."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.sales.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == SALES_PUBLIC_API
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


# Purchasing 01: nobody consumes the purchasing module (decision 7). Only main.py reads its public contract,
# to register how the purchases follow the change of the unit of an item (Purchasing 20)
PURCHASING_PUBLIC_API = {"purchasing_replacement"}


def test_purchasing_public_contract_only_registers_and_exposes_no_model():
    """Purchasing 01 · §3."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.purchasing.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == PURCHASING_PUBLIC_API
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


# Stock-Count 39: what the purchasing module reads of the stock count (purchasing decisions 4 and 19)
STOCK_COUNT_PUBLIC_API = {
    "ItemConsumption",
    "get_item_consumption",
    "stock_count_replacement",
    # The complete counts and the days of sales of the cycles, for the dashboard (Stock-Count 70)
    "ClosingRef",
    "RecordedGroup",
    "get_closing_items",
    "get_closings",
    "open_sales_window",
    "operational_day",
    "sales_comparison_on",
    "sales_window",
    # The CMV of the closed cycles, for the dashboard (Stock-Count 71)
    "CmvPath",
    "CmvReading",
    "CodeRefOut",
    "CycleReading",
    "CycleSalesOut",
    "CycleSalesReading",
    "DayRangeOut",
    "ItemFigures",
    "SalesOverlapOut",
    "SalesPostingOut",
    "SalesReason",
    "get_cmv_reading",
}


def test_stock_count_public_contract_exposes_the_readings_and_no_model():
    """Stock-Count 39 · §4; Stock-Count 44: the handler main.py registers; Stock-Count 70: the dashboard."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.stock_count.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == STOCK_COUNT_PUBLIC_API
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]


def test_the_dashboard_only_reads_and_nobody_reads_it():
    """Dashboard 01 · case 24: no contract of its own, no table, no commit and no SQL."""
    dashboard = SRC / "modules" / "dashboard"
    readers = [
        f"{_where(path, line)} imports {name}"
        for path in _python_files(SRC / "modules")
        if not path.is_relative_to(dashboard)
        for line, name in _imported_modules(path)
        if name.startswith("src.modules.dashboard")
    ]
    imported = {name for path in _python_files(dashboard) for _, name in _imported_modules(path)}

    assert readers == []
    assert not (dashboard / "public.py").exists() and not (dashboard / "database").exists()
    assert not {name for name in imported if name.startswith("sqlalchemy")} - {
        "sqlalchemy.ext.asyncio",
        "sqlalchemy.ext.asyncio.AsyncSession",
    }
    assert not [path for path in _python_files(dashboard) if ".commit(" in path.read_text(encoding="utf-8")]


# Inventory 52 §6.7 (Q3): the rest of the inventory uses suppliers only through services/supplier_bridge.py
SUPPLIER_FILES = {
    "database/supplier_model.py",
    "database/supplier_repository.py",
    "schemas/suppliers.py",
    "services/suppliers.py",
    "services/supplier_items.py",
    "services/supplier_bridge.py",
    "routers/suppliers.py",
}
SUPPLIER_MODULES = {
    "src.modules.inventory." + path.removesuffix(".py").replace("/", ".")
    for path in SUPPLIER_FILES
    if path != "services/supplier_bridge.py"
}


def test_inventory_uses_suppliers_only_through_the_bridge():
    """Inventory 52 · case 30."""
    inventory = SRC / "modules" / "inventory"
    violations = [
        f"{_where(path, line)} imports {name}"
        for path in _python_files(inventory)
        if path.relative_to(inventory).as_posix() not in SUPPLIER_FILES | {"public.py"}
        for line, name in _imported_modules(path)
        if name in SUPPLIER_MODULES
    ]

    assert not violations, "\n".join(violations)
    assert (inventory / "services" / "supplier_bridge.py").exists()
