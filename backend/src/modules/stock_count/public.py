"""Public contract of the stock_count module. Used by the purchasing module (Stock-Count 39)."""

# Consumption, for the purchasing module (Stock-Count 39, purchasing decisions 4 and 19)
from src.modules.stock_count.services.consumption import ItemConsumption, get_item_consumption

__all__ = ["ItemConsumption", "get_item_consumption"]
