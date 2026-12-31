"""Days the admin declares without sales (Sales 26 §6.3; decisions 212 to 215).

A marked day never lives with a confirmed sale on it: marking and unmarking take the same lock of the
company as the confirmation, and read after taking it.
"""

import logging
import uuid
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.sales import errors
from src.modules.sales.constants import (
    CLOSED_DAYS_BACK_MAX,
    CLOSED_DAYS_MARK_MAX,
    OPERATIONAL_DAY_START_HOUR,
    SALES_TIMEZONE,
)
from src.modules.sales.database import repository
from src.modules.sales.database.model import SaleClosedDay
from src.modules.sales.schemas.closed_days import ClosedDayOut, ClosedDaysQuery, ClosedDaysRequest

logger = logging.getLogger(__name__)


def now_utc() -> datetime:
    return datetime.now(UTC)


def operational_today() -> date:
    """The day from 4 a.m. to 4 a.m. in São Paulo, as the stock count reads it (count decision 131)."""
    local = now_utc().astimezone(ZoneInfo(SALES_TIMEZONE))
    return (local - timedelta(hours=OPERATIONAL_DAY_START_HOUR)).date()


def _days(start: date, end: date) -> list[date]:
    return [start + timedelta(days=n) for n in range((end - start).days + 1)]


def _out(row: SaleClosedDay) -> ClosedDayOut:
    return ClosedDayOut(day=row.day, created_at=row.created_at, created_by_name=row.created_by_name)


def _validate_range(start: date, end: date) -> None:
    today = operational_today()
    if end < start:
        raise errors.closed_days_invalid("end", errors.CLOSED_DAYS_END_BEFORE_START)
    if (end - start).days + 1 > CLOSED_DAYS_MARK_MAX:
        raise errors.closed_days_invalid("end", errors.CLOSED_DAYS_TOO_MANY)
    if end > today:
        raise errors.closed_days_invalid("end", errors.CLOSED_DAYS_FUTURE)
    if start < today - timedelta(days=CLOSED_DAYS_BACK_MAX):
        raise errors.closed_days_invalid("start", errors.CLOSED_DAYS_TOO_OLD)


async def list_days(session: AsyncSession, ctx: TenantContext, query: ClosedDaysQuery) -> list[ClosedDayOut]:
    """The active marks of the period, by day."""
    if query.end < query.start:
        raise errors.period_invalid("end", errors.PERIOD_END_BEFORE_START)
    if (query.end - query.start).days + 1 > CLOSED_DAYS_BACK_MAX:
        raise errors.closed_days_period_too_long()
    rows = await repository.closed_days_between(session, company_id=ctx.company_id, start=query.start, end=query.end)
    return [_out(row) for row in rows]


async def mark_days(session: AsyncSession, ctx: SecurityContext, payload: ClosedDaysRequest) -> list[ClosedDayOut]:
    """One day or a run of days, all or nothing. A day already marked keeps its author (D2)."""
    _validate_range(payload.start, payload.end)
    await repository.lock_sale_days(session, company_id=ctx.company_id)
    # Read only after the lock: a confirmation that held it has committed by now
    postings = await repository.postings_in_window(
        session, company_id=ctx.company_id, start=payload.start, end=payload.end
    )
    if postings:
        raise errors.day_has_sales([(posting.id, posting.code) for posting in postings])
    marked = {
        row.day
        for row in await repository.closed_days_between(
            session, company_id=ctx.company_id, start=payload.start, end=payload.end
        )
    }
    missing = [day for day in _days(payload.start, payload.end) if day not in marked]
    await repository.add_closed_days(
        session,
        [
            SaleClosedDay(company_id=ctx.company_id, created_by=ctx.user_id, created_by_name=ctx.name, day=day)
            for day in missing
        ],
    )
    rows = await repository.closed_days_between(session, company_id=ctx.company_id, start=payload.start, end=payload.end)
    result = [_out(row) for row in rows]
    await session.commit()
    logger.info(
        "sales_closed_days_marked",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "days": len(missing)},
    )
    return result


async def unmark_day(session: AsyncSession, ctx: SecurityContext, day: date) -> None:
    await repository.lock_sale_days(session, company_id=ctx.company_id)
    removed = await repository.remove_closed_days(
        session, company_id=ctx.company_id, start=day, end=day, actor_id=ctx.user_id, actor_name=ctx.name
    )
    if not removed:
        raise errors.closed_day_not_found()  # also a day marked in another company only
    await session.commit()
    logger.info("sales_closed_day_removed", extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id)})


async def marked_days(session: AsyncSession, *, company_id: uuid.UUID, start: date, end: date) -> list[date]:
    """The marked days a posting over [start, end] would undo (decision 214)."""
    return [row.day for row in await repository.closed_days_between(session, company_id=company_id, start=start, end=end)]
