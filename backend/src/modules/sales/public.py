"""Public contract of the sales module, read by the stock count (Sales 20; write-off decision 76)
and the dashboard (Sales 22).

Rules for this file, as in the other modules: expose functions and types, never ORM models;
functions exposed here never commit. The sales never write to the stock (count decision 118).
"""

from src.modules.sales.database.model import Rhythm
from src.modules.sales.schemas.status import SalesStatusOut
from src.modules.sales.services.expected import (
    DayItem,
    ExpectedConsumption,
    SalesDay,
    SalesGap,
    SalesPeriod,
    SalesTotal,
    SalesWindow,
    get_expected_consumption,
    get_sales_period,
    get_sales_totals,
)
from src.modules.sales.services.ranking import MenuGroup, MenuKind, MenuRanking, get_menu_ranking
from src.modules.sales.services.status import get_status as get_sales_status

__all__ = [
    "DayItem",
    "ExpectedConsumption",
    "SalesDay",
    "SalesGap",
    "SalesPeriod",
    "SalesWindow",
    "get_expected_consumption",
    "get_sales_period",
    # The dashboard (Sales 22)
    "MenuGroup",
    "MenuKind",
    "MenuRanking",
    "Rhythm",
    "SalesStatusOut",
    "SalesTotal",
    "get_menu_ranking",
    "get_sales_status",
    "get_sales_totals",
]
