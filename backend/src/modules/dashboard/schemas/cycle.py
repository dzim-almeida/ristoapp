"""The closed cycle as the dashboard names it (Dashboard 01 §5): the query that picks one and the reference."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class CycleQuery(BaseModel):
    """`cycle` is the execution id of the closing that ends the cycle (decision 97); without it, the newest."""

    model_config = ConfigDict(extra="forbid")

    cycle: uuid.UUID | None = None


class CycleRef(BaseModel):
    execution_id: uuid.UUID  # the closing that ends the cycle: the id the selector sends (decision 97)
    code: str  # "CT-0042", of the same closing
    start_day: date  # operational day of the start cut (4 a.m. local)
    end_day: date  # operational day of the end cut
    start_cut_at: datetime  # cycle.start.cut_at, UTC
    end_cut_at: datetime  # cycle.end.cut_at, UTC
    from_at: datetime  # start_cut_at + 1 µs: the `from` of the shortcuts to other screens
    to_at: datetime  # end_cut_at + 1 µs: the `to` of the shortcuts, excluded
    revised_at: datetime | None  # `at` of the newest revision of the cycle (decision 84); None: never revised
