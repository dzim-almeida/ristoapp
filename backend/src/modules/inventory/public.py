"""Public contract of the inventory module.

Other modules import from here and nowhere else in `inventory`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the inventory never imports another business module (tech-spec decision 5).

Used by the recipes module (Inventory 12 and 16) and the production module (Inventory 14).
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
]
