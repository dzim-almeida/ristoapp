"""GET /dashboard/dishes and /dashboard/dishes/chart: the cost, the CMV % and the sales of the dishes (Dashboard 04 §5)."""

import uuid
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from src.core.schemas import PaginationParams
from src.modules.dashboard.schemas.common import PeriodQuery, SearchText
from src.modules.recipes.public import Health


class DishIssue(StrEnum):
    """Why a dish has no CMV %."""

    MISSING_COST = "missing_cost"  # "Ficha sem custo"
    NO_PRICE = "no_price"  # "Sem preço próprio": a resale item sold without a value


class DishRowOut(BaseModel):
    kind: Literal["dish", "resale"]
    id: uuid.UUID  # recipe or stock item: where the row leads to
    name: str
    cost: Decimal | None  # R$ of one, 2 places
    cmv_percent: Decimal | None  # 1 place
    health: Health | None
    sold: Decimal | None  # units, 3 places; None without sales
    estimated: bool  # part of the sales had no recorded cost: today's was used
    issue: DishIssue | None


class DishChartOut(BaseModel):
    source: Literal["sales", "recipes"]  # recipes: today's cost and price, "com os valores das fichas de hoje"
    cycles: int  # of the period; 1 when open
    cycles_with_sales: int  # the ones whose quantities entered
    dishes: list[DishRowOut]
    dishes_total: int  # above len(dishes) only past the limit
    out_of_chart: int


class DishesSort(StrEnum):
    CMV_DESC = "-cmv_percent"
    CMV = "cmv_percent"
    COST_DESC = "-cost"
    SOLD_DESC = "-sold"
    NAME = "name"


class DishesQuery(PeriodQuery, PaginationParams):
    """Filters of GET /dishes. FastAPI takes a single query model, so it carries the period and the page too."""

    search: SearchText = None
    out_of_chart: bool = False  # only the ones without a CMV %
    sort: DishesSort = DishesSort.CMV_DESC
