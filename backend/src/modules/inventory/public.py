"""Public contract of the inventory module.

Other modules import from here and nowhere else in `inventory`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the inventory never imports another business module (tech-spec decision 5).

Used by the recipes module (Inventory 12 and 16), the production module (Inventory 14) and the
sales module (Inventory 24).
"""

from src.modules.inventory.database.model import MovementType, StockOrigin
from src.modules.inventory.normalization import clean_name, normalize_name
from src.modules.inventory.schemas.conservation_modes import (
    ShelfLifeOut,
    ShelfLifeUnit,
    check_shelf_life_hours,
    describe_shelf_life,
    shelf_life_out,
    to_hours,
)
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, StockLevel, Unit
from src.modules.inventory.services.conservation_modes import (
    ConservationModeInfo,
    ConservationModeUsage,
    ShelfLife,
    get_conservation_modes,
    register_usage_check,
)
from src.modules.inventory.schemas.lots import LotModeOut, LotRefOut, LotStatus, PortioningKind, PortionStatus
from src.modules.inventory.services.lots import (
    CreatedLot,
    LotAllocationInfo,
    LotInfo,
    LotRef,
    LotRequest,
    ReferenceAllocation,
    get_lots,
    get_reference_allocations,
    list_lots_to_use,
)
from src.modules.inventory.services.production_ledger import (
    InsufficientStockError,
    SeparatedStockInsufficientError,
    PostedLine,
    ProductionPosting,
    post_production_completion,
    post_production_loss,
)
from src.modules.inventory.services.resale import ResaleMark, mark_resale
# Reads for the stock count module (Inventory 27)
from src.modules.inventory.services.count_reads import (
    DailyLedgerTotal,
    EntryWindow,
    ItemPackageInfo,
    LedgerLineInfo,
    LedgerTotal,
    StockMarker,
    get_daily_ledger_totals,
    get_item_ledger_totals,
    get_item_packages,
    get_lines_since,
    get_period_ledger_totals,
    get_stock_markers,
    get_unlotted_balances,
    list_active_item_ids,
    list_countable_item_ids,
    lock_stock_items,
)
from src.modules.inventory.services.count_ledger import (
    CountBalanceNegativeError,
    CountLabelStateError,
    CountLine,
    CountLotLine,
    CountPosting,
    CountReversal,
    CountReversalBalanceError,
    CountReversalConflictError,
    CountReversalLabelError,
    CountSupersededError,
    CountSurplusWithoutCostError,
    PostedCountLine,
    ReversedCountLine,
    post_stock_count,
    reverse_stock_count,
)
from src.modules.inventory.database.model import LossCause
from src.modules.inventory.schemas.declared_losses import (
    DeclaredLossOut,
    DeclareLossRequest,
    UpdateLossRequest,
)
from src.modules.inventory.services.declared_losses import (
    DeclaredLossInfo,
    DeclaredLossRow,
    LossLine,
    LossRowFilters,
    LossWindow,
    cancel_declared_loss,
    declare_losses,
    get_declared_losses,
    list_declared_loss_actors,
    list_declared_loss_rows,
    register_declared_loss,
    update_declared_loss,
)
from src.modules.inventory.services.production_output import (
    EstimatedLine,
    EstimateLine,
    ProductionOutput,
    post_production_output,
)
from src.modules.inventory.services.separations import (
    SeparationCoverage,
    SeparationSuggestion,
    get_separation_coverage,
    suggest_lots_to_separate,
)
from src.modules.inventory.services.reservations import (
    FreeStock,
    InsufficientFreeStockError,
    ReservationLine,
    ReservationRequest,
    StockReference,
    StockShortage,
    get_free_stock,
    release_reservations,
    reserve_stock,
)
from src.modules.inventory.services.semi_prepared import (
    InventoryContractError,
    SemiPreparedNameTakenError,
    SemiPreparedRequest,
    create_semi_prepared,
    rename_semi_prepared,
    set_semi_prepared_status,
)
from src.modules.inventory.services.stock_items import StockItemInfo, get_stock_items, search_item_ids
# Operational mode (Inventory 22): the reads the device makes, by TenantContext, and its writes,
# which take the device_id. Implementation in the services; this file only re-exports.
from src.modules.inventory.schemas.categories import CategoryOptionOut
from src.modules.inventory.schemas.items import ItemCookOut, ItemListOut, ListItemsQuery
from src.modules.inventory.schemas.labels import LabelPrintRequest, LotInputOut, LotLabelsOut, LotMovementOut
from src.modules.inventory.schemas.kitchen_movements import KitchenMovementOut
from src.modules.inventory.schemas.lots import (
    AnyLotListOut,
    AnyLotOut,
    ListLotsQuery,
    LotByCodeQuery,
    LotCookListOut,
    LotCookOut,
    LotListOut,
    LotOut,
    LotsSummaryOut,
)
from src.modules.inventory.services.kitchen_movements import list_kitchen_movements
from src.modules.inventory.schemas.separations import (
    ExpiredLossRequest,
    ListSeparationsQuery,
    ReturnRequest,
    ReturnResultOut,
    SeparateRequest,
    SeparationGroupOut,
    SeparationResultOut,
    SeparationsSummaryOut,
)
from src.modules.inventory.services.categories import list_category_options
from src.modules.inventory.services.items import list_items
from src.modules.inventory.schemas.label_uses import (
    LabelInfoOut,
    LabelLeftoverOut,
    LabelLeftoverRequest,
    LabelQuery,
    LabelReturnOut,
    LabelReturnRequest,
    LabelUseOut,
    LabelUseRequest,
)
from src.modules.inventory.schemas.lots import LotPortionOut
from src.modules.inventory.schemas.movements import MovementQuantity
from src.modules.inventory.schemas.separations import PortionNumber
from src.modules.inventory.services.label_uses import (
    CountLabel,
    ExpiryAlert,
    LabelUseInfo,
    acknowledge_expiry_alert,
    get_count_labels,
    get_label,
    get_reference_label_uses,
    list_reference_uses,
    label_leftover,
    list_expiry_alerts,
    list_lot_uses,
    register_label_use,
    resolve_label,
    return_label,
    use_label,
)
from src.modules.inventory.services.labels import (
    get_lot_labels,
    list_lot_inputs,
    list_lot_movements,
    register_label_prints,
)
from src.modules.inventory.services.lots import (
    discard_lot,
    get_lot_by_code_out,
    get_lot_out,
    list_lots,
)
from src.modules.inventory.services.lots import get_summary as get_lots_summary
from src.modules.inventory.services.separations import get_summary as get_separations_summary
from src.modules.inventory.services.separations import (
    list_separations,
    register_expired_loss,
    return_separated,
    separate,
)
from src.modules.inventory.units import (
    base_unit_of,
    factor_to_base,
    format_quantity,
    is_compatible,
    round_to_base,
    to_base,
    to_display,
)

