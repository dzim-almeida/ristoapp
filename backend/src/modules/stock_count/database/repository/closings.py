"""Closing cycles and late counts (Stock-Count 29).

Every function filters by company_id and none of them commits."""

import uuid
from collections.abc import Collection

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import StockCountExecution, StockCountItem, StockCountClosingItem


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
