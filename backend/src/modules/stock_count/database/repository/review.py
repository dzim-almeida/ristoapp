"""Review, recount and validation reads (Stock-Count 06).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    StockCountExecution,
    StockCountItem,
    StockCountLabel,
    StockCountMeasurement,
    StockCountRound,
    StockCountEvent,
)
from src.modules.stock_count.database.repository.common import LIVE_ROUND_STATUSES


def _difference_per_item(company_id: uuid.UUID):
    """Each item with its live round, what it was compared with (the marker, or the reference of a
    round older than it) and the difference, in the base unit (Stock-Count 15 §6.5).

    Parts are compared with the balance, or with the "Sem lote" of a semi-prepared item; a label in
    stock at the marker and not read is missing; a weighed pot is compared with its lot. A label
    already used is for the admin to decide (decision 112) and changes nothing here.
    """
    parts = (
        select(func.coalesce(func.sum(StockCountMeasurement.base_quantity), 0))
        .where(StockCountMeasurement.company_id == company_id, StockCountMeasurement.round_id == StockCountRound.id)
        .correlate(StockCountRound)
        .scalar_subquery()
    )
    missing = func.sum(StockCountLabel.quantity).filter(StockCountLabel.expected, StockCountLabel.read_at.is_(None))
    pots = func.sum(StockCountLabel.weight - StockCountLabel.pot_reference).filter(StockCountLabel.was_used.is_(False))
    labels = (
        select(func.coalesce(pots, 0) - func.coalesce(missing, 0))
        .where(StockCountLabel.company_id == company_id, StockCountLabel.round_id == StockCountRound.id)
        .correlate(StockCountRound)
        .scalar_subquery()
    )
    expected = func.coalesce(StockCountRound.marker_balance, StockCountRound.reference_balance)
    return (
        select(
            StockCountItem.id.label("item_id"),
            StockCountItem.execution_id.label("execution_id"),
            StockCountItem.status.label("status"),
            StockCountRound.id.label("round_id"),
            expected.label("expected"),
            (parts - func.coalesce(StockCountRound.marker_unlotted, expected) + labels).label("difference"),
        )
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
        )
    )


async def result_rows(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> list[tuple[StockCountItem, StockCountRound, Decimal, Decimal]]:
    """Every item of the execution with its live round, what was expected and the difference, in one
    query, by the frozen position."""
    per_item = _difference_per_item(company_id).where(StockCountItem.execution_id == execution_id).subquery()
    stmt = (
        select(StockCountItem, StockCountRound, per_item.c.expected, per_item.c.difference)
        .join(per_item, per_item.c.item_id == StockCountItem.id)
        .join(StockCountRound, StockCountRound.id == per_item.c.round_id)
        .order_by(StockCountItem.position)
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def recount_counts(
    session: AsyncSession, *, company_id: uuid.UUID, count_item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    if not count_item_ids:
        return {}
    stmt = (
        select(StockCountRound.count_item_id, func.count())
        .where(
            StockCountRound.company_id == company_id,
            StockCountRound.count_item_id.in_(list(count_item_ids)),
            StockCountRound.kind == "recount",
        )
        .group_by(StockCountRound.count_item_id)
    )
    return dict((await session.execute(stmt)).all())


async def accuracy_counts(
    session: AsyncSession, *, company_id: uuid.UUID, execution_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, int]]:
    """(counted items, counted items with a difference) of each execution, in one query."""
    if not execution_ids:
        return {}
    per_item = _difference_per_item(company_id).where(StockCountItem.execution_id.in_(list(execution_ids))).subquery()
    stmt = (
        select(
            per_item.c.execution_id,
            func.count().filter(per_item.c.status == "counted"),
            func.count().filter(per_item.c.status == "counted", per_item.c.difference != 0),
        )
        .group_by(per_item.c.execution_id)
    )
    return {row[0]: (row[1], row[2]) for row in (await session.execute(stmt)).all()}


async def rounds_of_item(
    session: AsyncSession, *, company_id: uuid.UUID, count_item_id: uuid.UUID
) -> list[StockCountRound]:
    """Every round of the item, newest first."""
    stmt = (
        select(StockCountRound)
        .where(StockCountRound.company_id == company_id, StockCountRound.count_item_id == count_item_id)
        .order_by(StockCountRound.number.desc())
    )
    return list(await session.scalars(stmt))


async def list_events(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    execution_id: uuid.UUID,
    offset: int,
    limit: int,
    hidden: Collection[str] = (),
) -> tuple[list[tuple[StockCountEvent, str | None]], int]:
    """The trail of an execution, newest first, with the name of the item of each event. `hidden` types
    are left out of the page and of the total."""
    where = [StockCountEvent.company_id == company_id, StockCountEvent.execution_id == execution_id]
    if hidden:
        where.append(StockCountEvent.event_type.not_in(list(hidden)))
    total = await session.scalar(select(func.count()).select_from(select(StockCountEvent).where(*where).subquery()))
    stmt = (
        select(StockCountEvent, StockCountItem.item_name)
        .outerjoin(StockCountItem, StockCountItem.id == StockCountEvent.count_item_id)
        .where(*where)
        .order_by(StockCountEvent.created_at.desc(), StockCountEvent.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()], total or 0


async def get_correction_of(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> StockCountExecution | None:
    """The active (not cancelled) correction of an execution."""
    stmt = select(StockCountExecution).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.corrects_execution_id == execution_id,
        StockCountExecution.status != "cancelled",
    )
    return await session.scalar(stmt)
