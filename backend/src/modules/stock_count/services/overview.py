"""The overview indicators and the responsibles list (Stock-Count 03 §6.2 and 53 §6.3)."""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.auth.public import MemberFilters, SecurityContext, list_members
from src.modules.inventory.public import normalize_name
from src.modules.stock_count.constants import DEFAULT_TIMEZONE
from src.modules.stock_count.database import repository
from src.modules.stock_count.schemas.overview import OverviewOut, ResponsibleOut
from src.modules.stock_count.services.executions.common import CARD_RESPONSIBLE_ROLES

RESPONSIBLES_PAGE = 100  # D9: the first page of the team is enough for a restaurant


def local_today(timezone: str, now: datetime | None = None) -> date:
    """The date in the given IANA time zone (`now` defaults to the UTC clock)."""
    return (now or datetime.now(UTC)).astimezone(ZoneInfo(timezone)).date()


async def build_overview(session: AsyncSession, ctx: SecurityContext) -> OverviewOut:
    """Indicators count executions (decision 32), in the module's time zone (D5). Routines are archived
    (remodeling decision 184): nothing is scheduled or overdue any more."""
    zone = ZoneInfo(DEFAULT_TIMEZONE)
    today = local_today(DEFAULT_TIMEZONE)
    month_start = datetime(today.year, today.month, 1, tzinfo=zone)
    next_month = (month_start + timedelta(days=32)).replace(day=1)
    counts = await repository.overview_counts(
        session, company_id=ctx.company_id, month_start=month_start, month_end=next_month
    )
    return OverviewOut(
        today=today,
        in_progress=counts["in_progress"],
        awaiting_validation=counts["awaiting_validation"],
        completed_this_month=counts["completed_this_month"],
        last_complete_count_at=await repository.last_complete_cut(session, company_id=ctx.company_id),
    )


async def list_responsibles(session: AsyncSession, ctx: SecurityContext) -> list[ResponsibleOut]:
    """Active admins, stockists and cooks of the company, by name (Stock-Count 51: a card may be a cook's).
    The team lists active (pending included) members first, so the first page holds them (D9)."""
    members, _ = await list_members(
        session, company_id=ctx.company_id, filters=MemberFilters(), params=PaginationParams(page=1, page_size=RESPONSIBLES_PAGE)
    )
    able = [member for member in members if member.is_active and member.role in CARD_RESPONSIBLE_ROLES]
    return [
        ResponsibleOut(id=member.user_id, name=member.name, role=member.role.value)
        for member in sorted(able, key=lambda member: (normalize_name(member.name), str(member.user_id)))
    ]
