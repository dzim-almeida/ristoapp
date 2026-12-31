"""The sales status and the posting rhythm (Sales 09 §6.3; decisions 30 and 31)."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.sales.constants import DEFAULT_RHYTHM, RHYTHM_DAYS, RHYTHM_TOLERANCE_DAYS
from src.modules.sales.database import repository
from src.modules.sales.database.model import Rhythm
from src.modules.sales.schemas.status import SalesStatusOut, SettingsIn, SettingsOut
from src.modules.sales.services import clock, coverage_days

logger = logging.getLogger(__name__)


async def _rhythm(session: AsyncSession, ctx: TenantContext) -> Rhythm:
    settings = await repository.get_settings(session, company_id=ctx.company_id)
    return Rhythm(settings.rhythm if settings else DEFAULT_RHYTHM)


async def get_status(session: AsyncSession, ctx: TenantContext) -> SalesStatusOut:
    """Reversing the last posting moves posted_until back (D5). The days marked as without sales right
    after it are not late (Sales 40; decision 265). Overdue is strict: with weekly, 9 days is not late
    and 10 is (D2). Without any posting, never overdue (D4)."""
    posted_until, last_confirmed_at = await repository.posting_status_figures(session, company_id=ctx.company_id)
    rhythm = await _rhythm(session, ctx)
    today = clock.operational_today()
    days_behind = None
    if posted_until:
        covered = await coverage_days.covered_until(session, ctx, posted_until)
        days_behind = max((today - covered).days, 0)
    limit = RHYTHM_DAYS[rhythm] + RHYTHM_TOLERANCE_DAYS[rhythm]
    return SalesStatusOut(
        posted_until=posted_until,
        last_confirmed_at=last_confirmed_at,
        rhythm=rhythm,
        today=today,
        days_behind=days_behind,
        overdue=days_behind is not None and days_behind > limit,
    )


async def get_settings(session: AsyncSession, ctx: TenantContext) -> SettingsOut:
    return SettingsOut(rhythm=await _rhythm(session, ctx))


async def update_settings(session: AsyncSession, ctx: SecurityContext, payload: SettingsIn) -> SettingsOut:
    await repository.upsert_settings(session, company_id=ctx.company_id, actor_id=ctx.user_id, rhythm=payload.rhythm)
    await session.commit()
    logger.info(
        "sales_settings_updated",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "rhythm": str(payload.rhythm)},
    )
    return SettingsOut(rhythm=payload.rhythm)
