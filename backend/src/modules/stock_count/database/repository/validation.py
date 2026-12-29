"""Validate and write off (Stock-Count 16) and the reversal checks (Stock-Count 17).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection
from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    StockCountExecution,
    StockCountItem,
    StockCountLabel,
    StockCountMeasurement,
    StockCountRound,
)
from src.modules.stock_count.database.repository.common import LIVE_ROUND_STATUSES


async def parts_of_rounds(
    session: AsyncSession, *, company_id: uuid.UUID, round_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    """What was measured in each round, in the base unit; rounds without parts are absent."""
    if not round_ids:
        return {}
    stmt = (
        select(StockCountMeasurement.round_id, func.sum(StockCountMeasurement.base_quantity))
        .where(StockCountMeasurement.company_id == company_id, StockCountMeasurement.round_id.in_(list(round_ids)))
        .group_by(StockCountMeasurement.round_id)
    )
    return dict((await session.execute(stmt)).all())


async def previous_marked_at(
    session: AsyncSession, *, company_id: uuid.UUID, stock_item_ids: Collection[uuid.UUID], execution_id: uuid.UUID
) -> dict[uuid.UUID, datetime]:
    """The marker of the last validated count of each stock item, other than this one and the
    reversed ones: where the window of its consumption starts, and where a reversal takes
    `last_counted_at` back to. Items never counted are absent."""
    if not stock_item_ids:
        return {}
    stmt = (
        select(StockCountItem.item_id, func.max(StockCountRound.marked_at))
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .join(StockCountExecution, StockCountExecution.id == StockCountItem.execution_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.item_id.in_(list(stock_item_ids)),
            StockCountItem.status == "counted",
            StockCountExecution.id != execution_id,
            StockCountExecution.status == "completed",
            StockCountExecution.reversed_at.is_(None),  # a reversed count is as if it never was (Stock-Count 17)
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountRound.marked_at.is_not(None),
        )
        .group_by(StockCountItem.item_id)
    )
    return dict((await session.execute(stmt)).all())


async def read_portions(session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID) -> set[uuid.UUID]:
    """The labels read in the live rounds of a count."""
    stmt = (
        select(StockCountLabel.portion_id)
        .join(StockCountRound, StockCountRound.id == StockCountLabel.round_id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(
            StockCountLabel.company_id == company_id,
            StockCountItem.execution_id == execution_id,
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountLabel.read_at.is_not(None),
        )
    )
    return set(await session.scalars(stmt))


async def pot_labels_of_execution(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> dict[tuple[uuid.UUID, str, str], tuple[uuid.UUID, int]]:
    """(count item, lot code, label text) -> (lot id, label number) of the pots accepted in a validated
    count: the key an event of the trail carries, and what the inventory needs to find the label."""
    stmt = (
        select(StockCountItem.id, StockCountLabel.lot_code, StockCountLabel.label, StockCountLabel.lot_id, StockCountLabel.number)
        .join(StockCountRound, StockCountRound.id == StockCountLabel.round_id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(
            StockCountLabel.company_id == company_id,
            StockCountItem.execution_id == execution_id,
            StockCountLabel.outcome == "pot",
        )
    )
    return {(item_id, lot_code, label): (lot_id, number) for item_id, lot_code, label, lot_id, number in await session.execute(stmt)}


async def labels_missing(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, validated: bool
) -> int:
    """Labels "sem leitura" of the counted items (R14): expected and not read; once validated, the
    ones the validation wrote off (a pot with nothing left in its lot is not one)."""
    unread = and_(StockCountLabel.expected, StockCountLabel.read_at.is_(None))
    if validated:
        unread = and_(
            unread,
            StockCountLabel.outcome.in_(("missing", "pot")),
            StockCountLabel.outcome_quantity != 0,
        )
    stmt = (
        select(func.count())
        .select_from(StockCountLabel)
        .join(StockCountRound, StockCountRound.id == StockCountLabel.round_id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(
            StockCountLabel.company_id == company_id,
            StockCountItem.execution_id == execution_id,
            StockCountItem.status == "counted",
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            unread,
        )
    )
    return await session.scalar(stmt) or 0


# --- reversal (Stock-Count 17) ----------------------------------------------------------------


async def later_counts(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, markers: dict[uuid.UUID, datetime]
) -> list[uuid.UUID]:
    """Stock items measured by another completed count, not reversed, after the given marker,
    with or without a ledger line (Stock-Count 17 D1)."""
    if not markers:
        return []
    later = or_(
        *(and_(StockCountItem.item_id == item_id, StockCountRound.marked_at > marked_at) for item_id, marked_at in markers.items())
    )
    stmt = (
        select(StockCountItem.item_id)
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .join(StockCountExecution, StockCountExecution.id == StockCountItem.execution_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.status == "counted",
            StockCountExecution.id != execution_id,
            StockCountExecution.status == "completed",
            StockCountExecution.reversed_at.is_(None),
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            later,
        )
        .distinct()
    )
    return list(await session.scalars(stmt))


async def label_names(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, portion_ids: Collection[uuid.UUID]
) -> list[str]:
    """ "Item: LABEL-CODE" of the labels read in a count, in the order of the count."""
    if not portion_ids:
        return []
    stmt = (
        select(StockCountItem.item_name, StockCountLabel.label_code)
        .join(StockCountRound, StockCountRound.id == StockCountLabel.round_id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(
            StockCountLabel.company_id == company_id,
            StockCountItem.execution_id == execution_id,
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountLabel.portion_id.in_(list(portion_ids)),
        )
        .order_by(StockCountItem.position, StockCountLabel.label_code)
    )
    return [f"{name}: {code}" for name, code in (await session.execute(stmt)).all()]
