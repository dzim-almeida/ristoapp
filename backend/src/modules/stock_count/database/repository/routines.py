"""Routines, their groups and the schedule (Stock-Count 03).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection
from datetime import date, datetime

from sqlalchemy import Select, delete, func, insert as sql_insert, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    OPEN_STATUSES,
    ExecutionStatus,
    StockCountExecution,
    StockCountGroup,
    StockCountGroupItem,
    StockCountRoutine,
    StockCountRoutineGroup,
)
from src.modules.stock_count.database.repository.common import contains
from src.modules.stock_count.database.repository.groups import _groups_with_items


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
