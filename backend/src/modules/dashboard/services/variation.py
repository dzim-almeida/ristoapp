"""The variation of a value against the previous cycle, and the revision note (Dashboard 02 §6.2 and §6.4).
Pure: no I/O. Dashboard 13 reuses both."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from src.modules.dashboard.schemas.common import Direction, NoComparison, RevisionNote, Variation
from src.modules.stock_count.public import CycleOut

_CENT = Decimal("0.01")
_TENTH = Decimal("0.1")
_HUNDRED = Decimal(100)

NoPrevious = Literal["first_cycle", "not_adjacent"]


def make_variation(current: Decimal, previous: Decimal) -> Variation:
    """`change_percent` over the absolute previous value (a negative CMV is a surplus); with a zero previous
    there is no percent and the difference in R$ takes its place (decision 4). No tone: the CMV has no
    percent to judge (decision 82)."""
    difference = current - previous
    direction = Direction.UP if difference > 0 else Direction.DOWN if difference < 0 else Direction.FLAT
    if previous == 0:
        return Variation(
            previous=previous.quantize(_CENT), change_percent=None, difference=difference.quantize(_CENT), direction=direction
        )
    percent = (difference / abs(previous) * _HUNDRED).quantize(_TENTH, rounding=ROUND_HALF_UP)
    return Variation(previous=previous.quantize(_CENT), change_percent=percent, difference=None, direction=direction)


def compare(current: Decimal, previous: Decimal | None, no_previous: NoPrevious | None) -> tuple[Variation | None, NoComparison | None]:
    """Exactly one of the two answers is set: the variation, or why there is none."""
    if previous is None:
        return None, NoComparison(no_previous or NoComparison.FIRST_CYCLE)
    return make_variation(current, previous), None


def compare_losses(
    current: Decimal,
    previous: Decimal | None,
    *,
    without_value: int,
    previous_without_value: int | None,
    no_previous: NoPrevious | None,
) -> tuple[Variation | None, NoComparison | None]:
    """Losses: an old declaration without a cost in either cycle makes the sum incomplete, so there is no
    comparison, and that reason comes before the other two (decision 104)."""
    if without_value > 0 or (previous_without_value or 0) > 0:
        return None, NoComparison.WITHOUT_VALUE
    return compare(current, previous, no_previous)


def revision_note(cycle: CycleOut) -> RevisionNote | None:
    """The newest revision of the cycle (the list runs from the oldest to the newest)."""
    if not cycle.revisions:
        return None
    newest = cycle.revisions[-1]
    return RevisionNote(at=newest.at, reason=newest.reason, count=len(cycle.revisions))
