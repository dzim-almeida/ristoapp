"""What points to an item whose unit is changing (Stock-Count 44).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    ItemStatus,
    StockCountClosingItem,
    StockCountExecution,
    StockCountGroup,
    StockCountGroupItem,
    StockCountItem,
    StockCountRound,
)


async def group_links_of_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, lock: bool = False
) -> list[tuple[StockCountGroupItem, StockCountGroup]]:
    """The groups that hold the item, active or not, with its link."""
    stmt = (
        select(StockCountGroupItem, StockCountGroup)
        .join(StockCountGroup, StockCountGroup.id == StockCountGroupItem.group_id)
        .where(StockCountGroupItem.company_id == company_id, StockCountGroupItem.item_id == item_id)
        .order_by(StockCountGroup.id)
    )
    if lock:
        stmt = stmt.with_for_update(of=[StockCountGroup, StockCountGroupItem]).execution_options(populate_existing=True)
    return [(link, group) for link, group in (await session.execute(stmt)).all()]


async def open_count_items_of(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, statuses: Collection[str], lock: bool = False
) -> list[StockCountItem]:
    """The item in the counts not finished, while pending or excluded: nothing measured in its unit."""
    stmt = (
        select(StockCountItem)
        .join(StockCountExecution, StockCountExecution.id == StockCountItem.execution_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.item_id == item_id,
            StockCountItem.status.in_((ItemStatus.PENDING.value, ItemStatus.EXCLUDED.value)),
            StockCountExecution.status.in_(list(statuses)),
        )
        .order_by(StockCountItem.id)
    )
    if lock:
        stmt = stmt.with_for_update(of=StockCountItem).execution_options(populate_existing=True)
    return list(await session.scalars(stmt))


async def open_counts_that_measured(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, statuses: Collection[str]
) -> list[int]:
    """The code numbers of the counts not finished with a number of the item, in its unit: counted, or with
    a marked round, even one that a recount or an exclusion left behind (the review shows it)."""
    marked = (
        select(StockCountRound.id)
        .where(StockCountRound.count_item_id == StockCountItem.id, StockCountRound.marked_at.is_not(None))
        .exists()
    )
    stmt = (
        select(StockCountExecution.code_number)
        .join(StockCountItem, StockCountItem.execution_id == StockCountExecution.id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.item_id == item_id,
            StockCountExecution.status.in_(list(statuses)),
            or_(StockCountItem.status == ItemStatus.COUNTED.value, marked),
        )
        .order_by(StockCountExecution.code_number)
    )
    return list(await session.scalars(stmt))


async def closings_missing_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[StockCountExecution]:
    """The closings that required the item and that no count measured it for."""
    stmt = (
        select(StockCountExecution)
        .join(StockCountClosingItem, StockCountClosingItem.closing_execution_id == StockCountExecution.id)
        .where(
            StockCountClosingItem.company_id == company_id,
            StockCountClosingItem.item_id == item_id,
            StockCountClosingItem.measured_by_execution_id.is_(None),
        )
        .order_by(StockCountExecution.code_number)
    )
    return list(await session.scalars(stmt))
