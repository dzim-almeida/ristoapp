"""What the sales say about windows of days, read by the stock count (Sales 28 §6; decisions 212, 216,
218, 219, 221 and 226). Read only. Exposed by public.py.

A posting counts only when its whole period is inside the window. One that crosses an edge, a day with
no posting and not marked as without sales, or two postings sharing a day that nobody declared to be
different sales leave the window without comparison, with every reason. A posting without value, or with a
revenue of part of the products not confirmed yet, hides only the revenue: the expected consumption
depends on quantities alone.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection, Hashable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.sales.database import repository
from src.modules.sales.database.model import SalePosting
from src.modules.sales.services.coverage_days import SalesWindow, runs

_DAY = timedelta(days=1)


class SalesGap(StrEnum):
    """Why the sales of a window cannot be compared. The order is the one of the answers."""

    EMPTY_WINDOW = "empty_window"  # no day of sales between the two counts
    CROSSING_POSTING = "crossing_posting"  # a posting starts or ends outside the window
    MISSING_DAYS = "missing_days"  # a day with no posting and not marked as without sales
    UNCONFIRMED_OVERLAP = "unconfirmed_overlap"  # two postings share a day and nobody said they are different sales


@dataclass(frozen=True, slots=True)
class PostingRef:
    id: uuid.UUID
    code: str  # "VD-2026-004"
    period_start: date
    period_end: date


@dataclass(frozen=True, slots=True)
class ItemSales:
    quantity: Decimal  # expected, in the base unit the item had at the posting
    value: Decimal  # R$, 2 places, at the average cost of each posting


@dataclass(frozen=True, slots=True)
class SalesSummary:
    window: SalesWindow
    gaps: tuple[SalesGap, ...]  # in the enum order; empty = comparable
    missing: tuple[SalesWindow, ...]  # the missing days as runs, in order
    crossing: tuple[PostingRef, ...]
    overlaps: tuple[tuple[PostingRef, PostingRef], ...]  # the pairs not confirmed
    without_value: tuple[PostingRef, ...]  # inside the window, without revenue (decision 219)
    incomplete_value: tuple[PostingRef, ...]  # inside the window, revenue of part of the products not confirmed (234)
    revenue: Decimal | None  # 2 places; None with a gap or a posting without or with incomplete value
    covered_revenue: Decimal | None  # the part with a recipe or a resale item; None along with revenue
    items: Mapping[uuid.UUID, ItemSales] | None  # None with a gap; an item nobody sold is absent


@dataclass(frozen=True, slots=True)
class WindowReading:
    """One window judged against the postings, before their lines are read."""

    gaps: tuple[SalesGap, ...]
    whole: tuple[SalePosting, ...]
    missing: tuple[SalesWindow, ...] = ()
    crossing: tuple[SalePosting, ...] = ()
    overlaps: tuple[tuple[SalePosting, SalePosting], ...] = ()


def _order(posting: SalePosting) -> tuple[date, int, int]:
    """By period start, then by code."""
    return (posting.period_start, posting.code_year, posting.code_number)


def _ref(posting: SalePosting) -> PostingRef:
    return PostingRef(posting.id, posting.code, posting.period_start, posting.period_end)


def _overlapping_pairs(postings: Sequence[SalePosting]) -> list[tuple[SalePosting, SalePosting]]:
    """Pairs with a day in common. Each posting is compared only with the following ones that start before
    it ends: linear for daily postings."""
    ordered = sorted(postings, key=_order)
    pairs = []
    for index, first in enumerate(ordered):
        for second in ordered[index + 1 :]:
            if second.period_start > first.period_end:
                break
            pairs.append((first, second))
    return pairs


def _judge(
    window: SalesWindow,
    postings: Sequence[SalePosting],
    pairs: Sequence[tuple[SalePosting, SalePosting]],
    closed: set[date],
    confirmed: set[tuple[uuid.UUID, uuid.UUID]],
) -> WindowReading:
    """`pairs` are the overlapping ones among `postings`; `closed`, the days marked as without sales."""
    if window.start > window.end:
        return WindowReading(gaps=(SalesGap.EMPTY_WINDOW,), whole=())

    def touches(posting: SalePosting) -> bool:
        return posting.period_start <= window.end and posting.period_end >= window.start

    touching = [posting for posting in postings if touches(posting)]
    whole = tuple(p for p in touching if window.start <= p.period_start and p.period_end <= window.end)
    crossing = tuple(sorted((p for p in touching if p not in whole), key=_order))
    covered = set(closed)
    for posting in whole:
        covered.update(posting.period_start + n * _DAY for n in range((posting.period_end - posting.period_start).days + 1))
    days = (window.start + n * _DAY for n in range((window.end - window.start).days + 1))
    missing = [day for day in days if day not in covered]
    # The pair counts when the days they share reach into the window
    overlaps = tuple(
        (a, b)
        for a, b in pairs
        if max(a.period_start, b.period_start, window.start) <= min(a.period_end, b.period_end, window.end)
        and (min(a.id, b.id), max(a.id, b.id)) not in confirmed
    )
    found = (
        (crossing, SalesGap.CROSSING_POSTING),
        (missing, SalesGap.MISSING_DAYS),
        (overlaps, SalesGap.UNCONFIRMED_OVERLAP),
    )
    return WindowReading(
        gaps=tuple(gap for present, gap in found if present),
        whole=tuple(sorted(whole, key=_order)),
        missing=runs(missing),
        crossing=crossing,
        overlaps=overlaps,
    )


def _summary(
    window: SalesWindow, reading: WindowReading, lines: Mapping[uuid.UUID, Sequence[tuple[uuid.UUID, Decimal, Decimal]]]
) -> SalesSummary:
    without_value = tuple(p for p in reading.whole if p.total_revenue is None)
    incomplete = tuple(p for p in reading.whole if p.value_pending)
    revenue = covered = None
    items: dict[uuid.UUID, ItemSales] | None = None
    if not reading.gaps:
        if not without_value and not incomplete:
            revenue = sum((p.total_revenue for p in reading.whole), Decimal("0.00"))
            covered = sum((p.covered_revenue for p in reading.whole), Decimal("0.00"))
        items = {}
        for posting in reading.whole:
            for item_id, quantity, value in lines.get(posting.id, ()):
                sold = items.get(item_id, ItemSales(Decimal(0), Decimal("0.00")))
                items[item_id] = ItemSales(sold.quantity + quantity, sold.value + value)
    return SalesSummary(
        window=window,
        gaps=reading.gaps,
        missing=reading.missing,
        crossing=tuple(map(_ref, reading.crossing)),
        overlaps=tuple((_ref(a), _ref(b)) for a, b in reading.overlaps),
        without_value=tuple(map(_ref, without_value)),
        incomplete_value=tuple(map(_ref, incomplete)),
        revenue=revenue,
        covered_revenue=covered,
        items=items,
    )


async def read_windows(
    session: AsyncSession, ctx: TenantContext, windows: Collection[SalesWindow]
) -> dict[SalesWindow, WindowReading]:
    """Each window judged against the postings: the one judgement of every reading of the sales. Up to three
    queries, whatever the windows; none without a day to read."""
    distinct = set(windows)
    real = [window for window in distinct if window.start <= window.end]
    postings: list[SalePosting] = []
    closed: set[date] = set()
    if real:
        start, end = min(w.start for w in real), max(w.end for w in real)
        postings = await repository.postings_in_window(session, company_id=ctx.company_id, start=start, end=end)
        marks = await repository.closed_days_between(session, company_id=ctx.company_id, start=start, end=end)
        closed = {mark.day for mark in marks}
    pairs = _overlapping_pairs(postings)
    confirmed: set[tuple[uuid.UUID, uuid.UUID]] = set()
    if pairs:
        confirmed = await repository.confirmed_pairs(
            session, company_id=ctx.company_id, posting_ids=list({posting.id for pair in pairs for posting in pair})
        )
    return {window: _judge(window, postings, pairs, closed, confirmed) for window in distinct}


def comparable_postings(readings: Mapping[SalesWindow, WindowReading]) -> list[uuid.UUID]:
    """The postings of the windows without a gap."""
    return list({posting.id for reading in readings.values() if not reading.gaps for posting in reading.whole})


async def get_sales_summaries[K: Hashable](
    session: AsyncSession,
    ctx: TenantContext,
    windows: Mapping[K, SalesWindow],
    *,
    item_ids: Collection[uuid.UUID] | None = None,
) -> dict[K, SalesSummary]:
    """What the sales say about each window, every key answered (decisions 216, 218, 219, 221 and 226).
    Up to four queries, whatever the windows. `item_ids` limits the expected items; None = every one."""
    readings = await read_windows(session, ctx, windows.values())
    wanted = comparable_postings(readings)
    lines: dict[uuid.UUID, list[tuple[uuid.UUID, Decimal, Decimal]]] = defaultdict(list)
    if wanted and (item_ids is None or item_ids):
        for posting_id, item_id, quantity, value in await repository.lines_of_postings(
            session,
            company_id=ctx.company_id,
            posting_ids=wanted,
            item_ids=None if item_ids is None else list(item_ids),
        ):
            lines[posting_id].append((item_id, quantity, value))
    summaries = {window: _summary(window, reading, lines) for window, reading in readings.items()}
    return {key: summaries[window] for key, window in windows.items()}
