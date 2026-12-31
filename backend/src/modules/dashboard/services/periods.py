"""The period chosen and the options of its field (Dashboard 01 §4.3). `resolve` is the first step of every
route: it turns the parameters into cycles, with the light reads of the stock count."""

import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard import errors
from src.modules.dashboard.constants import COUNT_OPTIONS_MAX, MONTH_OPTIONS_MAX
from src.modules.dashboard.schemas.common import CountRefOut, IncompleteCountOut, PeriodKind, PeriodQuery
from src.modules.dashboard.schemas.periods import (
    CountOptionOut,
    CyclesOptionOut,
    ExcludedRunOut,
    MonthOptionOut,
    MonthsRangeOut,
    PeriodOut,
    PeriodsOut,
    PeriodStage,
    YearOptionOut,
)
from src.modules.dashboard.services import clock
from src.modules.dashboard.services.timeline import (
    Selection,
    Timeline,
    TimelineCycle,
    build_timeline,
    last_three_months,
    select_period,
)
from src.modules.stock_count.public import ClosingRef, get_closings


@dataclass(frozen=True, slots=True)
class Period:
    timeline: Timeline
    selection: Selection


def count_ref(closing: ClosingRef) -> CountRefOut:
    return CountRefOut(id=closing.execution_id, code=closing.code, day=closing.day)


def _count(timeline: Timeline, count_id: uuid.UUID | None, field: str) -> ClosingRef:
    if count_id is None:
        raise errors.period_invalid(field)
    found = next((closing for closing in timeline.closings if closing.execution_id == count_id), None)
    if found is None:  # unknown, a partial count or another company's: never told apart
        raise errors.period_count_not_found()
    return found


def _select(timeline: Timeline, query: PeriodQuery) -> Selection:
    """The parameters the period needs, checked (§4.2)."""
    match query.period:
        case PeriodKind.CUSTOM:
            first = _count(timeline, query.first_count_id, "first_count_id")
            last = _count(timeline, query.last_count_id, "last_count_id")
            for closing, field in ((first, "first_count_id"), (last, "last_count_id")):
                if not closing.complete:
                    raise errors.period_invalid(field)
            if timeline.closings.index(first) >= timeline.closings.index(last):
                raise errors.period_invalid("last_count_id")
            return select_period(timeline, query.period, first=first, last=last)
        case PeriodKind.MONTH if query.month is None:
            raise errors.period_invalid("month")
        case PeriodKind.YEAR if query.year is None:
            raise errors.period_invalid("year")
    return select_period(timeline, query.period, month=query.month, year=query.year)


async def resolve(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> Period:
    timeline = build_timeline(await get_closings(session, ctx), clock.now_utc())
    return Period(timeline, _select(timeline, query))


# --- GET /periods ---------------------------------------------------------------------------------


def _run_out(run: tuple[TimelineCycle, ...]) -> ExcludedRunOut:
    ends = [run[0].start, *(cycle.end for cycle in run)]
    return ExcludedRunOut(
        cycles=len(run), start_day=ends[0].day, end_day=ends[-1].day,
        counts=[
            IncompleteCountOut(**count_ref(closing).model_dump(), missing_items=closing.missing_items)
            for closing in ends
            if not closing.complete
        ],
    )  # fmt: skip


def _days(selection: Selection, today: date) -> tuple[date | None, date | None]:
    if selection.cycles:
        return selection.cycles[0].start.day, selection.cycles[-1].end.day
    if selection.stage is PeriodStage.EMPTY:
        return None, None
    return (selection.open_from.day if selection.open_from else None), today


def _selected_out(selection: Selection, today: date) -> PeriodOut:
    start_day, end_day = _days(selection, today)
    first = selection.cycles[0].start if selection.cycles else selection.open_from
    last = selection.cycles[-1].end if selection.cycles else selection.open_from
    return PeriodOut(
        period=selection.period, stage=selection.stage, first_month=selection.first_month, last_month=selection.last_month,
        year=selection.year, start_day=start_day, end_day=end_day, cycles=len(selection.cycles),
        first_count=count_ref(first) if first else None, last_count=count_ref(last) if last else None,
        excluded=[_run_out(run) for run in selection.excluded],
    )  # fmt: skip


def _cycles_option(timeline: Timeline, size: int) -> CyclesOptionOut | None:
    chosen = timeline.closed[-size:]
    if not chosen:
        return None
    return CyclesOptionOut(cycles=len(chosen), start_day=chosen[0].start.day, end_day=chosen[-1].end.day)


def _months(timeline: Timeline) -> list[MonthOptionOut]:
    months = sorted({cycle.month for cycle in timeline.cycles}, reverse=True)
    counted = {month: timeline.in_months(month, month) for month in months[:MONTH_OPTIONS_MAX]}
    return [
        MonthOptionOut(
            month=month, cycles=sum(cycle.closed for cycle in cycles), excluded_cycles=sum(not cycle.closed for cycle in cycles)
        )
        for month, cycles in counted.items()
    ]


def _last_three(timeline: Timeline) -> MonthsRangeOut | None:
    months = last_three_months(timeline)
    if months is None:
        return None
    cycles = sum(cycle.closed for cycle in timeline.in_months(*months))
    return MonthsRangeOut(first_month=months[0], last_month=months[1], cycles=cycles)


def _years(timeline: Timeline) -> list[YearOptionOut]:
    years = [int(cycle.month[:4]) for cycle in timeline.closed]
    return [YearOptionOut(year=year, cycles=years.count(year)) for year in sorted(set(years), reverse=True)]


async def list_periods(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> PeriodsOut:
    period = await resolve(session, ctx, query)
    timeline = period.timeline
    closing_cycles = {cycle.end.execution_id for cycle in timeline.closed}
    since = timeline.last_complete
    return PeriodsOut(
        selected=_selected_out(period.selection, clock.today()),
        last_cycle=_cycles_option(timeline, 1),
        last_3_cycles=_cycles_option(timeline, 3),
        months=_months(timeline),
        last_3_months=_last_three(timeline),
        years=_years(timeline),
        open_since=since.day if since else None,
        counts=[
            CountOptionOut(
                **count_ref(closing).model_dump(), complete=closing.complete, closes_cycle=closing.execution_id in closing_cycles
            )
            for closing in reversed(timeline.closings[-COUNT_OPTIONS_MAX:])
        ],
    )
