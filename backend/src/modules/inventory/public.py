"""Public contract of the inventory module.

Other modules import from here and nowhere else in `inventory`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the inventory never imports another business module (tech-spec decision 5).

Used by the recipes module (Inventory 12 and 16), the production module (Inventory 14) and the
sales module (Inventory 23).
"""

from src.modules.inventory.database.model import StockOrigin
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
from src.modules.inventory.schemas.lots import LotModeOut, LotRefOut, LotStatus, PortioningKind
from src.modules.inventory.services.lots import (
    CreatedLot,
    LotAllocationInfo,
    LotInfo,
    LotRef,
    LotRequest,
    ReferenceAllocation,
    get_lots,
    get_reference_allocations,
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
    ItemPackageInfo,
    StockMarker,
    get_item_packages,
    get_stock_markers,
    list_active_item_ids,
)
from src.modules.inventory.services.sales_ledger import (
    ReversedSaleLine,
    SaleReversal,
    SaleReversalConflictError,
    reverse_sale_posting,
    SaleConsumption,
    SaleConsumptionLine,
    SaleConsumptionRequest,
    SaleShortfallReason,
    post_sale_consumption,
    preview_sale_consumption,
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
from src.modules.inventory.schemas.items import ItemListOut, ListItemsQuery
from src.modules.inventory.schemas.labels import LabelPrintRequest, LotInputOut, LotLabelsOut, LotMovementOut
from src.modules.inventory.schemas.lots import ListLotsQuery, LotByCodeQuery, LotListOut, LotOut, LotsSummaryOut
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
    "post_production_completion",
    "post_production_loss",
    # Resale items (Inventory 24): the sales module marks one while pairing a product
    "ResaleMark",
    "mark_resale",
    # Ledger lines of a sale posting (Inventory 23): the sales module is the only writer
    "SaleShortfallReason",
    "SaleConsumptionRequest",
    "SaleConsumptionLine",
    "SaleConsumption",
    "preview_sale_consumption",
    "post_sale_consumption",
    # The whole sale posting is reversed, never a loose line (Transactions 18)
    "ReversedSaleLine",
    "SaleReversal",
    "SaleReversalConflictError",
    "reverse_sale_posting",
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
    "get_item_packages",
    "list_active_item_ids",
]
