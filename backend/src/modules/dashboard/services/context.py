"""`GET /dashboard/context`: the cycles the cards can talk about and the latest closing (Dashboard 01 §6.3)."""

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.constants import SELECTOR_CYCLES
from src.modules.dashboard.schemas.context import ClosingOut, ContextOut
from src.modules.dashboard.services.cycles import cycle_ref
from src.modules.dashboard.services.reads import load_cycles


async def get_context(session: AsyncSession, ctx: SecurityContext) -> ContextOut:
    loaded = await load_cycles(session, ctx)
    closing = loaded.latest_closing
    return ContextOut(
        generated_at=loaded.now,
        cycles=[cycle_ref(summary) for summary in loaded.summaries[:SELECTOR_CYCLES]],
        latest_closing=ClosingOut(
            execution_id=closing.execution_id, code=closing.code, cut_at=closing.cut_at, day=closing.day,
            complete=closing.complete, missing_items=closing.missing_items, reversed=closing.reversed,
        )
        if closing is not None
        else None,
    )
