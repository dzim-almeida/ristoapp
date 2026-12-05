"""What every route of the dashboard reads first: today, the complete counts and the period
(Dashboard 01 §6.3). Each section reads it on its own, so it fails alone (D8)."""

from dataclasses import dataclass
from datetime import UTC, date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.constants import COUNT_CUTS_LOOKUP
from src.modules.dashboard.schemas.period import PeriodQuery
from src.modules.dashboard.services.period import ResolvedPeriod, resolve_period
from src.modules.stock_count.public import CountRef, get_recent_counts, keep_last_cut_per_day, operational_day


@dataclass(frozen=True, slots=True)
class LoadedPeriod:
    resolved: ResolvedPeriod
    now: datetime
    today: date
    counts: list[CountRef]  # complete, validated and not reversed, the newest first
    cut_days: list[date]  # the days they close, one per day (decision 63), in order


async def load_period(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> LoadedPeriod:
    now = datetime.now(UTC)
    today = operational_day(now)
    counts = await get_recent_counts(session, ctx, limit=COUNT_CUTS_LOOKUP, complete_only=True)
    cut_days = [count.closing_day for count in keep_last_cut_per_day(counts)]
    return LoadedPeriod(
        resolved=resolve_period(query, today=today, cut_days=cut_days), now=now, today=today, counts=counts,
        cut_days=cut_days,
    )  # fmt: skip
