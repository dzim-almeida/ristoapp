"""What `GET /dashboard/context` answers (Dashboard 01 §5)."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel

from src.modules.dashboard.schemas.cycle import CycleRef


class ClosingOut(BaseModel):
    execution_id: uuid.UUID
    code: str
    cut_at: datetime
    day: date
    complete: bool  # no item required by the closing is left without a measurement
    missing_items: int  # 0 when complete
    reversed: bool


class ContextOut(BaseModel):
    generated_at: datetime  # the server clock, UTC: the "Hoje" label (decision 95)
    cycles: list[CycleRef]  # the last closed cycles, newest first, at most SELECTOR_CYCLES; [] without any
    latest_closing: ClosingOut | None  # the newest validated closing, complete or not; None without any
