"""Picking the closed cycle a section talks about (Dashboard 01 §6.2). Pure: no I/O."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from src.modules.dashboard import errors
from src.modules.dashboard.constants import SELECTOR_CYCLES
from src.modules.dashboard.schemas.cycle import CycleRef
from src.modules.stock_count.public import CycleSummary

_MICROSECOND = timedelta(microseconds=1)


@dataclass(frozen=True, slots=True)
class SelectedCycle:
    summary: CycleSummary
    previous: CycleSummary | None  # the closed cycle right before it; None: "Sem comparação"
    no_previous: Literal["first_cycle", "not_adjacent"] | None  # why `previous` is None; None when it exists


def pick_cycle(
    summaries: Sequence[CycleSummary], cycle_id: uuid.UUID | None, *, field: str = "cycle"
) -> SelectedCycle | None:
    """The cycle asked, or the newest without `cycle_id`; None when there is no closed cycle. Only the first
    SELECTOR_CYCLES can be chosen: the next one exists only as the `previous` of the last of them.
    `previous` is the next item only when it touches the cycle (no incomplete closing between them, D4).
    `field` names the query parameter in the 404 (Dashboard 02 has two: `cmv_cycle` and `losses_cycle`)."""
    if not summaries:
        if cycle_id is not None:
            raise errors.cycle_not_found(field)  # a cycle asked for, and no cycle to be found
        return None
    chosen = summaries[:SELECTOR_CYCLES]
    index = 0
    if cycle_id is not None:
        index = next((i for i, s in enumerate(chosen) if s.cycle.end.execution.id == cycle_id), -1)
        if index < 0:
            raise errors.cycle_not_found(field)
    summary = summaries[index]
    if index + 1 >= len(summaries):
        return SelectedCycle(summary, None, "first_cycle")
    older = summaries[index + 1]
    if summary.cycle.start.execution.id != older.cycle.end.execution.id:
        return SelectedCycle(summary, None, "not_adjacent")
    return SelectedCycle(summary, older, None)


def cycle_ref(summary: CycleSummary) -> CycleRef:
    """The reference of a cycle. `from_at` and `to_at` are the cuts plus 1 µs, so `[from_at, to_at)` is the
    window `(start cut, end cut]` (D6); the frontend passes them on as strings."""
    cycle = summary.cycle
    return CycleRef(
        execution_id=cycle.end.execution.id,
        code=cycle.end.execution.code,
        start_day=cycle.start.day,
        end_day=cycle.end.day,
        start_cut_at=cycle.start.cut_at,
        end_cut_at=cycle.end.cut_at,
        from_at=cycle.start.cut_at + _MICROSECOND,
        to_at=cycle.end.cut_at + _MICROSECOND,
        revised_at=cycle.revisions[-1].at if cycle.revisions else None,
    )
