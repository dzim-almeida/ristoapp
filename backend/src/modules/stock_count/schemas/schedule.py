"""Schedule and overview (Stock-Count 03 §5)."""

import uuid
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict

from src.modules.stock_count.schemas.common import CodeRefOut, RefOut
from src.modules.stock_count.schemas.routines import ExecutionRefOut


class ScheduleQuery(BaseModel):
    """Default period: today to today + 6 (in the module's time zone)."""

    model_config = ConfigDict(extra="forbid")

    date_from: date | None = None
    date_to: date | None = None
    routine_id: uuid.UUID | None = None


class ScheduleItemOut(BaseModel):
    routine: RefOut
    scheduled_for: date
    scheduled_time: time
    kind: Literal["occurrence", "execution"]
    condition: Literal["planned", "today", "overdue"] | None  # occurrences only
    execution: ExecutionRefOut | None  # executions only
    responsible: RefOut
    modality: str
    can_start: bool
    blocked_by: CodeRefOut | None


class OverviewOut(BaseModel):
    today: date
    scheduled_today: int
    in_progress: int
    awaiting_validation: int
    completed_this_month: int
    overdue: int
    last_complete_count_at: datetime | None  # the cut of the last complete count, not reversed (R19)
