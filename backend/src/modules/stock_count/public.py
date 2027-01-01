"""Public contract of the stock_count module. Used by the purchasing module (Stock-Count 39), by the dashboard
(Stock-Count 73 and 74) and by main.py, which registers how the counts follow the change of the unit of an item
(Stock-Count 44)."""

# Consumption, for the purchasing module (Stock-Count 39, purchasing decisions 4 and 19)
from src.modules.stock_count.services.consumption import ItemConsumption, get_item_consumption

# The schemas of the sales of a cycle, answered as they are by the dashboard too (Stock-Count 74)
from src.modules.stock_count.schemas.cmv import (
    CycleSalesOut,
    DayRangeOut,
    SalesOverlapOut,
    SalesPostingOut,
    SalesReason,
)
from src.modules.stock_count.schemas.common import CodeRefOut

# The CMV of the closed cycles, for the dashboard (Stock-Count 74)
from src.modules.stock_count.services.cmv_reading import (
    CmvPath,
    CmvReading,
    CycleReading,
    CycleSalesReading,
    ItemFigures,
    get_cmv_reading,
)

# The complete counts and the days of sales of the cycles, for the dashboard (Stock-Count 73)
from src.modules.stock_count.services.cycle_reads import (
    ClosingRef,
    RecordedGroup,
    get_closing_items,
    get_closings,
    open_sales_window,
    sales_comparison_on,
    sales_window,
)
from src.modules.stock_count.services.item_replacement import stock_count_replacement
from src.modules.stock_count.services.sales_day import operational_day

__all__ = [
    "ItemConsumption",
    "get_item_consumption",
    "ClosingRef",
    "RecordedGroup",
    "get_closing_items",
    "get_closings",
    "open_sales_window",
    "operational_day",
    "sales_comparison_on",
    "sales_window",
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
    "stock_count_replacement",
]
