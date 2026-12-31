"""Life cycle of an execution: assign, reassign and cancel."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import hold_item_references
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import EventType, ExecutionStatus, StockCountExecution
from src.modules.stock_count.schemas.executions import AssignRequest, CancelRequest, ExecutionOut
from src.modules.stock_count.services import access
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions.common import WORKING_STATUSES, _log, _now
from src.modules.stock_count.services.executions.reading import execution_out, get_or_404
from src.modules.stock_count.services.executions.writing import responsible_name


async def assign(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: AssignRequest) -> ExecutionOut:
    """Reassign (the admin assumes with his own id). The authorship of earlier measurements never
    changes (decision 12)."""
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status not in WORKING_STATUSES:
        raise errors.execution_status_invalid(execution.status)
    await reassign(session, ctx, execution, body.responsible_id)
    await session.commit()
    return await execution_out(session, ctx, execution)


async def reassign(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, responsible_id: uuid.UUID, *, invalid=errors.responsible_invalid
) -> None:
    """Change the responsible with the `assigned` event; the same responsible changes nothing."""
    name = await responsible_name(session, ctx, responsible_id, invalid=invalid)
    if responsible_id == execution.responsible_id:
        return
    previous = execution.responsible_name
    execution.responsible_id, execution.responsible_name = responsible_id, name
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.ASSIGNED, details={"from": previous, "to": name}
    )
    _log("stock_count_execution_assigned", ctx, execution_id=str(execution.id))


async def cancel(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, body: CancelRequest) -> ExecutionOut:
    """Cancel with a reason; items, rounds and measurements stay (decision 25)."""
    await hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status == ExecutionStatus.CANCELLED.value:
        return await execution_out(session, ctx, execution)
    if execution.status not in WORKING_STATUSES:
        raise errors.execution_status_invalid(execution.status)
    execution.status = ExecutionStatus.CANCELLED.value
    execution.cancelled_at, execution.cancelled_by, execution.cancelled_by_name = _now(), ctx.user_id, ctx.name
    execution.cancel_reason = body.reason
    await record_event(session, ctx, execution_id=execution.id, event_type=EventType.CANCELLED, reason=body.reason)
    await repository.delete_review_draft(session, company_id=ctx.company_id, execution_id=execution.id)
    await session.commit()
    _log("stock_count_execution_cancelled", ctx, execution_id=str(execution.id))
    return await execution_out(session, ctx, execution)
