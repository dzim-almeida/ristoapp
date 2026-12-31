"""Bodies of the days without sales (Sales 26 §5)."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class ClosedDaysQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start: date
    end: date


class ClosedDaysRequest(BaseModel):
    """One day (start = end) or a run of days, all or nothing."""

    model_config = ConfigDict(extra="forbid")

    start: date
    end: date


class ClosedDayOut(BaseModel):
    day: date
    created_at: datetime
    created_by_name: str
