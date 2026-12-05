"""What the sales expected of the stock, read by the stock count (Sales 20 §6.8; write-off decisions
60 to 62 and 75; count decisions 118, 133 and 135). Read only. Exposed by public.py.

A posting counts only when its whole period is inside the window. One that crosses an edge, or a
day no whole posting covers, leaves the window without comparison, with the reason. Postings that
overlap add up, with a warning.
"""

import uuid
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.sales.constants import SALES_PERIOD_MAX_DAYS
from src.modules.sales.database import repository
from src.modules.sales.database.model import SalePosting


class SalesGap(StrEnum):
    """Why sales cannot be compared in a window (write-off decisions 61 and 62)."""

    EMPTY_WINDOW = "empty_window"  # no whole day between the two counts
    CROSSING_POSTING = "crossing_posting"  # a posting starts or ends outside the window
    MISSING_DAYS = "missing_days"  # some day has no posting


@dataclass(frozen=True, slots=True)
class SalesWindow:
    start: date  # inclusive
    end: date  # inclusive


@dataclass(frozen=True, slots=True)
class ExpectedConsumption:
    item_id: uuid.UUID
    quantity: Decimal | None  # base unit; None when there is any gap
    gaps: tuple[SalesGap, ...]  # in the enum order; empty = comparable
    missing_days: tuple[date, ...]  # days no whole posting covers
    overlapping: bool  # whole postings overlap: they add up, with a warning


@dataclass(frozen=True, slots=True)
class DayItem:
    item_id: uuid.UUID
    quantity: Decimal  # base unit
    value: Decimal  # 2 places


@dataclass(frozen=True, slots=True)
class SalesDay:
    day: date
    covered: bool  # some whole posting covers it
    single_day: bool  # one or more one-day postings and no longer posting covers it
    items: tuple[DayItem, ...]  # expected of the day, by item id; empty unless single_day
    revenue: Decimal | None  # of the day, 2 places; None unless single_day and with values


@dataclass(frozen=True, slots=True)
class SalesPeriod:
    days: tuple[SalesDay, ...]  # every day of the window, in order
    gaps: tuple[SalesGap, ...]
    missing_days: tuple[date, ...]
    overlapping: bool
    revenue: Decimal | None  # whole window, 2 places; None with a gap or a posting without values


@dataclass(frozen=True, slots=True)
class _Reading:
    """The postings of one window, already judged."""

    whole: tuple[SalePosting, ...]
    days: tuple[date, ...]
    gaps: tuple[SalesGap, ...]
    missing_days: tuple[date, ...]
    overlapping: bool


def _days(window: SalesWindow) -> tuple[date, ...]:
    count = (window.end - window.start).days + 1
    return tuple(window.start + timedelta(days=n) for n in range(max(count, 0)))


def _read(window: SalesWindow, postings: list[SalePosting]) -> _Reading:
    days = _days(window)
    if not days:
        return _Reading(whole=(), days=(), gaps=(SalesGap.EMPTY_WINDOW,), missing_days=(), overlapping=False)
    touching = [p for p in postings if p.period_start <= window.end and p.period_end >= window.start]
    whole = tuple(p for p in touching if window.start <= p.period_start and p.period_end <= window.end)
    covering: dict[date, int] = defaultdict(int)
    for posting in whole:
        for day in _days(SalesWindow(posting.period_start, posting.period_end)):
            covering[day] += 1
    missing = tuple(day for day in days if day not in covering)
    gaps = []
    if len(whole) < len(touching):
        gaps.append(SalesGap.CROSSING_POSTING)
    if missing:
        gaps.append(SalesGap.MISSING_DAYS)
    return _Reading(
        whole=whole,
        days=days,
        gaps=tuple(gaps),
        missing_days=missing,
        overlapping=any(count > 1 for count in covering.values()),
    )


async def get_expected_consumption(
    session: AsyncSession, ctx: TenantContext, windows: Mapping[uuid.UUID, SalesWindow]
) -> dict[uuid.UUID, ExpectedConsumption]:
    """What the recipes expected each item to leave with the sales of its own window (write-off
    decisions 60 to 62). Every item asked gets an entry. Two queries, whatever the items."""
    real = [window for window in windows.values() if window.start <= window.end]
    postings: list[SalePosting] = []
    if real:
        postings = await repository.postings_in_window(
            session, company_id=ctx.company_id, start=min(w.start for w in real), end=max(w.end for w in real)
        )
    readings = {window: _read(window, postings) for window in set(windows.values())}
    wanted = {posting.id for reading in readings.values() if not reading.gaps for posting in reading.whole}
    requested: dict[tuple[uuid.UUID, uuid.UUID], Decimal] = {}
    for posting_id, item_id, quantity, _ in await repository.lines_of_postings(
        session, company_id=ctx.company_id, posting_ids=list(wanted), item_ids=list(windows)
    ):
        requested[posting_id, item_id] = quantity
    result = {}
    for item_id, window in windows.items():
        reading = readings[window]
        quantity = None
        if not reading.gaps:
            quantity = sum((requested.get((p.id, item_id), Decimal(0)) for p in reading.whole), Decimal(0))
        result[item_id] = ExpectedConsumption(
            item_id=item_id,
            quantity=quantity,
            gaps=reading.gaps,
            missing_days=reading.missing_days,
            overlapping=reading.overlapping,
        )
    return result


