"""Schemas of the overview and of the responsibles list (Stock-Count 03 §4, 53 §5)."""

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class OverviewOut(BaseModel):
    today: date
    in_progress: int
    awaiting_validation: int
    completed_this_month: int
    last_complete_count_at: datetime | None  # the cut of the last complete count, not reversed (R19)


class ResponsibleOut(BaseModel):
    id: uuid.UUID  # the user's id: what responsible_id asks for
    name: str
    role: Literal["admin", "stockist", "cook"]  # cook: card only (remodeling decision 189)
