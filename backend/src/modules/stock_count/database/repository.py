"""Queries and writes of the stock count module. Every function filters by company_id and none
of them commits: the transaction belongs to the use case."""

import uuid
from collections.abc import Collection
from datetime import date, datetime
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Date, Select, and_, cast, delete, func, insert as sql_insert, or_, select, update
from sqlalchemy.orm import aliased
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    OPEN_STATUSES,
    CounterKind,
    ExecutionStatus,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountExecutionGroupItem,
    StockCountItem,
    StockCountLabel,
    StockCountMeasurement,
    StockCountRound,
    StockCountClosingItem,
    StockCountCounter,
    StockCountEvent,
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


_ACCENTED = "áàâãäéèêëíìîïóòôõöúùûüç"
_PLAIN = "aaaaaeeeeiiiiooooouuuuc"


def plain(column):
    """A text column lowercased and without accents, to match a normalized search (as the sales
    history does for copied names without a normalized column)."""
    return func.translate(func.lower(func.coalesce(column, "")), _ACCENTED, _PLAIN)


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


async def get_links_of_groups(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[StockCountGroupItem]]:
    """The links of many groups in one query, each in the group's order."""
    result: dict[uuid.UUID, list[StockCountGroupItem]] = {group_id: [] for group_id in group_ids}
    if not group_ids:
        return result
    stmt = (
        select(StockCountGroupItem)
        .where(StockCountGroupItem.company_id == company_id, StockCountGroupItem.group_id.in_(list(group_ids)))
        .order_by(StockCountGroupItem.group_id, StockCountGroupItem.position, StockCountGroupItem.id)
    )
    for link in await session.scalars(stmt):
        result[link.group_id].append(link)
    return result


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


# --- routines and schedule (Stock-Count 03) ---------------------------------------------------


async def list_routines(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    normalized_search: str | None,
    search_item_ids: Collection[uuid.UUID],
    group_id: uuid.UUID | None,
    status: str,
    frequency: str | None,
    responsible_id: uuid.UUID | None,
    offset: int,
    limit: int,
) -> tuple[list[StockCountRoutine], int]:
    """A page of routines: active first, then name and id."""
    stmt: Select = select(StockCountRoutine).where(StockCountRoutine.company_id == company_id)
    if status != "all":
        stmt = stmt.where(StockCountRoutine.status == status)
    if frequency is not None:
        stmt = stmt.where(StockCountRoutine.frequency == frequency)
    if responsible_id is not None:
        stmt = stmt.where(StockCountRoutine.default_responsible_id == responsible_id)
    if group_id is not None:
        stmt = stmt.where(
            StockCountRoutine.id.in_(
                select(StockCountRoutineGroup.routine_id).where(
                    StockCountRoutineGroup.company_id == company_id, StockCountRoutineGroup.group_id == group_id
                )
            )
        )
    if normalized_search is not None:
        pattern = contains(normalized_search)
        by_group_name = (
            select(StockCountRoutineGroup.routine_id)
            .join(StockCountGroup, StockCountGroup.id == StockCountRoutineGroup.group_id)
            .where(StockCountRoutineGroup.company_id == company_id, StockCountGroup.normalized_name.ilike(pattern, escape="\\"))
        )
        matches = [StockCountRoutine.normalized_name.ilike(pattern, escape="\\"), StockCountRoutine.id.in_(by_group_name)]
        if search_item_ids:
            by_item = select(StockCountRoutineGroup.routine_id).where(
                StockCountRoutineGroup.company_id == company_id,
                StockCountRoutineGroup.group_id.in_(_groups_with_items(company_id, search_item_ids)),
            )
            matches += [StockCountRoutine.id.in_(by_item), StockCountRoutine.all_items]
        stmt = stmt.where(or_(*matches))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    page = stmt.order_by(
        (StockCountRoutine.status == "active").desc(), StockCountRoutine.normalized_name, StockCountRoutine.id
    ).offset(offset).limit(limit)
    return list(await session.scalars(page)), total or 0


async def list_all_routines(
    session: AsyncSession, *, company_id: uuid.UUID, routine_id: uuid.UUID | None = None, active_only: bool = False
) -> list[StockCountRoutine]:
    """Every routine of the company (or one), for the schedule and the overview."""
    stmt = select(StockCountRoutine).where(StockCountRoutine.company_id == company_id)
    if routine_id is not None:
        stmt = stmt.where(StockCountRoutine.id == routine_id)
    if active_only:
        stmt = stmt.where(StockCountRoutine.status == "active")
    return list(await session.scalars(stmt.order_by(StockCountRoutine.normalized_name, StockCountRoutine.id)))


