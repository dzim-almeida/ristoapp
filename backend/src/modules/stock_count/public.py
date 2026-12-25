"""Public contract of the stock_count module. Used by the purchasing module (Stock-Count 39) and by main.py,
which registers how the counts follow the change of the unit of an item (Stock-Count 44)."""

# Consumption, for the purchasing module (Stock-Count 39, purchasing decisions 4 and 19)
from src.modules.stock_count.services.consumption import ItemConsumption, get_item_consumption
from src.modules.stock_count.services.item_replacement import stock_count_replacement

__all__ = ["ItemConsumption", "get_item_consumption", "stock_count_replacement"]
