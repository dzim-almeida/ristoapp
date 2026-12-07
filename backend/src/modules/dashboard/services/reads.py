"""What every section of the dashboard reads first: the closed cycles and the latest closing (Dashboard 01 §6.1)."""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.constants import CYCLES_LOOKUP
from src.modules.stock_count.public import ClosingRef, CycleSummary, get_closings, get_recent_cycles


@dataclass(frozen=True, slots=True)
class LoadedCycles:
    now: datetime
    summaries: list[CycleSummary]  # closed cycles, newest first, at most CYCLES_LOOKUP
    latest_closing: ClosingRef | None


async def load_cycles(session: AsyncSession, ctx: SecurityContext) -> LoadedCycles:
    """Two reads of the stock count and none of the ledger."""
    now = datetime.now(UTC)
    summaries = await get_recent_cycles(session, ctx, limit=CYCLES_LOOKUP)
    closings = await get_closings(session, ctx, limit=1)
    return LoadedCycles(now, summaries, closings[0] if closings else None)