async def get_routine(
    session: AsyncSession, *, company_id: uuid.UUID, routine_id: uuid.UUID, for_update: bool = False
) -> StockCountRoutine | None:
    stmt = select(StockCountRoutine).where(
        StockCountRoutine.company_id == company_id, StockCountRoutine.id == routine_id
    )
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def add_routine(session: AsyncSession, routine: StockCountRoutine) -> None:
    session.add(routine)
    await session.flush()


async def replace_routine_groups(
    session: AsyncSession, *, company_id: uuid.UUID, routine_id: uuid.UUID, group_ids: list[uuid.UUID]
) -> None:
    await session.execute(
        delete(StockCountRoutineGroup).where(
            StockCountRoutineGroup.company_id == company_id, StockCountRoutineGroup.routine_id == routine_id
        )
    )
    if not group_ids:  # a routine of all items
        return
    await session.execute(
        sql_insert(StockCountRoutineGroup),
        [
            {"company_id": company_id, "routine_id": routine_id, "group_id": group_id, "position": position}
            for position, group_id in enumerate(group_ids)
        ],
    )


async def get_groups_by_ids(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: Collection[uuid.UUID]
) -> list[StockCountGroup]:
    if not group_ids:
        return []
    stmt = select(StockCountGroup).where(
        StockCountGroup.company_id == company_id, StockCountGroup.id.in_(list(group_ids))
    )
    return list(await session.scalars(stmt))


async def get_routines_groups(
    session: AsyncSession, *, company_id: uuid.UUID, routine_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[StockCountGroup]]:
    """The groups of each routine, in the routine's order."""
    result: dict[uuid.UUID, list[StockCountGroup]] = {routine_id: [] for routine_id in routine_ids}
    if not routine_ids:
        return result
    stmt = (
        select(StockCountRoutineGroup.routine_id, StockCountGroup)
        .join(StockCountGroup, StockCountGroup.id == StockCountRoutineGroup.group_id)
        .where(StockCountRoutineGroup.company_id == company_id, StockCountRoutineGroup.routine_id.in_(list(routine_ids)))
        .order_by(StockCountRoutineGroup.routine_id, StockCountRoutineGroup.position, StockCountRoutineGroup.id)
    )
    for routine_id, group in (await session.execute(stmt)).all():
        result[routine_id].append(group)
    return result


