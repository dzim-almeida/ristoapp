"""Use cases of the team module. Members live in the auth tables and are reached only
through the auth public contract (Spec 13); the company always comes from the token."""

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth import public as auth
from src.modules.team.schema import ListMembersQuery, MemberStatus, TeamMemberOut, TeamSummaryOut

_STATUS_FILTER = {
    MemberStatus.ACTIVE: auth.MemberStatusFilter.ACTIVE,
    MemberStatus.PENDING: auth.MemberStatusFilter.PENDING,
    MemberStatus.INACTIVE: auth.MemberStatusFilter.INACTIVE,
}


async def list_members(
    session: AsyncSession, ctx: auth.SecurityContext, query: ListMembersQuery
) -> tuple[list[TeamMemberOut], int]:
    items, total = await auth.list_members(
        session,
        company_id=ctx.company_id,
        filters=auth.MemberFilters(
            role=query.role,
            status=_STATUS_FILTER[query.status] if query.status else None,
            search=query.search,
        ),
        params=query,
    )
    return [to_member_out(item) for item in items], total


async def get_summary(session: AsyncSession, ctx: auth.SecurityContext) -> TeamSummaryOut:
    """Active members (pending included) of the whole company: the list filters do not apply."""
    counts = await auth.count_active_members_by_role(session, company_id=ctx.company_id)
    by_role = {role: counts.get(role, 0) for role in auth.CompanyRole}
    return TeamSummaryOut(
        total=sum(by_role.values()),
        admin=by_role[auth.CompanyRole.ADMIN],
        stockist=by_role[auth.CompanyRole.STOCKIST],
        cook=by_role[auth.CompanyRole.COOK],
    )


def to_member_out(info: auth.MemberInfo) -> TeamMemberOut:
    return TeamMemberOut(
        id=info.member_id,
        user_id=info.user_id,
        name=info.name,
        email=info.email,
        phone=info.phone,
        role=info.role,
        status=_status(info),
        joined_at=info.joined_at,
    )


def _status(info: auth.MemberInfo) -> MemberStatus:
    # A deactivated membership wins over the pending first access
    if not info.is_active:
        return MemberStatus.INACTIVE
    if info.must_change_password:
        return MemberStatus.PENDING
    return MemberStatus.ACTIVE
