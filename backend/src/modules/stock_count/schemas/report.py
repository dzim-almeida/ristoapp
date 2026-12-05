"""The report of a validated count and its week CMV (Stock-Count 18 §5). Admin only: it has money."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel

from src.modules.stock_count.schemas.common import CodeRefOut, RefOut


class ReportBand(StrEnum):
    """Unexplained over the real consumption (write-off decision 73)."""

    GREEN = "green"
    AMBER = "amber"
    RED = "red"


class SemiReportOut(BaseModel):
    """Display unit; what left the semi-prepared item in the window, by way."""

    read: Decimal  # labels read, less the ones returned
    without_reading: Decimal  # written off by a count
    discarded: Decimal
    surplus: Decimal  # put back by a count


class ReportItemOut(BaseModel):
    """Quantities in the display unit, positive when they left; values in R$, 2 places."""

    item: RefOut  # the count item
    stock_item_id: uuid.UUID
    kind: str
    unit: str
    use: Literal["direct", "sub_recipe_only"] | None
    window_start: datetime | None  # the marker of the previous count of the item; None = since ever
    window_end: datetime
    real: Decimal
    real_value: Decimal
    estimated: Decimal  # the orders completed in the window
    estimated_value: Decimal
    expected: Decimal | None  # the sales; None without comparison
    expected_value: Decimal | None
    sales_gaps: list[str]
    losses: Decimal
    losses_value: Decimal
    unexplained: Decimal | None
    unexplained_value: Decimal | None
    unexplained_percent: Decimal | None
    band: ReportBand | None
    judged: bool  # False: direct use without sales to compare (count decision 118)
    semi: SemiReportOut | None
    cost_missing: bool


class WeekCmvOut(BaseModel):
    """From the previous cut to this one, in R$ (count decisions 85, 117 and 119)."""

    previous: CodeRefOut  # a complete count starts at the previous complete one (Stock-Count 31)
    start: datetime
    end: datetime
    previous_closing_day: date  # the day the previous count closes; the sales start the day after
    closed: bool  # both ends are complete counts
    raw_counted: Decimal
    semi_produced: Decimal
    semi_out: Decimal
    discards: Decimal
    surpluses: Decimal
    others: Decimal
    total: Decimal
    revenue: Decimal | None  # sales of the window, only when whole postings cover every day (135)
    cmv_percent: Decimal | None  # total / revenue x 100, 2 places; only with revenue > 0 and a closed week


class ReturnNotFoundOut(BaseModel):
    returned_by_name: str
    item: RefOut
    labels: int
    quantity: Decimal  # display unit


class CountReportOut(BaseModel):
    execution: CodeRefOut
    cut_at: datetime
    closing_day: date  # the day this count closes (Stock-Count 31)
    period_start: date | None  # complete count with a previous complete one: the day after it closes
    completeness: str
    missing_items: int
    week: WeekCmvOut | None  # None: no valid count before this one
    items: list[ReportItemOut]
    returns_not_found: list[ReturnNotFoundOut]