async def count_routine_items(
    session: AsyncSession, *, company_id: uuid.UUID, routine_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Distinct items in the groups of each routine, any status (D6)."""
    if not routine_ids:
        return {}
    stmt = (
        select(StockCountRoutineGroup.routine_id, func.count(func.distinct(StockCountGroupItem.item_id)))
        .join(StockCountGroupItem, StockCountGroupItem.group_id == StockCountRoutineGroup.group_id)
        .where(StockCountRoutineGroup.company_id == company_id, StockCountRoutineGroup.routine_id.in_(list(routine_ids)))
        .group_by(StockCountRoutineGroup.routine_id)
    )
    return {routine_id: count for routine_id, count in (await session.execute(stmt)).all()}


async def group_item_stats(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: Collection[uuid.UUID]
) -> tuple[int, int, int]:
    """(groups found, distinct items, items in more than one group) of the given groups."""
    if not group_ids:
        return 0, 0, 0
    groups = await get_groups_by_ids(session, company_id=company_id, group_ids=group_ids)
    found = [group.id for group in groups]
    if not found:
        return 0, 0, 0
    per_item = (
        select(StockCountGroupItem.item_id, func.count(func.distinct(StockCountGroupItem.group_id)).label("groups"))
        .where(StockCountGroupItem.company_id == company_id, StockCountGroupItem.group_id.in_(found))
        .group_by(StockCountGroupItem.item_id)
        .subquery()
    )
    unique, shared = (
        await session.execute(select(func.count(), func.count().filter(per_item.c.groups > 1)).select_from(per_item))
    ).one()
    return len(found), unique, shared


async def list_executions_in_window(
    session: AsyncSession, *, company_id: uuid.UUID, routine_ids: Collection[uuid.UUID], date_from: date, date_to: date
) -> list[StockCountExecution]:
    """Recorded executions of the routines with an expected date in the window, any status."""
    if not routine_ids:
        return []
    stmt = select(StockCountExecution).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.routine_id.in_(list(routine_ids)),
        StockCountExecution.scheduled_for.between(date_from, date_to),
    )
    return list(await session.scalars(stmt))


async def open_executions_by_routine(
    session: AsyncSession, *, company_id: uuid.UUID, routine_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockCountExecution]:
    """The open execution (in progress or awaiting validation) of each routine; at most one by the
    partial unique index."""
    if not routine_ids:
        return {}
    stmt = select(StockCountExecution).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.routine_id.in_(list(routine_ids)),
        StockCountExecution.status.in_([status.value for status in OPEN_STATUSES]),
    )
    return {execution.routine_id: execution for execution in await session.scalars(stmt)}


async def routine_has_started(session: AsyncSession, *, company_id: uuid.UUID, routine_id: uuid.UUID) -> bool:
    """Whether the routine has started a count (a cancelled day does not count, D8)."""
    stmt = select(
        select(StockCountExecution.id)
        .where(
            StockCountExecution.company_id == company_id,
            StockCountExecution.routine_id == routine_id,
            StockCountExecution.started_at.is_not(None),
        )
        .exists()
    )
    return bool(await session.scalar(stmt))


async def overview_counts(
    session: AsyncSession, *, company_id: uuid.UUID, today: date, month_start: datetime, month_end: datetime
) -> dict[str, int]:
    """Counts of recorded executions for the overview (decision 32)."""
    execution = StockCountExecution
    stmt = select(
        func.count().filter(execution.scheduled_for == today, execution.status != ExecutionStatus.CANCELLED.value),
        func.count().filter(execution.status == ExecutionStatus.IN_PROGRESS.value),
        func.count().filter(execution.status == ExecutionStatus.AWAITING_VALIDATION.value),
        func.count().filter(
            execution.status == ExecutionStatus.COMPLETED.value,
            execution.validated_at >= month_start,
            execution.validated_at < month_end,
        ),
    ).where(execution.company_id == company_id)
    today_count, in_progress, awaiting, completed = (await session.execute(stmt)).one()
    return {
        "scheduled_today": today_count,
        "in_progress": in_progress,
        "awaiting_validation": awaiting,
        "completed_this_month": completed,
    }


# --- executions (Stock-Count 04) --------------------------------------------------------------


async def add_execution(session: AsyncSession, execution: StockCountExecution) -> None:
    session.add(execution)
    await session.flush()


async def get_execution(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, for_update: bool = False
) -> StockCountExecution | None:
    stmt = select(StockCountExecution).where(
        StockCountExecution.company_id == company_id, StockCountExecution.id == execution_id
    )
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def get_execution_by_routine_date(
    session: AsyncSession, *, company_id: uuid.UUID, routine_id: uuid.UUID, scheduled_for: date
) -> StockCountExecution | None:
    stmt = select(StockCountExecution).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.routine_id == routine_id,
        StockCountExecution.scheduled_for == scheduled_for,
    )
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def add_frozen(
    session: AsyncSession,
    *,
    groups: list[StockCountExecutionGroup],
    items: list[StockCountItem],
    links: list[dict],
) -> None:
    """The frozen composition: groups and items first, then which items each group brings."""
    session.add_all(groups)
    session.add_all(items)
    await session.flush()
    if links:
        await session.execute(sql_insert(StockCountExecutionGroupItem), links)


async def items_of_execution(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> list[StockCountItem]:
    stmt = (
        select(StockCountItem)
        .where(StockCountItem.company_id == company_id, StockCountItem.execution_id == execution_id)
        .order_by(StockCountItem.position)
    )
    return list(await session.scalars(stmt))


async def add_rounds(session: AsyncSession, rounds: list[StockCountRound]) -> None:
    session.add_all(rounds)
    await session.flush()


def _local_day(execution=StockCountExecution):
    """The expected date of a routine's execution, or the local day an ad hoc one was created."""
    return func.coalesce(
        execution.scheduled_for, cast(func.timezone(execution.timezone, execution.created_at), Date)
    )


async def list_executions(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    status: str | None,
    scope: str | None,
    kind: str | None,
    routine_id: uuid.UUID | None,
    responsible_id: uuid.UUID | None,
    date_from: date | None,
    date_to: date | None,
    origin: str | None,
    code_number: int | None,
    normalized_search: str | None,
    search_item_ids: Collection[uuid.UUID],
    sort: str,
    offset: int,
    limit: int,
) -> tuple[list[StockCountExecution], int]:
    execution = StockCountExecution
    stmt: Select = select(execution).where(execution.company_id == company_id)
    if status is not None:
        stmt = stmt.where(execution.status == status)
    if scope is not None:
        stmt = stmt.where(execution.scope == scope)
    if kind is not None:
        stmt = stmt.where(execution.kind == kind)
    if routine_id is not None:
        stmt = stmt.where(execution.routine_id == routine_id)
    if responsible_id is not None:
        stmt = stmt.where(execution.responsible_id == responsible_id)
    if date_from is not None:
        stmt = stmt.where(_local_day() >= date_from)
    if date_to is not None:
        stmt = stmt.where(_local_day() <= date_to)
    if origin == "routine":
        stmt = stmt.where(execution.routine_id.is_not(None))
    elif origin == "correction":
        stmt = stmt.where(execution.corrects_execution_id.is_not(None))
    elif origin == "ad_hoc":
        stmt = stmt.where(execution.routine_id.is_(None), execution.corrects_execution_id.is_(None))
    if normalized_search is not None:
        pattern = contains(normalized_search)
        by_group = select(StockCountExecutionGroup.execution_id).where(
            StockCountExecutionGroup.company_id == company_id,
            plain(StockCountExecutionGroup.group_name).ilike(pattern, escape="\\"),
        )
        matches = [
            plain(execution.routine_name).ilike(pattern, escape="\\"),
            execution.id.in_(by_group),
        ]
        if code_number is not None:
            matches.append(execution.code_number == code_number)
        if search_item_ids:
            matches.append(
                execution.id.in_(
                    select(StockCountItem.execution_id).where(
                        StockCountItem.company_id == company_id, StockCountItem.item_id.in_(list(search_item_ids))
                    )
                )
            )
        stmt = stmt.where(or_(*matches))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    order = {
        "-created_at": (execution.created_at.desc(), execution.id),
        "created_at": (execution.created_at, execution.id),
        "-scheduled_for": (_local_day().desc(), execution.created_at.desc(), execution.id),
    }[sort]
    page = stmt.order_by(*order).offset(offset).limit(limit)
    return list(await session.scalars(page)), total or 0


async def executions_progress(
    session: AsyncSession, *, company_id: uuid.UUID, execution_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, int, int]]:
    """(total, counted, excluded) items of each execution, in one query."""
    if not execution_ids:
        return {}
    stmt = (
        select(
            StockCountItem.execution_id,
            func.count(),
            func.count().filter(StockCountItem.status == "counted"),
            func.count().filter(StockCountItem.status == "excluded"),
        )
        .where(StockCountItem.company_id == company_id, StockCountItem.execution_id.in_(list(execution_ids)))
        .group_by(StockCountItem.execution_id)
    )
    return {row[0]: (row[1], row[2], row[3]) for row in (await session.execute(stmt)).all()}


