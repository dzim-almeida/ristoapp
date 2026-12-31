"""Items, rounds, measurements and labels read (Stock-Count 05).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy import Select, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    ItemStatus,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountExecutionGroupItem,
    StockCountItem,
    StockCountLabel,
    StockCountMeasurement,
    StockCountRound,
)
from src.modules.stock_count.database.repository.common import (
    LIVE_ROUND_STATUSES,
    OVERLAP_STATUSES,
    contains,
    plain,
)


async def list_items(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    execution_id: uuid.UUID,
    group_id: uuid.UUID | None,
    status: str | None,
    normalized_search: str | None,
    raw_search: str | None,
    moved: bool | None,
    offset: int,
    limit: int,
    count_item_ids: Collection[uuid.UUID] | None = None,
) -> tuple[list[StockCountItem], int]:
    """A page of the items of an execution, by the frozen position. `count_item_ids` narrows the page to
    those items (the cook's own cards, Stock-Count 50)."""
    stmt: Select = select(StockCountItem).where(
        StockCountItem.company_id == company_id, StockCountItem.execution_id == execution_id
    )
    if group_id is not None:
        stmt = stmt.where(
            StockCountItem.id.in_(
                select(StockCountExecutionGroupItem.count_item_id)
                .join(StockCountExecutionGroup, StockCountExecutionGroup.id == StockCountExecutionGroupItem.execution_group_id)
                .where(StockCountExecutionGroup.execution_id == execution_id, StockCountExecutionGroup.id == group_id)
            )
        )
    if count_item_ids is not None:
        stmt = stmt.where(StockCountItem.id.in_(list(count_item_ids)))
    if status is not None:
        stmt = stmt.where(StockCountItem.status == status)
    if normalized_search is not None:
        stmt = stmt.where(
            or_(
                plain(StockCountItem.item_name).ilike(contains(normalized_search), escape="\\"),
                func.lower(func.coalesce(StockCountItem.item_sku, "")).ilike(
                    contains((raw_search or "").casefold()), escape="\\"
                ),
            )
        )
    if moved is not None:
        moved_items = select(StockCountRound.count_item_id).where(
            StockCountRound.company_id == company_id,
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
            StockCountRound.moved_during_count.is_(True),
        )
        stmt = stmt.where(StockCountItem.id.in_(moved_items) if moved else StockCountItem.id.not_in(moved_items))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    page = stmt.order_by(StockCountItem.position).offset(offset).limit(limit)
    return list(await session.scalars(page)), total or 0


async def measurement_span(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> tuple[datetime, datetime] | None:
    """The first and the last measurement of the count: `marked_at` of the live rounds of the items not
    excluded."""
    stmt = (
        select(func.min(StockCountRound.marked_at), func.max(StockCountRound.marked_at))
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountRound.company_id == company_id,
            StockCountItem.execution_id == execution_id,
            StockCountItem.status != ItemStatus.EXCLUDED.value,
            StockCountRound.status.in_(LIVE_ROUND_STATUSES),
        )
    )
    first, last = (await session.execute(stmt)).one()
    return (first, last) if first is not None else None


def _home_card_query(company_id: uuid.UUID, execution_id: uuid.UUID):
    """(count item, card) pairs with the first card of each item (the lowest position, Stock-Count 50 §6.1)."""
    return (
        select(StockCountExecutionGroupItem.count_item_id, StockCountExecutionGroup)
        .join(StockCountExecutionGroup, StockCountExecutionGroup.id == StockCountExecutionGroupItem.execution_group_id)
        .where(StockCountExecutionGroup.company_id == company_id, StockCountExecutionGroup.execution_id == execution_id)
        .distinct(StockCountExecutionGroupItem.count_item_id)
        .order_by(StockCountExecutionGroupItem.count_item_id, StockCountExecutionGroup.position)
    )


async def home_cards(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, count_item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockCountExecutionGroup]:
    """The card of each item, in one query; an item of no card is absent."""
    stmt = _home_card_query(company_id, execution_id).where(StockCountExecutionGroupItem.count_item_id.in_(list(count_item_ids)))
    return {count_item_id: card for count_item_id, card in (await session.execute(stmt)).all()}


async def items_of_home_cards_of(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, user_id: uuid.UUID
) -> list[uuid.UUID]:
    """The count items whose card is a card of the user."""
    homes = _home_card_query(company_id, execution_id).subquery()
    stmt = select(homes.c.count_item_id).where(homes.c.responsible_id == user_id)
    return list(await session.scalars(stmt))


async def items_of_home_card(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, card_id: uuid.UUID
) -> list[StockCountItem]:
    """The count items whose home card is the card, in the frozen position."""
    homes = _home_card_query(company_id, execution_id).subquery()
    stmt = (
        select(StockCountItem)
        .where(StockCountItem.company_id == company_id, StockCountItem.id.in_(select(homes.c.count_item_id).where(homes.c.id == card_id)))
        .order_by(StockCountItem.position)
    )
    return list(await session.scalars(stmt))


async def get_item(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, item_id: uuid.UUID, for_update: bool = False
) -> StockCountItem | None:
    stmt = select(StockCountItem).where(
        StockCountItem.company_id == company_id,
        StockCountItem.execution_id == execution_id,
        StockCountItem.id == item_id,
    )
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def item_of_stock_item(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, stock_item_id: uuid.UUID
) -> StockCountItem | None:
    """The count item of an inventory item in an execution (one at most)."""
    return await session.scalar(
        select(StockCountItem).where(
            StockCountItem.company_id == company_id,
            StockCountItem.execution_id == execution_id,
            StockCountItem.item_id == stock_item_id,
        )
    )


async def live_rounds(
    session: AsyncSession, *, company_id: uuid.UUID, count_item_ids: Collection[uuid.UUID], for_update: bool = False
) -> dict[uuid.UUID, StockCountRound]:
    """The live round (open or submitted; one per item by the partial index) of each item."""
    if not count_item_ids:
        return {}
    stmt = select(StockCountRound).where(
        StockCountRound.company_id == company_id,
        StockCountRound.count_item_id.in_(list(count_item_ids)),
        StockCountRound.status.in_(LIVE_ROUND_STATUSES),
    )
    if for_update:
        stmt = stmt.with_for_update()
    rounds = await session.scalars(stmt.execution_options(populate_existing=True))
    return {round_.count_item_id: round_ for round_ in rounds}


async def measurements_of_rounds(
    session: AsyncSession, *, company_id: uuid.UUID, round_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[StockCountMeasurement]]:
    result: dict[uuid.UUID, list[StockCountMeasurement]] = {round_id: [] for round_id in round_ids}
    if not round_ids:
        return result
    stmt = (
        select(StockCountMeasurement)
        .where(StockCountMeasurement.company_id == company_id, StockCountMeasurement.round_id.in_(list(round_ids)))
        .order_by(StockCountMeasurement.round_id, StockCountMeasurement.position)
    )
    for measurement in await session.scalars(stmt):
        result[measurement.round_id].append(measurement)
    return result


async def replace_measurements(
    session: AsyncSession, *, company_id: uuid.UUID, round_id: uuid.UUID, rows: list[StockCountMeasurement]
) -> None:
    """The parts of the round become exactly `rows` (the old ones are deleted first)."""
    await session.execute(
        delete(StockCountMeasurement).where(
            StockCountMeasurement.company_id == company_id, StockCountMeasurement.round_id == round_id
        )
    )
    session.add_all(rows)
    await session.flush()


async def labels_of_rounds(
    session: AsyncSession, *, company_id: uuid.UUID, round_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[StockCountLabel]]:
    """The labels of each round, by lot code and number (Stock-Count 15)."""
    result: dict[uuid.UUID, list[StockCountLabel]] = {round_id: [] for round_id in round_ids}
    if not round_ids:
        return result
    stmt = (
        select(StockCountLabel)
        .where(StockCountLabel.company_id == company_id, StockCountLabel.round_id.in_(list(round_ids)))
        .order_by(StockCountLabel.lot_code, StockCountLabel.number)
    )
    for label in await session.scalars(stmt.execution_options(populate_existing=True)):
        result[label.round_id].append(label)
    return result


async def labels_read_counts(
    session: AsyncSession, *, company_id: uuid.UUID, round_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    if not round_ids:
        return {}
    stmt = (
        select(StockCountLabel.round_id, func.count())
        .where(
            StockCountLabel.company_id == company_id,
            StockCountLabel.round_id.in_(list(round_ids)),
            StockCountLabel.read_at.is_not(None),
        )
        .group_by(StockCountLabel.round_id)
    )
    return dict((await session.execute(stmt)).all())


async def pots_weighed_counts(
    session: AsyncSession, *, company_id: uuid.UUID, round_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Whole-lot labels read with a weight, by round (Stock-Count 28)."""
    if not round_ids:
        return {}
    stmt = (
        select(StockCountLabel.round_id, func.count())
        .where(
            StockCountLabel.company_id == company_id,
            StockCountLabel.round_id.in_(list(round_ids)),
            StockCountLabel.read_at.is_not(None),
            StockCountLabel.weight.is_not(None),
        )
        .group_by(StockCountLabel.round_id)
    )
    return dict((await session.execute(stmt)).all())


async def get_round_label(
    session: AsyncSession, *, company_id: uuid.UUID, round_id: uuid.UUID, portion_id: uuid.UUID
) -> StockCountLabel | None:
    return await session.scalar(
        select(StockCountLabel).where(
            StockCountLabel.company_id == company_id,
            StockCountLabel.round_id == round_id,
            StockCountLabel.portion_id == portion_id,
        )
    )


async def clear_round(session: AsyncSession, *, company_id: uuid.UUID, round_id: uuid.UUID) -> None:
    """Everything measured in the round leaves (the item is measured again, decision 108)."""
    for model in (StockCountMeasurement, StockCountLabel):
        await session.execute(delete(model).where(model.company_id == company_id, model.round_id == round_id))


async def groups_of_items(
    session: AsyncSession, *, company_id: uuid.UUID, count_item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[tuple[uuid.UUID, str]]]:
    """The frozen groups (id, name) of each count item, in the frozen order."""
    result: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = {item_id: [] for item_id in count_item_ids}
    if not count_item_ids:
        return result
    stmt = (
        select(StockCountExecutionGroupItem.count_item_id, StockCountExecutionGroup.id, StockCountExecutionGroup.group_name)
        .join(StockCountExecutionGroup, StockCountExecutionGroup.id == StockCountExecutionGroupItem.execution_group_id)
        .where(
            StockCountExecutionGroupItem.company_id == company_id,
            StockCountExecutionGroupItem.count_item_id.in_(list(count_item_ids)),
        )
        .order_by(StockCountExecutionGroup.position)
    )
    for item_id, group_id, name in (await session.execute(stmt)).all():
        result[item_id].append((group_id, name))
    return result


async def other_open_executions(
    session: AsyncSession, *, company_id: uuid.UUID, inventory_item_ids: Collection[uuid.UUID], except_execution_id: uuid.UUID
) -> dict[uuid.UUID, list[StockCountExecution]]:
    """Other open executions (draft, in progress or awaiting validation) holding each item."""
    result: dict[uuid.UUID, list[StockCountExecution]] = {item_id: [] for item_id in inventory_item_ids}
    if not inventory_item_ids:
        return result
    stmt = (
        select(StockCountItem.item_id, StockCountExecution)
        .join(StockCountExecution, StockCountExecution.id == StockCountItem.execution_id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.item_id.in_(list(inventory_item_ids)),
            StockCountItem.execution_id != except_execution_id,
            StockCountExecution.status.in_(OVERLAP_STATUSES),
        )
        .order_by(StockCountExecution.code_number)
    )
    for item_id, execution in (await session.execute(stmt)).all():
        result[item_id].append(execution)
    return result
