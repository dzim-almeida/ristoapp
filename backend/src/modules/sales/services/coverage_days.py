"""Which days the sales cover: the runs of days, what is missing in what was posted and how far the
status is covered (Sales 40 §6; decisions 264 and 265). Read only."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.sales.constants import MISSING_DAYS_BACK
from src.modules.sales.database import repository
from src.modules.sales.schemas.status import MissingDaysOut, MissingRangeOut
from src.modules.sales.services import clock

_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class SalesWindow:
    start: date  # inclusive
    end: date  # inclusive; before start = no day


def runs(days: Sequence[date]) -> tuple[SalesWindow, ...]:
    """Consecutive days together, in the order given (ascending)."""
    found: list[SalesWindow] = []
    for day in days:
        if found and found[-1].end + _DAY == day:
            found[-1] = SalesWindow(found[-1].start, day)
        else:
            found.append(SalesWindow(day, day))
    return tuple(found)


def _days(start: date, end: date) -> list[date]:
    return [start + n * _DAY for n in range((end - start).days + 1)]


async def missing_days(session: AsyncSession, ctx: TenantContext) -> MissingDaysOut:
    """The days with no confirmed posting and no mark, from the first day ever posted (at most
    MISSING_DAYS_BACK days ago) to the last posted one. Today and what comes after the last posting are
    not missing: they are late. Four queries, whatever the postings."""
    today = clock.operational_today()
    first = await repository.first_period_start(session, company_id=ctx.company_id)
    posted_until, _ = await repository.posting_status_figures(session, company_id=ctx.company_id)
    if first is None or posted_until is None:  # nothing posted, or all cancelled just now
        return MissingDaysOut(since=None, ranges=[], total_days=0)
    since = max(first, today - (MISSING_DAYS_BACK - 1) * _DAY)
    until = min(posted_until, today - _DAY)
    missing: list[date] = []
    if since <= until:
        covered: set[date] = set()
        for posting in await repository.postings_in_window(session, company_id=ctx.company_id, start=since, end=until):
            covered.update(_days(posting.period_start, posting.period_end))
        marks = await repository.closed_days_between(session, company_id=ctx.company_id, start=since, end=until)
        covered.update(mark.day for mark in marks)
        missing = [day for day in _days(since, until) if day not in covered]
    return MissingDaysOut(
        since=since,
        ranges=[
            MissingRangeOut(start=run.start, end=run.end, days=(run.end - run.start).days + 1)
            for run in reversed(runs(missing))
        ],
        total_days=len(missing),
    )


async def covered_until(session: AsyncSession, ctx: TenantContext, posted_until: date) -> date:
    """posted_until, moved forward while the next day is marked as without sales, up to today."""
    marks = await repository.closed_days_between(
        session, company_id=ctx.company_id, start=posted_until + _DAY, end=clock.operational_today()
    )
    covered = posted_until
    for mark in marks:  # by day
        if mark.day != covered + _DAY:
            break
        covered = mark.day
    return covered
