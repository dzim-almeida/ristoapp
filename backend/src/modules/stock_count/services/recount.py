"""Ask for a recount of an item (decision 30, Stock-Count 06 §6.3).

The live round is superseded and a new one opens with a new stock reference and ledger marker
(D7); the earlier rounds and their parts stay, and the responsible measures the whole set again.
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import get_stock_markers
from src.modules.stock_count import errors
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    EventType,
    ExecutionStatus,
    ItemStatus,
    RoundKind,
    RoundStatus,
    StockCountRound,
)
from src.modules.stock_count.schemas.items import ItemOut
from src.modules.stock_count.schemas.results import RecountRequest
from src.modules.stock_count.services.events import record_event
from src.modules.stock_count.services.executions import get_or_404, reassign
from src.modules.stock_count.services.measurements import item_outs

logger = logging.getLogger(__name__)

RECOUNT_STATUSES = (ExecutionStatus.IN_PROGRESS.value, ExecutionStatus.AWAITING_VALIDATION.value)
CLOSED_STATUSES = (ExecutionStatus.COMPLETED.value, ExecutionStatus.CANCELLED.value)


async def request_recount(
    session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID, item_id: uuid.UUID, body: RecountRequest
) -> ItemOut:
    execution = await get_or_404(session, ctx, execution_id, for_update=True)
    if execution.status in CLOSED_STATUSES:
        raise errors.execution_status_invalid(execution.status)  # a closed count is immutable (decision 7)
    if execution.status not in RECOUNT_STATUSES:
        raise errors.recount_not_allowed()
    item = await repository.get_item(
        session, company_id=ctx.company_id, execution_id=execution.id, item_id=item_id, for_update=True
    )
    if item is None:
        raise errors.item_not_found()
    rounds = await repository.live_rounds(session, company_id=ctx.company_id, count_item_ids=[item.id], for_update=True)
    live = rounds.get(item.id)
    if item.status == ItemStatus.EXCLUDED.value or live is None or live.status != RoundStatus.SUBMITTED.value:
        raise errors.recount_not_allowed()
    if body.version != item.version:
        raise errors.item_version_conflict()
    if body.responsible_id is not None:
        # Another responsible reassigns the whole execution (D2): only he measures (decision 12)
        await reassign(session, ctx, execution, body.responsible_id, invalid=errors.recount_responsible_invalid)
    marker = (await get_stock_markers(session, ctx, [item.item_id])).get(item.item_id)
    live.status = RoundStatus.SUPERSEDED.value
    await session.flush()  # one live round per item: the old one leaves before the new one enters
    now = datetime.now(UTC)
    session.add(
        StockCountRound(
            company_id=ctx.company_id, count_item_id=item.id, number=live.number + 1, kind=RoundKind.RECOUNT.value,
            status=RoundStatus.OPEN.value, reference_balance=marker.balance if marker else 0,
            reference_average_cost=marker.average_cost if marker else None,
            ledger_marker_start=marker.entry_number if marker else 0, reference_taken_at=now, started_at=now,
            requested_by=ctx.user_id, requested_by_name=ctx.name, request_reason=body.reason,
        )  # fmt: skip
    )
    item.status = ItemStatus.PENDING.value
    item.version += 1
    execution.status = ExecutionStatus.IN_PROGRESS.value  # submitted_at stays: in_progress accepts it
    await record_event(
        session, ctx, execution_id=execution.id, event_type=EventType.RECOUNT_REQUESTED, count_item_id=item.id,
        reason=body.reason, details={"round": live.number + 1, "responsible": execution.responsible_name},
    )  # fmt: skip
    await session.commit()
    logger.info(
        "stock_count_recount_requested",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "execution_id": str(execution.id)},
    )
    return (await item_outs(session, ctx, execution, [item]))[0]
