"""Bodies of the sales status, the missing days and the rhythm (Sales 09 §5; Sales 40 §5)."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from src.modules.sales.database.model import Rhythm


class SalesStatusOut(BaseModel):
    posted_until: date | None  # period_end of the last confirmed, not reversed posting; None without any
    last_confirmed_at: datetime | None
    rhythm: Rhythm
    today: date  # the operational day, the reference of days_behind
    days_behind: int | None  # days since the last covered day, never negative; None without any posting
    overdue: bool  # days_behind > rhythm days + tolerance (decision 30); False without any posting


class MissingRangeOut(BaseModel):
    start: date
    end: date
    days: int


class MissingDaysOut(BaseModel):
    since: date | None  # the first day looked at; None without any posting
    ranges: list[MissingRangeOut]  # the newest first
    total_days: int


class SettingsOut(BaseModel):
    rhythm: Rhythm


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rhythm: Rhythm
