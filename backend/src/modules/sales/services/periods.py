"""Rules of the posting period (Sales 04 §6.3; decisions 22 and 24)."""

import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.sales import errors
from src.modules.sales.constants import PERIOD_MAX_DAYS, PERIOD_OVERLAPS_SHOWN
from src.modules.sales.database import repository
from src.modules.sales.database.model import SalePosting
from src.modules.sales.schemas.postings import OverlapOut, PeriodCheckOut, PostingPeriodIn


def validate_period(period: PostingPeriodIn, *, today: date | None = None) -> None:
    """Decision 22, the first rule that fails answers. today defaults to the UTC date; the latest end
    is today + 1 (time zone allowance, F10; D6). A one-day period is valid (D4)."""
    tomorrow = (today or datetime.now(UTC).date()) + timedelta(days=1)
    if period.period_start > period.period_end:
        raise errors.period_invalid("period_end", errors.PERIOD_END_BEFORE_START)
    if period.period_start > tomorrow:
        raise errors.period_invalid("period_start", errors.PERIOD_START_AFTER_TOMORROW)
    if period.period_end > tomorrow:
        raise errors.period_invalid("period_end", errors.PERIOD_END_AFTER_TOMORROW)
    if (period.period_end - period.period_start).days + 1 > PERIOD_MAX_DAYS:
        raise errors.period_too_long()


async def find_overlaps(session: AsyncSession, *, company_id: uuid.UUID, period: PostingPeriodIn) -> list[OverlapOut]:
    """Confirmed (not reversed) postings whose period crosses this one: a warning only (decision 24; D5)."""
    postings = await repository.overlapping_postings(
        session,
        company_id=company_id,
        period_start=period.period_start,
        period_end=period.period_end,
        limit=PERIOD_OVERLAPS_SHOWN,
    )
    return [overlap_out(posting) for posting in postings]


def overlap_out(posting: SalePosting) -> OverlapOut:
    return OverlapOut(
        posting_id=posting.id,
        code=posting.code,
        period_start=posting.period_start,
        period_end=posting.period_end,
        confirmed_at=posting.confirmed_at,
        created_by_name=posting.created_by_name,
    )


async def check_period(session: AsyncSession, ctx: TenantContext, period: PostingPeriodIn) -> PeriodCheckOut:
    validate_period(period)
    return PeriodCheckOut(overlaps=await find_overlaps(session, company_id=ctx.company_id, period=period))
