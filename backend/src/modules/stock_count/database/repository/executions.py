"""Executions: creation, frozen composition, listing, progress and overlaps (Stock-Count 04).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection
from datetime import date, datetime

from sqlalchemy import Date, Select, and_, cast, func, insert as sql_insert, or_, select
from sqlalchemy.orm import aliased
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import (
    ExecutionStatus,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountExecutionGroupItem,
    StockCountItem,
    StockCountMeasurement,
    StockCountRound,
)
from src.modules.stock_count.database.repository.common import COOK_VISIBLE_STATUSES, OVERLAP_STATUSES, contains, plain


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
    cook_user_id: uuid.UUID | None = None,
) -> tuple[list[StockCountExecution], int]:
    execution = StockCountExecution
    stmt: Select = select(execution).where(execution.company_id == company_id)
    if cook_user_id is not None:  # the cook sees the counts being worked on in which he has a card (decision 190)
        stmt = stmt.where(
            execution.status.in_(COOK_VISIBLE_STATUSES),
            execution.id.in_(
                select(StockCountExecutionGroup.execution_id).where(
                    StockCountExecutionGroup.company_id == company_id, StockCountExecutionGroup.responsible_id == cook_user_id
                )
            ),
        )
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
            plain(execution.name).ilike(pattern, escape="\\"),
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
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, responsible_id: uuid.UUID | None = None
) -> list[tuple[StockCountExecutionGroup, int, int, int]]:
    """Each frozen group with (total, counted, excluded) of its items, in the frozen order. With
    `responsible_id`, only the cards of that user (the cook's view, Stock-Count 50)."""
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
    if responsible_id is not None:
        stmt = stmt.where(StockCountExecutionGroup.responsible_id == responsible_id)
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def cards_of_user_in(
    session: AsyncSession, *, company_id: uuid.UUID, execution_ids: Collection[uuid.UUID], user_id: uuid.UUID
) -> dict[uuid.UUID, list[tuple[StockCountExecutionGroup, int, int, int]]]:
    """The user's cards with (total, counted, excluded) for many executions, in one query."""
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
        .where(
            StockCountExecutionGroup.company_id == company_id,
            StockCountExecutionGroup.execution_id.in_(list(execution_ids)),
            StockCountExecutionGroup.responsible_id == user_id,
        )
        .group_by(StockCountExecutionGroup.id)
        .order_by(StockCountExecutionGroup.position)
    )
    result: dict[uuid.UUID, list[tuple[StockCountExecutionGroup, int, int, int]]] = {}
    for card, total, counted, excluded in (await session.execute(stmt)).all():
        result.setdefault(card.execution_id, []).append((card, total, counted, excluded))
    return result


async def get_card(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID, card_id: uuid.UUID, for_update: bool = False
) -> StockCountExecutionGroup | None:
    stmt = select(StockCountExecutionGroup).where(
        StockCountExecutionGroup.company_id == company_id,
        StockCountExecutionGroup.execution_id == execution_id,
        StockCountExecutionGroup.id == card_id,
    )
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def cards_of_execution(
    session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID
) -> list[StockCountExecutionGroup]:
    """The cards (frozen groups) of an execution, in the frozen order."""
    stmt = (
        select(StockCountExecutionGroup)
        .where(StockCountExecutionGroup.company_id == company_id, StockCountExecutionGroup.execution_id == execution_id)
        .order_by(StockCountExecutionGroup.position)
    )
    return list((await session.scalars(stmt)).all())


async def last_saved_at(session: AsyncSession, *, company_id: uuid.UUID, execution_id: uuid.UUID) -> datetime | None:
    stmt = (
        select(func.max(StockCountMeasurement.created_at))
        .join(StockCountRound, StockCountRound.id == StockCountMeasurement.round_id)
        .join(StockCountItem, StockCountItem.id == StockCountRound.count_item_id)
        .where(StockCountItem.company_id == company_id, StockCountItem.execution_id == execution_id)
    )
    return await session.scalar(stmt)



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


async def overview_counts(
    session: AsyncSession, *, company_id: uuid.UUID, month_start: datetime, month_end: datetime
) -> dict[str, int]:
    """Counts of recorded executions for the overview (decision 32)."""
    execution = StockCountExecution
    stmt = select(
        func.count().filter(execution.status == ExecutionStatus.IN_PROGRESS.value),
        func.count().filter(execution.status == ExecutionStatus.AWAITING_VALIDATION.value),
        func.count().filter(
            execution.status == ExecutionStatus.COMPLETED.value,
            execution.validated_at >= month_start,
            execution.validated_at < month_end,
        ),
    ).where(execution.company_id == company_id)
    in_progress, awaiting, completed = (await session.execute(stmt)).one()
    return {
        "in_progress": in_progress,
        "awaiting_validation": awaiting,
        "completed_this_month": completed,
    }
