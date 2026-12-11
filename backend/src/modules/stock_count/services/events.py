"""The trail of an execution (decision 33): the only place that writes stock_count_events, and
it only inserts (Stock-Count 01 D3)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.stock_count.database.model import EventType, StockCountEvent


async def record_event(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    execution_id: uuid.UUID,
    event_type: EventType,
    count_item_id: uuid.UUID | None = None,
    reason: str | None = None,
    details: dict | None = None,
) -> None:
    session.add(
        StockCountEvent(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            execution_id=execution_id,
            count_item_id=count_item_id,
            event_type=event_type.value,
            actor_name=ctx.name,
            reason=reason,
            details=details,
            # The clock, not the transaction start: events of one transaction keep their order
            created_at=datetime.now(UTC),
        )
    )
    await session.flush()
