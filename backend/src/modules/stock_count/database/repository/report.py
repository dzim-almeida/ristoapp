"""Report and cycle CMV reads (Stock-Count 18) and the counted rounds the declared losses read
(Stock-Count 27).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountExecutionGroupItem,
    StockCountItem,
    StockCountLabel,
    StockCountRound,
    StockCountClosingItem,
)
from src.modules.stock_count.database.repository.common import LIVE_ROUND_STATUSES


@dataclass(frozen=True, slots=True)
class PreviousRound:
    """The measurement before, and the count it came from (its last day of sales, when it is a closing)."""

    marked_at: datetime
    ledger_marker_end: int | None
    kind: str  # of the execution
    last_sales_day: date | None


async def previous_rounds(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, markers: dict[uuid.UUID, datetime]
) -> dict[uuid.UUID, PreviousRound]:
    """For each stock item, the live round of the last other completed count, not reversed, marked before
    the given marker. Items never counted before are absent."""
    if not markers:
        return {}
    before = or_(
        *(and_(StockCountItem.item_id == item_id, StockCountRound.marked_at < marked_at) for item_id, marked_at in markers.items())
    )
    stmt = (
        select(
            StockCountItem.item_id,
            StockCountRound.marked_at,
            StockCountRound.ledger_marker_end,
            StockCountExecution.kind,
            StockCountExecution.last_sales_day,
        )
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .join(StockCountExecution, StockCountExecution.id == StockCountItem.execution_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.status == "counted",
            StockCountExecution.id != execution_id,
            StockCountExecution.status == "completed",
            StockCountExecution.reversed_at.is_(None),
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            before,
        )
        .order_by(StockCountItem.item_id, StockCountRound.marked_at.desc())
        .distinct(StockCountItem.item_id)
    )
    return {item_id: PreviousRound(*found) for item_id, *found in (await session.execute(stmt)).all()}


def _cut():
    return func.coalesce(StockCountExecution.cut_at, StockCountExecution.submitted_at)


async def returns_not_found(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> list[tuple[str, uuid.UUID, str, str, int, Decimal]]:
    """(returned by, count item id, item name, unit, labels, quantity in the base unit) of the
    labels returned by someone and written off by this count as missing (count decision 128)."""
    stmt = (
        select(
            StockCountLabel.returned_by_name,
            StockCountItem.id,
            StockCountItem.item_name,
            StockCountItem.unit,
            func.count(),
            func.sum(StockCountLabel.quantity),
        )
        .join(StockCountRound, StockCountRound.id == StockCountLabel.round_id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(
            StockCountLabel.company_id == company_id,
            StockCountItem.execution_id == execution_id,
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountLabel.outcome == "missing",
            StockCountLabel.returned_by_name.is_not(None),
        )
        .group_by(StockCountLabel.returned_by_name, StockCountItem.id, StockCountItem.item_name, StockCountItem.unit, StockCountItem.position)
        .order_by(StockCountLabel.returned_by_name, StockCountItem.position)
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def last_complete_cut(session: AsyncSession, *, company_id: uuid.UUID) -> datetime | None:
    """The cut of the last complete count, not reversed (R19)."""
    stmt = select(func.max(_cut())).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.status == "completed",
        StockCountExecution.completeness == "complete",
        StockCountExecution.reversed_at.is_(None),
    )
    return await session.scalar(stmt)


@dataclass(frozen=True, slots=True)
class ClosingRow:
    execution_id: uuid.UUID
    code_number: int
    cut: datetime
    complete: bool  # no item required by the closing is left without a measurement
    reversed_at: datetime | None
    reversal_reason: str | None
    last_sales_day: date | None  # confirmed by the admin (sales decision 205)


async def completed_closings(session: AsyncSession, *, company_id: uuid.UUID) -> list[ClosingRow]:
    """The closings (`kind = 'closing'`) completed, reversed ones too (Stock-Count 30 D3), by cut.
    `complete`: no row of `stock_count_closing_items` without a measurement (Stock-Count 29)."""
    unmeasured = (
        select(StockCountClosingItem.id)
        .where(
            StockCountClosingItem.closing_execution_id == StockCountExecution.id,
            StockCountClosingItem.measured_by_execution_id.is_(None),
        )
        .exists()
    )
    stmt = (
        select(
            StockCountExecution.id,
            StockCountExecution.code_number,
            _cut(),
            ~unmeasured,
            StockCountExecution.reversed_at,
            StockCountExecution.reversal_reason,
            StockCountExecution.last_sales_day,
        )
        .where(
            StockCountExecution.company_id == company_id,
            StockCountExecution.kind == "closing",
            StockCountExecution.status == "completed",
        )
        .order_by(_cut(), StockCountExecution.code_number)
    )
    return [ClosingRow(*row) for row in (await session.execute(stmt)).all() if row[2] is not None]


async def partial_counts_between(
    session: AsyncSession, *, company_id: uuid.UUID, after: datetime, until: datetime
) -> list[datetime]:
    """The cuts of the regular counts completed and not reversed inside (after, until]: the partial
    counts of a cycle (Stock-Count 30 §6.4)."""
    stmt = select(_cut()).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.kind == "regular",
        StockCountExecution.status == "completed",
        StockCountExecution.reversed_at.is_(None),
        _cut() > after,
        _cut() <= until,
    )
    return list((await session.scalars(stmt)).all())


async def unmeasured_items(
    session: AsyncSession, *, company_id: uuid.UUID, closing_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """The stock items each closing required and nobody measured."""
    if not closing_ids:
        return {}
    stmt = select(StockCountClosingItem.closing_execution_id, StockCountClosingItem.item_id).where(
        StockCountClosingItem.company_id == company_id,
        StockCountClosingItem.closing_execution_id.in_(list(closing_ids)),
        StockCountClosingItem.measured_by_execution_id.is_(None),
    )
    result: dict[uuid.UUID, set[uuid.UUID]] = {}
    for closing_id, item_id in (await session.execute(stmt)).all():
        result.setdefault(closing_id, set()).add(item_id)
    return result


async def closing_item_ids(
    session: AsyncSession, *, company_id: uuid.UUID, closing_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, set[uuid.UUID]]:
    """{closing: the stock items it required}, measured or not (Stock-Count 29, 34)."""
    if not closing_ids:
        return {}
    stmt = select(StockCountClosingItem.closing_execution_id, StockCountClosingItem.item_id).where(
        StockCountClosingItem.company_id == company_id,
        StockCountClosingItem.closing_execution_id.in_(list(closing_ids)),
    )
    result: dict[uuid.UUID, set[uuid.UUID]] = {}
    for closing_id, item_id in (await session.execute(stmt)).all():
        result.setdefault(closing_id, set()).add(item_id)
    return result


async def closing_item_groups(
    session: AsyncSession, *, company_id: uuid.UUID, closing_ids: Collection[uuid.UUID]
) -> list[tuple[uuid.UUID, uuid.UUID, uuid.UUID | None, str | None]]:
    """(closing, item it required, item group it froze, its name then), measured or not (Stock-Count 73).
    Without a group: a closing divided by the old count groups. An item is in one item group at most."""
    if not closing_ids:
        return []
    frozen = (
        select(
            StockCountExecutionGroupItem.count_item_id,
            StockCountExecutionGroup.inventory_group_id,
            StockCountExecutionGroup.group_name,
        )
        .join(StockCountExecutionGroup, StockCountExecutionGroup.id == StockCountExecutionGroupItem.execution_group_id)
        .where(
            StockCountExecutionGroup.company_id == company_id,
            StockCountExecutionGroup.execution_id.in_(list(closing_ids)),
            StockCountExecutionGroup.inventory_group_id.is_not(None),
        )
        .subquery()
    )
    stmt = (
        select(
            StockCountClosingItem.closing_execution_id,
            StockCountClosingItem.item_id,
            frozen.c.inventory_group_id,
            frozen.c.group_name,
        )
        .outerjoin(frozen, frozen.c.count_item_id == StockCountClosingItem.count_item_id)
        .where(
            StockCountClosingItem.company_id == company_id,
            StockCountClosingItem.closing_execution_id.in_(list(closing_ids)),
        )
    )
    return list((await session.execute(stmt)).tuples())


async def closing_markers(
    session: AsyncSession, *, company_id: uuid.UUID, closing_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, dict[uuid.UUID, int]]:
    """{closing: {item: ledger_marker_end}}: for each item a closing required, the ledger marker of
    the live round of the count that measured it, the closing itself or a late count (Q2A)."""
    if not closing_ids:
        return {}
    stmt = (
        select(
            StockCountClosingItem.closing_execution_id,
            StockCountClosingItem.item_id,
            func.max(StockCountRound.ledger_marker_end),
        )
        .join(
            StockCountItem,
            and_(
                StockCountItem.execution_id == StockCountClosingItem.measured_by_execution_id,
                StockCountItem.item_id == StockCountClosingItem.item_id,
            ),
        )
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .where(
            StockCountClosingItem.company_id == company_id,
            StockCountClosingItem.closing_execution_id.in_(list(closing_ids)),
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountRound.ledger_marker_end.is_not(None),
        )
        .group_by(StockCountClosingItem.closing_execution_id, StockCountClosingItem.item_id)
    )
    result: dict[uuid.UUID, dict[uuid.UUID, int]] = {}
    for closing_id, item_id, marker in (await session.execute(stmt)).all():
        result.setdefault(closing_id, {})[item_id] = marker
    return result


# --- declared losses seen by the count (Stock-Count 27) -------------------------------------


@dataclass(frozen=True, slots=True)
class CountedRound:
    item_id: uuid.UUID  # the stock item
    execution_id: uuid.UUID
    code_number: int
    marked_at: datetime
    ledger_marker_end: int


async def counted_rounds_of_items(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> list[CountedRound]:
    """The live rounds with a marker of the counted items, in completed counts not reversed, by
    item and marker: the windows a declared loss can fall in."""
    if not item_ids:
        return []
    stmt = (
        select(
            StockCountItem.item_id,
            StockCountExecution.id,
            StockCountExecution.code_number,
            StockCountRound.marked_at,
            StockCountRound.ledger_marker_end,
        )
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .join(StockCountExecution, StockCountExecution.id == StockCountItem.execution_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.item_id.in_(list(item_ids)),
            StockCountItem.status == "counted",
            StockCountExecution.status == "completed",
            StockCountExecution.reversed_at.is_(None),
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountRound.marked_at.is_not(None),
            StockCountRound.ledger_marker_end.is_not(None),
        )
        .order_by(StockCountItem.item_id, StockCountRound.marked_at)
    )
    return [CountedRound(*row) for row in (await session.execute(stmt)).all()]


async def last_completed_execution(session: AsyncSession, *, company_id: uuid.UUID) -> StockCountExecution | None:
    """The completed count, not reversed, with the latest cut, of any completeness: where the open
    week of the losses tab starts (Stock-Count 27 D3)."""
    stmt = (
        select(StockCountExecution)
        .where(
            StockCountExecution.company_id == company_id,
            StockCountExecution.status == "completed",
            StockCountExecution.reversed_at.is_(None),
        )
        .order_by(_cut().desc(), StockCountExecution.code_number.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


@dataclass(frozen=True, slots=True)
class ConsumptionWindow:
    item_id: uuid.UUID
    start_marked_at: datetime
    start_ledger_marker: int
    end_marked_at: datetime
    end_ledger_marker: int
    end_execution_id: uuid.UUID
    end_code_number: int
    rounds: int  # counts in the window, start and end included


async def consumption_windows(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    min_window_days: int,
    item_ids: Collection[uuid.UUID] | None,
    newest: Mapping[uuid.UUID, uuid.UUID] | None = None,
) -> list[ConsumptionWindow]:
    """One query (Stock-Count 39 §6.3): the rounds that count (§6.1, 1), numbered per item by
    marked_at. The end is the latest; the start is the latest at or before end - min_window_days,
    or the oldest when none is that old. Items with a single round are left out. `newest`: {replaced item:
    the item that took its place}; their rounds are of one item, under the newest id (Stock-Count 44)."""
    if item_ids is not None and not item_ids:
        return []
    owner = case(dict(newest), value=StockCountItem.item_id, else_=StockCountItem.item_id) if newest else StockCountItem.item_id
    base = (
        select(
            owner.label("item_id"),
            StockCountExecution.id.label("execution_id"),
            StockCountExecution.code_number.label("code_number"),
            StockCountRound.marked_at.label("marked_at"),
            StockCountRound.ledger_marker_end.label("marker"),
        )
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .join(StockCountExecution, StockCountExecution.id == StockCountItem.execution_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.status == "counted",
            StockCountExecution.status == "completed",
            StockCountExecution.reversed_at.is_(None),
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountRound.marked_at.is_not(None),
            StockCountRound.ledger_marker_end.is_not(None),
        )
    )
    if item_ids is not None:
        base = base.where(StockCountItem.item_id.in_(list(item_ids)))
    sub = base.subquery("counts")
    ranked = select(
        sub,
        func.row_number().over(partition_by=sub.c.item_id, order_by=sub.c.marked_at.desc()).label("rn"),
        func.count().over(partition_by=sub.c.item_id).label("n"),
    ).cte("ranked")
    ends = select(ranked).where(ranked.c.rn == 1, ranked.c.n >= 2).cte("ends")
    # The latest round at or before the end less min_window_days (never the end itself)
    old_enough = (
        select(ranked.c.item_id, ranked.c.marked_at, ranked.c.marker, ranked.c.rn)
        .join(ends, ends.c.item_id == ranked.c.item_id)
        .where(ranked.c.rn > 1, ranked.c.marked_at <= ends.c.marked_at - timedelta(days=min_window_days))
        .distinct(ranked.c.item_id)
        .order_by(ranked.c.item_id, ranked.c.marked_at.desc())
        .cte("old_enough")
    )
    oldest = select(ranked.c.item_id, ranked.c.marked_at, ranked.c.marker, ranked.c.rn).where(ranked.c.rn == ranked.c.n).cte("oldest")
    stmt = (
        select(
            ends.c.item_id,
            func.coalesce(old_enough.c.marked_at, oldest.c.marked_at),
            func.coalesce(old_enough.c.marker, oldest.c.marker),
            ends.c.marked_at,
            ends.c.marker,
            ends.c.execution_id,
            ends.c.code_number,
            func.coalesce(old_enough.c.rn, oldest.c.rn),
        )
        .join(oldest, oldest.c.item_id == ends.c.item_id)
        .outerjoin(old_enough, old_enough.c.item_id == ends.c.item_id)
        .order_by(ends.c.item_id)
    )
    return [ConsumptionWindow(*row) for row in (await session.execute(stmt)).all()]
