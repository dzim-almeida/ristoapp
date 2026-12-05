"""The yield of the completed orders of a period, for the dashboard (Production 22; dashboard
decisions 24, 25 and 46). Contract only: no route, no role check, no commit."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.production.database import repository


@dataclass(frozen=True, slots=True)
class YieldSummary:
    total: int  # orders completed in the period
    below_planned: int  # variance < 0 (low + slightly_below)
    low: int  # variance < -20.00
    slightly_below: int  # -20.00 <= variance < 0
    on_target: int  # variance >= 0, no tolerance (D1)


async def get_yield_summary(
    session: AsyncSession, ctx: TenantContext, *, start: datetime, end: datetime
) -> YieldSummary:
    """The orders completed with closed_at in [start, end), by band, with the same conditions as the
    `yield` filter of the list. Dates without a timezone raise ValueError; start >= end gives zeros."""
    if any(moment.tzinfo is None or moment.utcoffset() is None for moment in (start, end)):
        raise ValueError("start and end must carry a timezone")
    if start >= end:
        return YieldSummary(total=0, below_planned=0, low=0, slightly_below=0, on_target=0)
    total, below, low = await repository.yield_counts(session, company_id=ctx.company_id, start=start, end=end)
    return YieldSummary(total=total, below_planned=below, low=low, slightly_below=below - low, on_target=total - below)
