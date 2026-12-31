"""GET /dashboard/cmv: everything that comes from the cycles (Dashboard 02 §5). Money with 2 decimals and
percents with 1; a value carries its sign."""

import uuid
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from src.modules.dashboard.schemas.common import CountRefOut, IncompleteCountOut
from src.modules.inventory.public import LossReason
from src.modules.stock_count.public import (
    CodeRefOut,
    CycleSalesOut,
    DayRangeOut,
    SalesOverlapOut,
    SalesPostingOut,
    SalesReason,
)


class SummaryOut(BaseModel):
    cmv: Decimal | None  # None without a complete cycle
    stock_value: Decimal | None  # None without a complete count
    purchases_value: Decimal | None  # None only in an empty period
    losses_value: Decimal | None


class GroupRefOut(BaseModel):
    id: uuid.UUID
    name: str  # the current one; the recorded one when the group was deleted
    kind: Literal["regular", "preparations", "removed"]
    color_position: int | None  # None in "preparations" (fixed color) and "removed"


class StockGroupOut(BaseModel):
    group: GroupRefOut
    value: Decimal
    percent: Decimal | None


class StockOut(BaseModel):
    count: CountRefOut
    total: Decimal
    groups: list[StockGroupOut]  # every one, largest value first


class PathOut(BaseModel):
    """sales + production + losses + adjustments + unexplained = total."""

    sales: Decimal | None  # None: the screen uses the form without sales ("Saída sem registro")
    production: Decimal
    losses: Decimal
    adjustments: Decimal  # "Ajustes e outras saídas"; the screen hides a zero
    unexplained: Decimal
    total: Decimal


class LossCauseOut(BaseModel):
    cause: LossReason
    value: Decimal


class LossesOut(BaseModel):
    total: Decimal
    causes: list[LossCauseOut]  # without the zeros, largest first


class FlowOut(BaseModel):
    """opening + purchases + initial_balance + cost_adjustments + outside_change - closing = cmv.
    In "preparations": opening + initial_balance + produced + cost_adjustments + outside_change - left = closing."""

    opening_value: Decimal
    purchases_value: Decimal
    initial_balance_value: Decimal
    cost_adjustments_value: Decimal
    outside_change_value: Decimal  # what the stock changed in the cycles left out in the middle
    produced_value: Decimal | None  # preparations only
    left_value: Decimal | None  # preparations only
    closing_value: Decimal
    cmv: Decimal
    cmv_percent: Decimal | None  # of the CMV of the period


class GroupRowOut(FlowOut):
    group: GroupRefOut
    items: int
    in_block: bool  # shown in the Painel; the others are summed in `others`


class OtherGroupsOut(BaseModel):
    groups: int
    cmv: Decimal
    cmv_percent: Decimal | None


class OutsideGroupOut(BaseModel):
    group: GroupRefOut
    counts_in_cmv: bool
    purchases_value: Decimal


class GroupsOut(BaseModel):
    rows: list[GroupRowOut]  # every one: the "Por grupo" page uses the same list
    others: OtherGroupsOut | None
    total: FlowOut
    outside: list[OutsideGroupOut]  # out of the CMV, only the purchases
    outside_purchases_value: Decimal


class PeriodSalesStatus(StrEnum):
    OFF = "off"  # the comparison with the sales is off
    NEVER_POSTED = "never_posted"
    INCOMPLETE = "incomplete"
    COMPLETE = "complete"


class PeriodSalesOut(BaseModel):
    status: PeriodSalesStatus
    cycles: int
    cycles_with_quantities: int  # "Vendas" and the forecast exist
    cycles_with_revenue: int  # they enter the CMV %
    reasons: list[SalesReason]
    missing_days: list[DayRangeOut]
    missing_days_count: int
    unconfirmed_closings: list[CodeRefOut]
    crossing_postings: list[SalesPostingOut]
    overlaps: list[SalesOverlapOut]
    postings_without_value: list[SalesPostingOut]
    postings_incomplete_value: list[SalesPostingOut]
    ignored_products: int  # above zero: the "acima do previsto" may be larger than the real one
    missing_cost_products: int  # idem


class RatesOut(BaseModel):
    cmv_percent: Decimal | None  # of the revenue
    forecast_percent: Decimal | None  # of the revenue, the green line of the chart
    above_forecast_percent: Decimal | None  # of the CMV; negative = "abaixo do previsto"


class CycleResultOut(RatesOut):
    count: CountRefOut  # the one that ends the cycle
    start_day: date
    end_day: date
    days: int
    month: str
    previous: bool  # of the previous period: only in the chart
    excluded: bool  # one of its counts is incomplete
    missing_at: IncompleteCountOut | None  # the incomplete one; the final one when both are
    stock_value: Decimal | None  # None when the final count is incomplete
    cmv: Decimal | None  # None when excluded
    sales: CycleSalesOut | None  # the reasons of the cycle; None while the comparison is off


class SumResultOut(RatesOut):
    cycles: int
    stock_value: Decimal
    cmv: Decimal
    cycles_with_revenue: int
    cycles_with_quantities: int


class MonthResultOut(SumResultOut):
    month: str
    previous: bool


class ResultsOut(BaseModel):
    chart_by: Literal["cycle", "month"]
    chart_unit: Literal["percent", "money"]
    cycles: list[CycleResultOut]  # oldest first; empty when chart_by is "month"
    months: list[MonthResultOut]  # oldest first
    total: SumResultOut


class CmvOut(BaseModel):
    summary: SummaryOut
    stock: StockOut | None
    path: PathOut | None
    losses: LossesOut | None
    groups: GroupsOut | None
    sales: PeriodSalesOut | None
    results: ResultsOut | None
