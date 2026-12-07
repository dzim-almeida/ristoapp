"""The header of the dashboard: GET /dashboard/context (Dashboard 01 §5)."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel

from src.modules.dashboard.schemas.period import PeriodMode, PeriodOut
from src.modules.stock_count.public import CmvSeal


class CountState(StrEnum):
    NONE = "none"  # no complete count validated
    SINGLE = "single"  # one cut day only: wait for the next complete count (decision 6)
    INTERVAL = "interval"  # at least two cut days: there is a closed interval


class ContextOut(BaseModel):
    generated_at: datetime  # the server clock, UTC
    today: date  # the operational day of generated_at
    requested_mode: PeriodMode
    mode: PeriodMode  # the one applied
    fell_back: bool  # last_interval asked, there is no usable interval: week applied
    period: PeriodOut
    comparison: PeriodOut | None
    seal: CmvSeal | None  # exact | prorated | estimated; None: no day with a CMV
    count_state: CountState
    awaiting_day: date | None  # last_interval asked with one cut day only: the day it closes (state E2)
    last_complete_count_at: datetime | None  # the cut of the last complete count, not reversed
    uses_sales: bool  # at least one valid posting, any date (decision 42)