def _revenue(postings: list[SalePosting] | tuple[SalePosting, ...]) -> Decimal | None:
    if any(posting.total_revenue is None for posting in postings):
        return None
    return sum((posting.total_revenue for posting in postings if posting.total_revenue is not None), Decimal("0.00"))


def check_window(window: SalesWindow) -> None:
    """A window out of order or longer than SALES_PERIOD_MAX_DAYS is the caller's mistake."""
    if window.start > window.end:
        raise ValueError("the window must be in order")
    if (window.end - window.start).days + 1 > SALES_PERIOD_MAX_DAYS:
        raise ValueError(f"the window may have up to {SALES_PERIOD_MAX_DAYS} days")


async def get_sales_period(session: AsyncSession, ctx: TenantContext, window: SalesWindow) -> SalesPeriod:
    """Coverage, revenue and, where postings are of a single day, each day (count decisions 133 and 135).
    A window out of order or longer than SALES_PERIOD_MAX_DAYS is the caller's mistake."""
    check_window(window)
    postings = await repository.postings_in_window(
        session, company_id=ctx.company_id, start=window.start, end=window.end
    )
    reading = _read(window, postings)
    singles: dict[date, list[SalePosting]] = defaultdict(list)
    longer: set[date] = set()
    for posting in reading.whole:
        if posting.period_start == posting.period_end:
            singles[posting.period_start].append(posting)
        else:
            longer.update(_days(SalesWindow(posting.period_start, posting.period_end)))
    # A posting that crosses the edge also hides what it sold on the days inside (D8)
    for posting in postings:
        if posting not in reading.whole:
            longer.update(_days(SalesWindow(posting.period_start, posting.period_end)))
    by_day = {day: rows for day, rows in singles.items() if day not in longer}
    day_of = {posting.id: day for day, rows in by_day.items() for posting in rows}
    totals: dict[date, dict[uuid.UUID, list[Decimal]]] = defaultdict(dict)
    for posting_id, item_id, quantity, value in await repository.lines_of_postings(
        session, company_id=ctx.company_id, posting_ids=list(day_of)
    ):
        pair = totals[day_of[posting_id]].setdefault(item_id, [Decimal(0), Decimal("0.00")])
        pair[0] += quantity
        pair[1] += value
    covered = set(singles) | {
        day for posting in reading.whole for day in _days(SalesWindow(posting.period_start, posting.period_end))
    }
    return SalesPeriod(
        days=tuple(
            SalesDay(
                day=day,
                covered=day in covered,
                single_day=day in by_day,
                items=tuple(
                    DayItem(item_id=item_id, quantity=quantity, value=value)
                    for item_id, (quantity, value) in sorted(totals.get(day, {}).items())
                ),
                revenue=_revenue(by_day[day]) if day in by_day else None,
            )
            for day in reading.days
        ),
        gaps=reading.gaps,
        missing_days=reading.missing_days,
        overlapping=reading.overlapping,
        revenue=None if reading.gaps else _revenue(reading.whole),
    )


@dataclass(frozen=True, slots=True)
class SalesTotal:
    expected_value: Decimal | None  # R$, 2 places, of the postings whole inside the window; None without any
    revenue: Decimal | None  # 2 places; None with a gap or a posting without values
    covered_days: int  # days some whole posting covers
    days: int
    gaps: tuple[SalesGap, ...]
    missing_days: tuple[date, ...]


async def get_sales_totals(
    session: AsyncSession, ctx: TenantContext, windows: Sequence[SalesWindow]
) -> dict[SalesWindow, SalesTotal]:
    """The Theoretical CMV in R$, the revenue and the coverage of each window, judged alone (Sales 22
    §6.3; dashboard decisions 60 and 61). The Theoretical comes even with a gap: the partial one.
    Two queries, whatever the windows."""
    for window in windows:
        check_window(window)
    if not windows:
        return {}
    postings = await repository.postings_in_window(
        session, company_id=ctx.company_id, start=min(w.start for w in windows), end=max(w.end for w in windows)
    )
    readings = {window: _read(window, postings) for window in set(windows)}
    wanted = {posting.id for reading in readings.values() for posting in reading.whole}
    values: dict[uuid.UUID, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for posting_id, _, _, value in await repository.lines_of_postings(session, company_id=ctx.company_id, posting_ids=list(wanted)):
        values[posting_id] += value
    result = {}
    for window, reading in readings.items():
        covered = {day for posting in reading.whole for day in _days(SalesWindow(posting.period_start, posting.period_end))}
        result[window] = SalesTotal(
            expected_value=sum((values[p.id] for p in reading.whole), Decimal("0.00")) if reading.whole else None,
            revenue=None if reading.gaps else _revenue(reading.whole),
            covered_days=len(covered & set(reading.days)),
            days=len(reading.days),
            gaps=reading.gaps,
            missing_days=reading.missing_days,
        )
    return result
