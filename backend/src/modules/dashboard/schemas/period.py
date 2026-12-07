"""The period of the dashboard: the query every route takes and the resolved period (Dashboard 01 §5)."""

from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class PeriodMode(StrEnum):
    LAST_INTERVAL = "last_interval"
    DAY = "day"
    WEEK = "week"
    FORTNIGHT = "fortnight"
    MONTH = "month"
    CUSTOM = "custom"


class PeriodQuery(BaseModel):
    """`anchor`: any day inside the period, in day, week, fortnight and month (today without it).
    `start` and `end`: only in custom, both ends included."""

    model_config = ConfigDict(extra="forbid")

    mode: PeriodMode = PeriodMode.LAST_INTERVAL
    anchor: date | None = None
    start: date | None = None
    end: date | None = None


class PeriodOut(BaseModel):
    start: date  # operational day, included
    end: date  # operational day, included, never after today
    days: int
    is_partial: bool  # the calendar period (week, fortnight, month) is still open: end is today
    start_at: datetime  # UTC instant: `start` at 4 a.m. local; the shortcuts to other screens use [start_at, end_at)
    end_at: datetime  # UTC instant, excluded: the day after `end` at 4 a.m. local