__all__ = [
    # Units and names: a recipe line converts and normalizes as the inventory does (decisions 11 and 13)
    "BaseUnit",
    "ItemKind",
    "StockLevel",
    "Unit",
    "base_unit_of",
    "clean_name",
    "factor_to_base",
    "format_quantity",  # messages of other modules speak quantities as the inventory (Production 01)
    "is_compatible",
    "round_to_base",  # the sales round the expected consumption as the stock does (Sales 20)
    "normalize_name",
    "to_base",
    "to_display",
    # Reads
    "StockItemInfo",
    "get_stock_items",
    "search_item_ids",
    # The item of a sub-recipe
    "InventoryContractError",
    "SemiPreparedNameTakenError",
    "SemiPreparedRequest",
    "create_semi_prepared",
    "rename_semi_prepared",
    "set_semi_prepared_status",
    # Reservations of a production order (Inventory 14)
    "StockOrigin",
    "StockReference",
    "ReservationLine",
    "ReservationRequest",
    "FreeStock",
    "StockShortage",
    "InsufficientFreeStockError",
    "reserve_stock",
    "release_reservations",
    "get_free_stock",
    # Ledger lines of a production order (Transactions 11)
    "PostedLine",
    "ProductionPosting",
    "InsufficientStockError",
    # Declared losses (Inventory 29)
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
    "register_declared_loss",
    "update_declared_loss",
    "post_production_completion",
    "EstimateLine",
    "EstimatedLine",
    "ProductionOutput",
    "post_production_output",
    "post_production_loss",
    # Ledger of validated counts (Inventory 28): the stock count module is the only writer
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
    # Totals of the ledger for the count report and the CMV (Stock-Count 18)
    "EntryWindow",
    "LedgerTotal",
    "get_item_ledger_totals",
    "get_period_ledger_totals",
    # By operational day, for the period CMV (Stock-Count 23)
    "DailyLedgerTotal",
    "get_daily_ledger_totals",
    "lock_stock_items",
    "post_stock_count",
    "reverse_stock_count",
    # Labels (Inventory 30): read inside an order, on the device and by the counts. The functions the
    # device calls commit, as its other writes (Inventory 22); use_label never does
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
    # The device batch of labels builds its operations with them (Operational 09)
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
    # Resale items (Inventory 24): the sales module marks one while pairing a product
    "ResaleMark",
    "mark_resale",
    # Conservation modes and shelf lives (Inventory 16): recipes and orders use the same periods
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
    # Lots of semi-prepared items (Inventory 17): created by the completion of an order and read by it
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
    # Separated stock (Inventory 18): what an order may consume, and what to read first
    "SeparatedStockInsufficientError",
    "SeparationCoverage",
    "SeparationSuggestion",
    "get_separation_coverage",
    "suggest_lots_to_separate",
    # Operational mode (Inventory 22)
    "list_lots",
    "get_lots_summary",
    "get_lot_out",
    "get_lot_by_code_out",
    "get_lot_labels",
    "list_lot_movements",
    "list_lot_inputs",
    "list_separations",
    "get_separations_summary",
    "list_items",
    "list_category_options",
    "separate",
    "return_separated",
    "register_label_prints",
    "discard_lot",
    "register_expired_loss",
    "ListLotsQuery",
    "LotByCodeQuery",
    "LotListOut",
    "AnyLotListOut",
    "AnyLotOut",
    "LotCookListOut",
    "LotCookOut",
    "ItemCookOut",
    # Movements of the kitchen (Inventory 33)
    "KitchenMovementOut",
    "list_kitchen_movements",
    "LotOut",
    "LotsSummaryOut",
    "LabelPrintRequest",
    "LotInputOut",
    "LotLabelsOut",
    "LotMovementOut",
    "ListSeparationsQuery",
    "SeparationGroupOut",
    "SeparationsSummaryOut",
    "SeparateRequest",
    "SeparationResultOut",
    "ReturnRequest",
    "ReturnResultOut",
    "ExpiredLossRequest",
    "ListItemsQuery",
    "ItemListOut",
    "CategoryOptionOut",
    # Reads for the stock count module (Inventory 27)
    "StockMarker",
    "ItemPackageInfo",
    "get_stock_markers",
    "get_unlotted_balances",
    "get_item_packages",
    "list_active_item_ids",
    "list_countable_item_ids",
]
