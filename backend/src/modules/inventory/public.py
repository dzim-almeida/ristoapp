"""Public contract of the inventory module.

Other modules import from here and nowhere else in `inventory`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the inventory never imports another business module (tech-spec decision 5).
"""

from src.modules.inventory.normalization import clean_name, normalize_name
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, StockLevel, Unit
from src.modules.inventory.services.semi_prepared import (
    InventoryContractError,
    SemiPreparedNameTakenError,
    SemiPreparedRequest,
    create_semi_prepared,
    rename_semi_prepared,
    set_semi_prepared_status,
)
from src.modules.inventory.services.stock_items import StockItemInfo, get_stock_items, search_item_ids
from src.modules.inventory.units import base_unit_of, factor_to_base, is_compatible, to_base, to_display

__all__ = [
    # Units and names: a recipe line converts and normalizes as the inventory does (decisions 11 and 13)
    "BaseUnit",
    "ItemKind",
    "StockLevel",
    "Unit",
    "base_unit_of",
    "clean_name",
    "factor_to_base",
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
]
