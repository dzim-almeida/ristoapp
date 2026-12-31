"""Rules of the posting period (Sales 04 §6.3; decisions 22 and 24)."""

import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.sales import errors
from src.modules.sales.constants import PERIOD_MAX_DAYS, PERIOD_OVERLAPS_SHOWN
from src.modules.sales.database import repository
from src.modules.sales.database.model import SalePosting
from src.modules.sales.schemas.postings import OverlapOut, PeriodCheckOut, PostingPeriodIn
from src.modules.sales.services import clock


def validate_period(period: PostingPeriodIn, *, today: date | None = None) -> None:
    """Decision 22, the first rule that fails answers. today defaults to the operational day, which
    is also the latest end (decision 250). A one-day period is valid (D4)."""
    today = today or clock.operational_today()
    if period.period_start > period.period_end:
        raise errors.period_invalid("period_end", errors.PERIOD_END_BEFORE_START)
    if period.period_start > today:
        raise errors.period_invalid("period_start", errors.PERIOD_START_AFTER_TODAY)
    if period.period_end > today:
        raise errors.period_invalid("period_end", errors.PERIOD_END_AFTER_TODAY)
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
