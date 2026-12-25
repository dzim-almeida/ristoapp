"""Closing cycles and late counts (Stock-Count 29; count decisions 142 to 145; ADR-003 §8).

A closing is a count that covers every item of the groups that count in the CMV. Validating it records the items it required
and who measured each one; an item it left out stays "without measurement" until a late count,
dated at the closing's cut, measures it. Nothing here writes the ledger: the validation does, and
passes the cut of the closing for a late count.
"""

import logging
import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import hold_item_references
from src.modules.stock_count import errors
from src.modules.stock_count.constants import format_code
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EXECUTION_OPEN_LATE_INDEX,
    ExecutionKind,
    ExecutionStatus,
    ItemStatus,
    StockCountClosingItem,
    StockCountExecution,
    StockCountItem,
)
from src.modules.stock_count.schemas.executions import CreateExecutionRequest, ExecutionOut
from src.modules.stock_count.schemas.results import LateCountRequest
from src.modules.stock_count.services.executions import create_ad_hoc, get_or_404

logger = logging.getLogger(__name__)


async def accepts_late_count(session: AsyncSession, ctx: SecurityContext, closing: StockCountExecution) -> bool:
    """Decision D3, first part: a completed closing, with no other closing started after its cut."""
    return (
        closing.kind == ExecutionKind.CLOSING.value
        and closing.status == ExecutionStatus.COMPLETED.value
        and not await repository.has_closing_started_after(session, company_id=ctx.company_id, closing=closing)
    )


async def _check_closing_allows_late(
    session: AsyncSession, ctx: SecurityContext, closing: StockCountExecution
) -> None:
    if not await accepts_late_count(session, ctx, closing):
        raise errors.late_count_not_allowed()


async def _check_not_counted_after(
    session: AsyncSession,
    ctx: SecurityContext,
    closing: StockCountExecution,
    items: list[StockCountItem],
    *,
    execution_id: uuid.UUID,
) -> None:
    """Decision D3, second part: an item counted (validated, not reversed) after the cut no longer
    rebuilds the balance of the closing."""
    markers: dict[uuid.UUID, datetime] = {item.item_id: closing.cut for item in items}
    later = set(
        await repository.later_counts(session, company_id=ctx.company_id, execution_id=execution_id, markers=markers)
    )
    if later:
        raise errors.late_item_counted_after([item.item_name for item in items if item.item_id in later])


async def record_closing(
    session: AsyncSession,
    ctx: SecurityContext,
    execution: StockCountExecution,
    items: list[StockCountItem],
    *,
    required: Collection[uuid.UUID],
) -> None:
    """On the validation of a closing: one row per item of the composition that the closing requires
    (decision 181: the CMV items at the validation). Counted = measured by the closing; excluded =
    without measurement (145). An item outside `required` is written off as usual but leaves no row."""
    if execution.kind != ExecutionKind.CLOSING.value:
        return
    await repository.add_closing_items(
        session,
        [
            StockCountClosingItem(
                company_id=ctx.company_id, closing_execution_id=execution.id, count_item_id=item.id, item_id=item.item_id,
                measured_by_execution_id=execution.id if item.status == ItemStatus.COUNTED.value else None,
            )  # fmt: skip
            for item in items
            if item.item_id in required
        ],
    )


async def lock_closing_of(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, counted: list[StockCountItem]
) -> StockCountExecution:
    """Before the validation of a late count: lock its closing and repeat the checks of the creation
    (§6.6). Raises with nothing written."""
    closing = await get_or_404(session, ctx, execution.closing_execution_id, for_update=True)
    await _check_closing_allows_late(session, ctx, closing)
    await _check_not_counted_after(session, ctx, closing, counted, execution_id=execution.id)
    return closing


async def record_late(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, counted: list[StockCountItem]
) -> None:
    """After the validation of a late count: its items are measured by it (§6.6)."""
    await repository.set_measured_by(
        session, company_id=ctx.company_id, closing_id=execution.closing_execution_id,
        item_ids=[item.item_id for item in counted], execution_id=execution.id,
    )  # fmt: skip


async def on_reversal(session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution) -> None:
    """A reversed closing or late count gives back what it measured (§6.7, D5). The closing stays the
    boundary of the cycle, incomplete. Rows measured by another count are not touched."""
    await repository.clear_measured_by(session, company_id=ctx.company_id, execution_id=execution.id)


async def create_late_count(
    session: AsyncSession, ctx: SecurityContext, closing_id: uuid.UUID, body: LateCountRequest
) -> ExecutionOut:
    """A count of the items a closing left unmeasured, linked to it (§6.5). The admin only."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    closing = await get_or_404(session, ctx, closing_id, for_update=True)
    await _check_closing_allows_late(session, ctx, closing)
    missing = await repository.missing_at_closing(session, company_id=ctx.company_id, closing_id=closing.id)
    by_id = {item.id: item for item in missing}
    if body.item_ids is not None:
        if any(item_id not in by_id for item_id in body.item_ids):
            raise errors.selection_invalid("item_ids")
        missing = [by_id[item_id] for item_id in dict.fromkeys(body.item_ids)]
    await _check_not_counted_after(session, ctx, closing, missing, execution_id=closing.id)
    open_late = await repository.get_open_late(session, company_id=ctx.company_id, closing_id=closing.id)
    if open_late is not None:
        raise errors.late_count_already_open(format_code(open_late.code_number))
    request = CreateExecutionRequest(
        name=body.name,
        scope="items",
        item_ids=[item.item_id for item in missing],
        responsible_id=body.responsible_id,
        modality=body.modality,
        instructions=body.instructions,
        start=body.start,
    )
    try:
        return await create_ad_hoc(session, ctx, request, late_of=closing)
    except IntegrityError as exc:
        if getattr(getattr(exc.orig, "diag", None), "constraint_name", None) == EXECUTION_OPEN_LATE_INDEX:
            raced = await repository.get_open_late(session, company_id=ctx.company_id, closing_id=closing.id)
            if raced is not None:
                raise errors.late_count_already_open(format_code(raced.code_number)) from None
        raise
