"""Bodies of the sales status and the rhythm (Sales 09 §5)."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from src.modules.sales.database.model import Rhythm


class SalesStatusOut(BaseModel):
    posted_until: date | None  # period_end of the last confirmed, not reversed posting; None without any
    last_confirmed_at: datetime | None
    rhythm: Rhythm
    today: date  # the server's UTC date, the reference of days_behind
    days_behind: int | None  # today - posted_until, never negative; None without any posting
    overdue: bool  # days_behind > rhythm days + tolerance (decision 30); False without any posting


class SettingsOut(BaseModel):
    rhythm: Rhythm


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rhythm: Rhythm
