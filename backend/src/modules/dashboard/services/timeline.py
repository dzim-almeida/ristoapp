"""The cycles between the complete counts and which of them a period holds (Dashboard 01 §6). Pure: the counts
come from the stock count, and the segment of each cycle is the one of every read by dates."""

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from itertools import pairwise

from src.modules.dashboard.schemas.common import CountRefOut, IncompleteCountOut, PeriodKind
from src.modules.dashboard.schemas.periods import PeriodStage
from src.modules.stock_count.public import ClosingRef


def month_of(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def shift_month(month: str, by: int) -> str:
    index = int(month[:4]) * 12 + int(month[5:]) - 1 + by
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def count_ref(closing: ClosingRef) -> CountRefOut:
    return CountRefOut(id=closing.execution_id, code=closing.code, day=closing.day)


def incomplete_ref(closing: ClosingRef) -> IncompleteCountOut:
    return IncompleteCountOut(**count_ref(closing).model_dump(), missing_items=closing.missing_items)


def _months_in(first: str, last: str) -> int:
    return (int(last[:4]) - int(first[:4])) * 12 + int(last[5:]) - int(first[5:]) + 1


def months_before(first: str, last: str) -> tuple[str, str]:
    """The same number of months, right before these."""
    return shift_month(first, -_months_in(first, last)), shift_month(first, -1)


@dataclass(frozen=True, slots=True)
class TimelineCycle:
    start: ClosingRef
    end: ClosingRef
    segment: int  # the dates in (start cut, end cut], in the breaks of the timeline

    @property
    def closed(self) -> bool:
        return self.start.complete and self.end.complete

    @property
    def days(self) -> int:
        """From the day after the first count to the one of the last."""
        return (self.end.day - self.start.day).days

    @property
    def month(self) -> str:
        """The month with more days of the cycle; on a tie, the one it ends in (business view, decision 3).
        Two counts on one day: the month of that day."""
        days = Counter(month_of(self.start.day + timedelta(days=n)) for n in range(1, self.days + 1))
        return max(days, key=lambda month: (days[month], month), default=month_of(self.end.day))


@dataclass(frozen=True, slots=True)
class Timeline:
    closings: tuple[ClosingRef, ...]
    cycles: tuple[TimelineCycle, ...]
    now: datetime

    @property
    def breaks(self) -> tuple[datetime, ...]:
        """What every read by dates receives, always the same: cycle k is segment k, and what came after
        the last count is the last segment."""
        return (*(closing.cut_at for closing in self.closings), self.now)

    @property
    def closed(self) -> tuple[TimelineCycle, ...]:
        return tuple(cycle for cycle in self.cycles if cycle.closed)

    @property
    def last_complete(self) -> ClosingRef | None:
        return next((closing for closing in reversed(self.closings) if closing.complete), None)

    def in_months(self, first: str, last: str) -> tuple[TimelineCycle, ...]:
        return tuple(cycle for cycle in self.cycles if first <= cycle.month <= last)


@dataclass(frozen=True, slots=True)
class Selection:
    """The cycles of a period, what was left out of it and the period before it."""

    period: PeriodKind
    stage: PeriodStage
    segments: tuple[int, ...] = ()
    cycles: tuple[TimelineCycle, ...] = ()
    excluded: tuple[tuple[TimelineCycle, ...], ...] = ()  # runs of consecutive incomplete cycles
    previous: tuple[TimelineCycle, ...] = ()
    previous_is_whole: bool = False
    first_month: str | None = None
    last_month: str | None = None
    year: int | None = None
    open_from: ClosingRef | None = None  # the last complete count, when the period is open


def build_timeline(closings: Sequence[ClosingRef], now: datetime) -> Timeline:
    cycles = tuple(TimelineCycle(start, end, segment) for segment, (start, end) in enumerate(pairwise(closings), start=1))
    return Timeline(tuple(closings), cycles, now)


def _runs(cycles: Iterable[TimelineCycle]) -> tuple[tuple[TimelineCycle, ...], ...]:
    """The incomplete cycles, the consecutive ones together."""
    runs: list[list[TimelineCycle]] = []
    for cycle in cycles:
        if cycle.closed:
            continue
        if runs and runs[-1][-1].segment + 1 == cycle.segment:
            runs[-1].append(cycle)
        else:
            runs.append([cycle])
    return tuple(map(tuple, runs))


def _of_cycles(timeline: Timeline, period: PeriodKind, inside: Sequence[TimelineCycle]) -> Selection:
    """A period of cycles, `inside` in order with the incomplete ones: before it come as many complete ones."""
    chosen = tuple(cycle for cycle in inside if cycle.closed)
    if not chosen:
        return Selection(period, PeriodStage.EMPTY, excluded=_runs(inside))
    before = [cycle for cycle in timeline.cycles if cycle.segment < chosen[0].segment]
    previous = tuple(cycle for cycle in before if cycle.closed)[-len(chosen) :]
    return Selection(
        period, PeriodStage.CLOSED, segments=tuple(cycle.segment for cycle in chosen), cycles=chosen, excluded=_runs(inside),
        previous=previous, previous_is_whole=len(previous) == len(chosen) and previous == tuple(before[-len(chosen) :]),
    )  # fmt: skip


def _of_months(timeline: Timeline, period: PeriodKind, first: str, last: str, year: int | None = None) -> Selection:
    """The cycles of the months, and the same number of months before them."""
    inside = timeline.in_months(first, last)
    chosen = tuple(cycle for cycle in inside if cycle.closed)
    before = timeline.in_months(*months_before(first, last))
    previous = tuple(cycle for cycle in before if cycle.closed)
    whole = len(previous) == len(before) and len({cycle.month for cycle in previous}) == _months_in(first, last)
    return Selection(
        period, PeriodStage.CLOSED if chosen else PeriodStage.EMPTY, segments=tuple(cycle.segment for cycle in chosen),
        cycles=chosen, excluded=_runs(inside), previous=previous, previous_is_whole=whole, first_month=first, last_month=last,
        year=year,
    )  # fmt: skip


def _open(timeline: Timeline) -> Selection:
    """Since the last complete count, over the incomplete ones after it; without any, since ever."""
    start = timeline.last_complete
    if start is None:
        return Selection(PeriodKind.OPEN, PeriodStage.NO_COUNT, segments=tuple(range(len(timeline.closings) + 1)))
    index = timeline.closings.index(start)
    single = sum(closing.complete for closing in timeline.closings) == 1
    return Selection(
        PeriodKind.OPEN, PeriodStage.FIRST_COUNT if single else PeriodStage.OPEN,
        segments=tuple(range(index + 1, len(timeline.closings) + 1)),
        excluded=_runs(cycle for cycle in timeline.cycles if cycle.segment > index), previous=timeline.closed[-1:],
        open_from=start,
    )  # fmt: skip


def last_three_months(timeline: Timeline) -> tuple[str, str] | None:
    """The last month with a complete cycle and the two before it in the calendar."""
    last = max((cycle.month for cycle in timeline.closed), default=None)
    return (shift_month(last, -2), last) if last is not None else None


def select_period(
    timeline: Timeline, period: PeriodKind | None, *, month: str | None = None, year: int | None = None,
    first: ClosingRef | None = None, last: ClosingRef | None = None,
) -> Selection:  # fmt: skip
    """The cycles of the period asked (§6.3). None: the last cycle or, without a complete one, the open one.
    `month`, `year` and the two counts come checked by the caller."""
    if period is None:
        period = PeriodKind.LAST_CYCLE if timeline.closed else PeriodKind.OPEN
    match period:
        case PeriodKind.LAST_CYCLE | PeriodKind.LAST_3_CYCLES:
            chosen = timeline.closed[-1 if period is PeriodKind.LAST_CYCLE else -3 :]
            since = chosen[0].segment if chosen else 0
            return _of_cycles(timeline, period, [cycle for cycle in timeline.cycles if cycle.segment >= since])
        case PeriodKind.CUSTOM:
            opening, final = timeline.closings.index(first), timeline.closings.index(last)
            return _of_cycles(timeline, period, [cycle for cycle in timeline.cycles if opening < cycle.segment <= final])
        case PeriodKind.MONTH:
            return _of_months(timeline, period, month, month)
        case PeriodKind.LAST_3_MONTHS:
            months = last_three_months(timeline)
            return _of_months(timeline, period, *months) if months else _of_cycles(timeline, period, timeline.cycles)
        case PeriodKind.YEAR:
            return _of_months(timeline, period, f"{year:04d}-01", f"{year:04d}-12", year)
        case PeriodKind.OPEN:
            return _open(timeline)