async def moved_counts(
    session: AsyncSession, *, company_id: uuid.UUID, execution_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Items whose live round moved during the count, per execution."""
    if not execution_ids:
        return {}
    stmt = (
        select(StockCountItem.execution_id, func.count())
        .join(StockCountRound, StockCountRound.count_item_id == StockCountItem.id)
        .where(
            StockCountItem.company_id == company_id,
            StockCountItem.execution_id.in_(list(execution_ids)),
            StockCountRound.status.in_(("open", "submitted")),
            StockCountRound.moved_during_count.is_(True),
        )
        .group_by(StockCountItem.execution_id)
    )
    return dict((await session.execute(stmt)).all())


async def correction_links(
    session: AsyncSession, *, company_id: uuid.UUID, executions: Collection[StockCountExecution]
) -> tuple[dict[uuid.UUID, tuple[uuid.UUID, int]], dict[uuid.UUID, tuple[uuid.UUID, int]]]:
    """(corrects, corrected_by) of each execution as (id, code number): the original it corrects,
    and its active (not cancelled) correction."""
    ids = [execution.id for execution in executions]
    originals = [execution.corrects_execution_id for execution in executions if execution.corrects_execution_id]
    corrects: dict[uuid.UUID, tuple[uuid.UUID, int]] = {}
    if originals:
        stmt = select(StockCountExecution.id, StockCountExecution.code_number).where(
            StockCountExecution.company_id == company_id, StockCountExecution.id.in_(originals)
        )
        numbers = dict((await session.execute(stmt)).all())
        corrects = {
            execution.id: (execution.corrects_execution_id, numbers[execution.corrects_execution_id])
            for execution in executions
            if execution.corrects_execution_id in numbers
        }
    corrected_by: dict[uuid.UUID, tuple[uuid.UUID, int]] = {}
    if ids:
        stmt = select(
            StockCountExecution.corrects_execution_id, StockCountExecution.id, StockCountExecution.code_number
        ).where(
            StockCountExecution.company_id == company_id,
            StockCountExecution.corrects_execution_id.in_(ids),
            StockCountExecution.status != "cancelled",
        )
        corrected_by = {original: (row_id, number) for original, row_id, number in (await session.execute(stmt)).all()}
    return corrects, corrected_by


async def groups_progress(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> list[tuple[StockCountExecutionGroup, int, int, int]]:
    """Each frozen group with (total, counted, excluded) of its items, in the frozen order."""
    stmt = (
        select(
            StockCountExecutionGroup,
            func.count(StockCountItem.id),
            func.count(StockCountItem.id).filter(StockCountItem.status == "counted"),
            func.count(StockCountItem.id).filter(StockCountItem.status == "excluded"),
        )
        .outerjoin(
            StockCountExecutionGroupItem,
            StockCountExecutionGroupItem.execution_group_id == StockCountExecutionGroup.id,
        )
        .outerjoin(StockCountItem, StockCountItem.id == StockCountExecutionGroupItem.count_item_id)
        .where(StockCountExecutionGroup.company_id == company_id, StockCountExecutionGroup.execution_id == execution_id)
        .group_by(StockCountExecutionGroup.id)
        .order_by(StockCountExecutionGroup.position)
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def last_saved_at(session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID) -> datetime | None:
    stmt = (
        select(func.max(StockCountMeasurement.created_at))
        .join(StockCountRound, StockCountRound.id == StockCountMeasurement.round_id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(StockCountItem.company_id == company_id, StockCountItem.execution_id == execution_id)
    )
    return await session.scalar(stmt)


OVERLAP_STATUSES = ("draft", "in_progress", "awaiting_validation")


async def overlaps(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> list[tuple[uuid.UUID, int, int]]:
    """Other open executions holding items of this one: (id, code number, items in common)."""
    mine = aliased(StockCountItem)
    theirs = aliased(StockCountItem)
    stmt = (
        select(StockCountExecution.id, StockCountExecution.code_number, func.count())
        .select_from(mine)
        .join(theirs, and_(theirs.item_id == mine.item_id, theirs.execution_id != mine.execution_id))
        .join(StockCountExecution, StockCountExecution.id == theirs.execution_id)
        .where(
            mine.company_id == company_id,
            mine.execution_id == execution_id,
            theirs.company_id == company_id,
            StockCountExecution.status.in_(OVERLAP_STATUSES),
        )
        .group_by(StockCountExecution.id, StockCountExecution.code_number)
        .order_by(StockCountExecution.code_number)
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()]


# --- items, rounds and measurements (Stock-Count 05) ------------------------------------------

LIVE_ROUND_STATUSES = ("open", "submitted")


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
) -> tuple[list[StockCountItem], int]:
    """A page of the items of an execution, by the frozen position."""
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


# --- review, recount and validation (Stock-Count 06) ------------------------------------------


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
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, offset: int, limit: int
) -> tuple[list[tuple[StockCountEvent, str | None]], int]:
    """The trail of an execution, newest first, with the name of the item of each event."""
    base = select(StockCountEvent).where(
        StockCountEvent.company_id == company_id, StockCountEvent.execution_id == execution_id
    )
    total = await session.scalar(select(func.count()).select_from(base.subquery()))
    stmt = (
        select(StockCountEvent, StockCountItem.item_name)
        .outerjoin(StockCountItem, StockCountItem.id == StockCountEvent.count_item_id)
        .where(StockCountEvent.company_id == company_id, StockCountEvent.execution_id == execution_id)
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


# --- validate and write off (Stock-Count 16) --------------------------------------------------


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


# --- report and week CMV (Stock-Count 18) -----------------------------------------------------


async def previous_rounds(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, markers: dict[uuid.UUID, datetime]
) -> dict[uuid.UUID, tuple[datetime, int | None]]:
    """For each stock item, (marked_at, ledger_marker_end) of the live round of the last other
    completed count, not reversed, marked before the given marker. Items never counted before are
    absent."""
    if not markers:
        return {}
    before = or_(
        *(and_(StockCountItem.item_id == item_id, StockCountRound.marked_at < marked_at) for item_id, marked_at in markers.items())
    )
    stmt = (
        select(StockCountItem.item_id, StockCountRound.marked_at, StockCountRound.ledger_marker_end)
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
    return {item_id: (marked_at, end) for item_id, marked_at, end in (await session.execute(stmt)).all()}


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


# --- closing cycles (Stock-Count 29) ----------------------------------------------------------


async def get_open_closing(session: AsyncSession, *, company_id: uuid.UUID) -> StockCountExecution | None:
    """The closing in progress or awaiting validation (D4)."""
    stmt = select(StockCountExecution).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.kind == "closing",
        StockCountExecution.status.in_(("in_progress", "awaiting_validation")),
    )
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def has_closing_started_after(
    session: AsyncSession, *, company_id: uuid.UUID, closing: StockCountExecution
) -> bool:
    """Another closing, not cancelled, started after the cut of this one (D3)."""
    stmt = select(StockCountExecution.id).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.kind == "closing",
        StockCountExecution.id != closing.id,
        StockCountExecution.status != "cancelled",
        StockCountExecution.started_at > closing.cut,
    ).limit(1)
    return await session.scalar(stmt) is not None


async def add_closing_items(session: AsyncSession, rows: list[StockCountClosingItem]) -> None:
    session.add_all(rows)
    await session.flush()


async def missing_at_closing(
    session: AsyncSession, *, company_id: uuid.UUID, closing_id: uuid.UUID
) -> list[StockCountItem]:
    """The count items of a closing that no count measured, in the order of the closing."""
    stmt = (
        select(StockCountItem)
        .join(StockCountClosingItem, StockCountClosingItem.count_item_id == StockCountItem.id)
        .where(
            StockCountClosingItem.company_id == company_id,
            StockCountClosingItem.closing_execution_id == closing_id,
            StockCountClosingItem.measured_by_execution_id.is_(None),
        )
        .order_by(StockCountItem.position)
    )
    return list(await session.scalars(stmt))


async def missing_counts(
    session: AsyncSession, *, company_id: uuid.UUID, closing_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """How many items of each closing are still unmeasured, in one query."""
    if not closing_ids:
        return {}
    stmt = (
        select(StockCountClosingItem.closing_execution_id, func.count())
        .where(
            StockCountClosingItem.company_id == company_id,
            StockCountClosingItem.closing_execution_id.in_(list(closing_ids)),
            StockCountClosingItem.measured_by_execution_id.is_(None),
        )
        .group_by(StockCountClosingItem.closing_execution_id)
    )
    return {closing_id: count for closing_id, count in (await session.execute(stmt)).all()}


async def set_measured_by(
    session: AsyncSession, *, company_id: uuid.UUID, closing_id: uuid.UUID, item_ids: Collection[uuid.UUID], execution_id: uuid.UUID
) -> None:
    if not item_ids:
        return
    await session.execute(
        update(StockCountClosingItem)
        .where(
            StockCountClosingItem.company_id == company_id,
            StockCountClosingItem.closing_execution_id == closing_id,
            StockCountClosingItem.item_id.in_(list(item_ids)),
        )
        .values(measured_by_execution_id=execution_id)
    )


async def clear_measured_by(session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID) -> None:
    """The items this execution measured go back to "no measurement" (D5)."""
    await session.execute(
        update(StockCountClosingItem)
        .where(
            StockCountClosingItem.company_id == company_id,
            StockCountClosingItem.measured_by_execution_id == execution_id,
        )
        .values(measured_by_execution_id=None)
    )


async def closing_refs(
    session: AsyncSession, *, company_id: uuid.UUID, executions: Collection[StockCountExecution]
) -> dict[uuid.UUID, tuple[uuid.UUID, int]]:
    """The closing (id, code number) of each late count among the executions."""
    wanted = {execution.closing_execution_id for execution in executions if execution.closing_execution_id}
    if not wanted:
        return {}
    stmt = select(StockCountExecution.id, StockCountExecution.code_number).where(
        StockCountExecution.company_id == company_id, StockCountExecution.id.in_(wanted)
    )
    numbers = dict((await session.execute(stmt)).all())
    return {
        execution.id: (execution.closing_execution_id, numbers[execution.closing_execution_id])
        for execution in executions
        if execution.closing_execution_id in numbers
    }


async def get_open_late(
    session: AsyncSession, *, company_id: uuid.UUID, closing_id: uuid.UUID
) -> StockCountExecution | None:
    stmt = select(StockCountExecution).where(
        StockCountExecution.company_id == company_id,
        StockCountExecution.closing_execution_id == closing_id,
        StockCountExecution.status.in_(("draft", "in_progress", "awaiting_validation")),
    )
    return await session.scalar(stmt)
