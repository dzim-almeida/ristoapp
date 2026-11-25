"""Queries and writes of the stock count module. Every function filters by company_id and none
of them commits: the transaction belongs to the use case."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import Select, delete, func, insert as sql_insert, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    CounterKind,
    StockCountCounter,
    StockCountGroup,
    StockCountGroupItem,
    StockCountRoutine,
    StockCountRoutineGroup,
)


def escape_like(value: str) -> str:
    """Make % and _ literal in a LIKE pattern (escape character: backslash), as the other modules."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def contains(value: str) -> str:
    return f"%{escape_like(value)}%"


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Upsert with RETURNING, as the production counter: a rolled-back transaction gives the
    number back (Stock-Count 01 §6.3)."""
    stmt = (
        insert(StockCountCounter)
        .values(company_id=company_id, kind=CounterKind.EXECUTION.value, last_number=1)
        .on_conflict_do_update(
            index_elements=[StockCountCounter.company_id, StockCountCounter.kind],
            set_={"last_number": StockCountCounter.last_number + 1},
        )
        .returning(StockCountCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()


# --- groups (Stock-Count 02) ------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class GroupRow:
    group: StockCountGroup
    item_count: int


def _item_counts():
    return (
        select(StockCountGroupItem.group_id, func.count().label("item_count"))
        .group_by(StockCountGroupItem.group_id)
        .subquery("item_counts")
    )


def _groups_with_items(company_id: uuid.UUID, item_ids: Collection[uuid.UUID]):
    return select(StockCountGroupItem.group_id).where(
        StockCountGroupItem.company_id == company_id, StockCountGroupItem.item_id.in_(list(item_ids))
    )


async def list_groups(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    normalized_search: str | None,
    raw_search: str | None,
    search_item_ids: Collection[uuid.UUID],
    category_item_ids: Collection[uuid.UUID] | None,
    status: str,
    offset: int,
    limit: int,
) -> tuple[list[GroupRow], int]:
    """A page of groups with their item counts, active first when both statuses are listed, then by
    name and id."""
    counts = _item_counts()
    stmt: Select = (
        select(StockCountGroup, func.coalesce(counts.c.item_count, 0))
        .outerjoin(counts, counts.c.group_id == StockCountGroup.id)
        .where(StockCountGroup.company_id == company_id)
    )
    if status != "all":
        stmt = stmt.where(StockCountGroup.is_active.is_(status == "active"))
    if normalized_search is not None:
        matches = [
            StockCountGroup.normalized_name.ilike(contains(normalized_search), escape="\\"),
            StockCountGroup.description.ilike(contains(raw_search or ""), escape="\\"),
        ]
        if search_item_ids:
            matches.append(StockCountGroup.id.in_(_groups_with_items(company_id, search_item_ids)))
        stmt = stmt.where(or_(*matches))
    if category_item_ids is not None:
        stmt = stmt.where(StockCountGroup.id.in_(_groups_with_items(company_id, category_item_ids)))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    page = stmt.order_by(
        StockCountGroup.is_active.desc(), StockCountGroup.normalized_name, StockCountGroup.id
    ).offset(offset).limit(limit)
    rows = (await session.execute(page)).all()
    return [GroupRow(group, count) for group, count in rows], total or 0


async def routines_of_groups(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[tuple[uuid.UUID, str]]]:
    """The routines (any status) that use each group, by name, in one query."""
    if not group_ids:
        return {}
    stmt = (
        select(StockCountRoutineGroup.group_id, StockCountRoutine.id, StockCountRoutine.name)
        .join(StockCountRoutine, StockCountRoutine.id == StockCountRoutineGroup.routine_id)
        .where(
            StockCountRoutineGroup.company_id == company_id,
            StockCountRoutine.company_id == company_id,
            StockCountRoutineGroup.group_id.in_(list(group_ids)),
        )
        .order_by(StockCountRoutine.normalized_name, StockCountRoutine.id)
    )
    result: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = {group_id: [] for group_id in group_ids}
    for group_id, routine_id, name in (await session.execute(stmt)).all():
        result[group_id].append((routine_id, name))
    return result


async def count_groups(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    stmt = select(func.count()).select_from(StockCountGroup).where(StockCountGroup.company_id == company_id)
    return await session.scalar(stmt) or 0


async def get_group(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID, for_update: bool = False
) -> StockCountGroup | None:
    stmt = select(StockCountGroup).where(StockCountGroup.company_id == company_id, StockCountGroup.id == group_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def add_group(session: AsyncSession, group: StockCountGroup) -> None:
    session.add(group)
    await session.flush()


async def get_group_item_links(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID
) -> list[StockCountGroupItem]:
    stmt = (
        select(StockCountGroupItem)
        .where(StockCountGroupItem.company_id == company_id, StockCountGroupItem.group_id == group_id)
        .order_by(StockCountGroupItem.position, StockCountGroupItem.id)
    )
    return list(await session.scalars(stmt))


async def replace_group_items(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> None:
    """The links become exactly `item_ids`, in this order (positions 0..n-1). Statements run in
    order, so the old links are gone before the new ones are inserted."""
    await session.execute(
        delete(StockCountGroupItem).where(
            StockCountGroupItem.company_id == company_id, StockCountGroupItem.group_id == group_id
        )
    )
    await session.execute(
        sql_insert(StockCountGroupItem),
        [
            {"company_id": company_id, "group_id": group_id, "item_id": item_id, "position": position}
            for position, item_id in enumerate(item_ids)
        ],
    )


async def list_group_options(session: AsyncSession, *, company_id: uuid.UUID, limit: int) -> list[GroupRow]:
    counts = _item_counts()
    stmt = (
        select(StockCountGroup, func.coalesce(counts.c.item_count, 0))
        .outerjoin(counts, counts.c.group_id == StockCountGroup.id)
        .where(StockCountGroup.company_id == company_id, StockCountGroup.is_active.is_(True))
        .order_by(StockCountGroup.normalized_name, StockCountGroup.id)
        .limit(limit)
    )
    return [GroupRow(group, count) for group, count in (await session.execute(stmt)).all()]
