"""Public contract of the sales module, read by the stock count (Sales 20; write-off decision 76).

Rules for this file, as in the other modules: expose functions and types, never ORM models;
functions exposed here never commit. The sales never write to the stock (count decision 118).
"""

from src.modules.sales.services.expected import (
    DayItem,
    ExpectedConsumption,
    SalesDay,
    SalesGap,
    SalesPeriod,
    SalesWindow,
    get_expected_consumption,
    get_sales_period,
)

__all__ = [
    "DayItem",
    "ExpectedConsumption",
    "SalesDay",
    "SalesGap",
    "SalesPeriod",
    "SalesWindow",
    "get_expected_consumption",
    "get_sales_period",
]
