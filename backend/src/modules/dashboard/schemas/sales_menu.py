"""The sales and menu section of the dashboard: `GET /dashboard/sales-menu` (Dashboard 04 §4 and §5).
The ranking follows the last closed cycle; the unit CMV of the menu is the current sheet and follows nothing."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

from src.modules.dashboard.schemas.cycle import CycleRef


class SalesMenuQuery(BaseModel):
    """`category` filters only the ranking: `all`, `resale` or the id of a recipe category (decision 18)."""

    model_config = ConfigDict(extra="forbid")

    category: str = "all"

    @field_validator("category")
    @classmethod
    def _known(cls, value: str) -> str:
        if value in ("all", "resale"):
            return value
        try:
            return str(uuid.UUID(value))
        except ValueError as error:
            raise ValueError("category must be all, resale or the id of a category") from error


class CategoryOption(BaseModel):
    id: uuid.UUID
    name: str


class RankingRow(BaseModel):
    rank: int  # 1 = most sold
    kind: Literal["recipe", "resale_item"]
    target_id: uuid.UUID  # recipe_id or item_id
    name: str
    quantity: Decimal  # portions or units, 3 places


class SalesCoverage(BaseModel):
    covered_days: int
    days: int
    gaps: list[str]  # SalesGap values
    missing_days: list[date]


class PerformanceState(StrEnum):
    READY = "ready"  # every day covered by whole postings
    PARTIAL = "partial"  # some posting crosses the edge or some day has none, but there are sales to show
    NO_SALES = "no_sales"  # no whole posting in the cycle: "Usa vendas, mas nenhuma no ciclo"
    NO_WINDOW = "no_window"  # two closings on the same operational day: the cycle has no sales day


class SalesPerformance(BaseModel):
    state: PerformanceState
    coverage: SalesCoverage | None  # None with no_window
    counted_postings: int
    left_out_postings: int  # postings that cross an edge of the cycle window (decision 16)
    total_groups: int  # distinct dishes and resale items with sales (after the filter)
    top: list[RankingRow]  # the 5 most sold
    bottom: list[RankingRow]  # the 5 least sold with sales, least first; empty when total_groups <= 5
    dishes_without_sales: int | None  # "N fichas ativas sem venda no ciclo"; None without full coverage or in "resale"


class MenuRow(BaseModel):
    recipe_id: uuid.UUID
    code: str
    name: str
    category_name: str
    cost_per_portion: Decimal
    menu_price: Decimal
    profit: Decimal  # "Lucro líquido unitário"
    cmv_percent: Decimal  # 1 place
    health: Literal["profitable", "balanced", "alert"]
    missing_cost: bool  # an ingredient without a cost counted as zero (the recipe is in the counter)


class MenuCostsBlock(BaseModel):
    total_dishes: int  # active final dishes
    missing_cost_count: int  # recipes with an ingredient without an average cost (decision 99)
    dishes: list[MenuRow]  # the 5 highest CMV%


class SalesMenuOut(BaseModel):
    generated_at: datetime
    cycle: CycleRef | None  # the last closed cycle; None without any
    uses_sales: bool
    category: str  # the filter applied: "all", "resale" or the id
    category_options: list[CategoryOption]
    performance: SalesPerformance | None  # None when uses_sales is false (decision 42) or there is no closed cycle
    menu_costs: MenuCostsBlock
