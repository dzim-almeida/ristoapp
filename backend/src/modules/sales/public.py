"""Public contract of the sales module, read by the stock count (Sales 28; write-off decision 76).

Rules for this file, as in the other modules: expose functions and types, never ORM models;
functions exposed here never commit. `sales_replacement` is for main.py alone (Sales 22). The sales never write to the stock (count decision 118).
"""

from src.modules.sales.services.expected import (
    ItemSales,
    PostingRef,
    SalesGap,
    SalesSummary,
    SalesWindow,
    get_sales_summaries,
)
from src.modules.sales.services.item_replacement import sales_replacement

__all__ = [
    "ItemSales",
    "PostingRef",
    "SalesGap",
    "SalesSummary",
    "SalesWindow",
    "get_sales_summaries",
    "sales_replacement",
]
