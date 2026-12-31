"""The CMV by closed cycle (Stock-Count 30 §5; count decisions 85, 146 to 148). Admin only: it has money."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict

from src.modules.stock_count.schemas.common import CodeRefOut, RefOut


class CmvQuery(BaseModel):
    """Operational days, both ends included."""

    model_config = ConfigDict(extra="forbid")

    start: date
    end: date


class SalesReason(StrEnum):
    """Why a cycle has no CMV %, in the order of the answers (sales decisions 209, 216, 218 and 219)."""

    SALES_DAY_UNCONFIRMED = "sales_day_unconfirmed"  # one of the closings without a confirmed day
    EMPTY_WINDOW = "empty_window"  # no day of sales between the two confirmed days
    CROSSING_POSTING = "crossing_posting"  # a posting crosses one of the closings
    MISSING_DAYS = "missing_days"  # a day with no posting and not marked
    UNCONFIRMED_OVERLAP = "unconfirmed_overlap"  # a repeated period to declare
    MISSING_VALUE = "missing_value"  # a posting without value
    INCOMPLETE_VALUE = "incomplete_value"  # part of the products has no value and nobody confirmed the total (239)
    NO_REVENUE = "no_revenue"  # everything covered, and the revenue is zero (only days without sales)


class SalesPostingOut(BaseModel):
    id: uuid.UUID
    code: str  # "VD-2026-004"
    period_start: date
    period_end: date


class SalesOverlapOut(BaseModel):
    first: SalesPostingOut
    second: SalesPostingOut


class DayRangeOut(BaseModel):
    start: date
    end: date


class CycleSalesOut(BaseModel):
    """Why a cycle has or has no CMV % (sales decisions 206, 209, 216, 218, 219 and 221)."""

    start: date | None  # the day after the last day of sales of the opening closing
    end: date | None  # the last day of sales of the final closing
    reasons: list[SalesReason]  # every one, in the order of the enum; empty = there is a CMV %
    unconfirmed_closings: list[CodeRefOut]
    missing_days: list[DayRangeOut]
    crossing_postings: list[SalesPostingOut]
    overlaps: list[SalesOverlapOut]
    postings_without_value: list[SalesPostingOut]
    postings_incomplete_value: list[SalesPostingOut]  # to be confirmed in the detail of the posting
    covered_percent: Decimal | None  # of the revenue, with a recipe or a resale item; None without revenue


class PeriodSalesOut(BaseModel):
    """Only over the closed cycles with a reliable revenue: the same ones in every field (decision 222)."""

    cycles_used: int  # how many of `cycles` entered; 0 = every field below is None
    cmv: Decimal | None  # of the cycles used; differs from CmvCyclesOut.total when some are out
    revenue: Decimal | None  # of the cycles used
    cmv_percent: Decimal | None  # cmv over revenue, never a mean of percents
    covered_percent: Decimal | None  # of the revenue of the cycles used


class CycleEndOut(BaseModel):
    execution: CodeRefOut  # the closing
    cut_at: datetime
    day: date  # operational day of the cut (4 a.m., count decision 131)


class CyclePartsOut(BaseModel):
    """R$ that left the stock, by part (count decision 85); total = raw_counted − semi_produced +
    semi_out + losses − surpluses + adjustments + others."""

    raw_counted: Decimal
    semi_produced: Decimal
    semi_out: Decimal  # labels read and semi written off by a count
    losses: Decimal  # every waste line: cook, lot, discard and manual
    surpluses: Decimal
    adjustments: Decimal  # stock_adjustment (Inventory 40)
    others: Decimal  # production_use by hand, sale_consumption of the history


class CycleCompositionOut(BaseModel):
    """The CMV of a closed cycle as the report card shows it (Stock-Count 33):
    unexplained + sales + production + adjustments + losses + others − surpluses = total."""

    unexplained: Decimal  # raw_counted − semi_produced + N − sales: raw that left and nothing explains
    sales: Decimal | None  # what the sales expected of the raw items of the cycle; None without comparison
    production: Decimal  # semi_out − N: the semi that left (read and without reading); N, the one used in another semi
    adjustments: Decimal  # stock_adjustment (Inventory 40)
    losses: Decimal  # every waste line
    others: Decimal  # production_use by hand, sale_consumption of the history
    surpluses: Decimal  # count surpluses: they lower the CMV


class CycleRevisionOut(BaseModel):
    kind: Literal["reversal", "closing_reversed", "changed_since_validation"]
    at: datetime
    reason: str | None
    item: RefOut | None  # reversal and changed_since_validation: the stock item
    movement_type: str | None  # reversal: the type of the original line; changed: of the latest line
    value: Decimal | None  # reversal: R$ of the reversal line; changed: CMV now − CMV at the validation


class CycleOut(BaseModel):
    start: CycleEndOut
    end: CycleEndOut
    total: Decimal  # "CMV fechado" (146)
    parts: CyclePartsOut
    opening_value: Decimal  # S0, every item
    entries_value: Decimal  # C: purchases and initial balances
    closing_value: Decimal  # S1
    cost_adjustments_value: Decimal  # A: cost adjustment lines (Inventory 60), signed; out of the CMV (Stock-Count 42)
    stock_value: Decimal  # opening_value + entries_value + cost_adjustments_value: the stock of the cycle
    stock_cmv_percent: Decimal | None  # total / stock_value × 100, one place; None when stock_value <= 0
    composition: CycleCompositionOut
    partial_counts: int  # partial counts validated inside it: the screen explains the average cost (ADR-003 §3)
    revisions: list[CycleRevisionOut]  # oldest first; empty = never revised
    revenue: Decimal | None  # None while the comparison is off or not reliable
    cmv_percent: Decimal | None  # 2 places, idem
    sales: CycleSalesOut | None  # None while SALES_COMPARISON_ENABLED is off


class IncompleteCycleOut(BaseModel):
    start: CycleEndOut
    end: CycleEndOut
    missing_items: int  # items without a measurement at either closing; never a value (146)


class CmvCyclesOut(BaseModel):
    start: date
    end: date
    total: Decimal | None  # sum of the closed cycles inside; None without any
    cycles: list[CycleOut]  # closed and whole inside the period, oldest first
    incomplete: list[IncompleteCycleOut]
    sales: PeriodSalesOut | None  # None while it is off or without a closed cycle


class CycleItemOut(BaseModel):
    item_id: uuid.UUID
    name: str
    unit: str
    kind: str
    opening_value: Decimal
    entries_value: Decimal
    cost_adjustments_value: Decimal  # out of the CMV, signed (Stock-Count 42)
    closing_value: Decimal
    cmv: Decimal  # opening + entries + cost adjustments − closing
    parts: CyclePartsOut
    negative: bool  # cmv < 0: a surplus, shown as an alert, never blocking (T8)


class CycleDetailOut(CycleOut):
    items: list[CycleItemOut]  # every item with a line or a balance in the cycle, by name
