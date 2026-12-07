"""The evolution by closed cycle: `GET /dashboard/count-history` (Dashboard 13 §5)."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from src.modules.dashboard.schemas.common import NoComparison, RevisionNote, Variation
from src.modules.dashboard.schemas.cycle import CycleRef


class HistoryCycle(BaseModel):
    cycle: CycleRef  # execution_id opens the cycle report; from_at/to_at for the shortcuts; revised_at
    value: Decimal  # CycleOut.total, R$ 2 places; may be negative
    is_last_cycle: bool  # the "último ciclo" badge
    variation: Variation | None  # over the adjacent previous cycle (decision 87)
    no_comparison: NoComparison | None
    revision: RevisionNote | None  # the "revisado em {data}" badge, with the reason (decision 84)


class CountHistoryOut(BaseModel):
    generated_at: datetime
    cycles: list[HistoryCycle]  # oldest first, at most SELECTOR_CYCLES (8)
