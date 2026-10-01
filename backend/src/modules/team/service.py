"""Use cases of the team module. Members live in the auth tables and are reached only
through the auth public contract (Spec 13); the company always comes from the token."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth import public as auth
from src.modules.team.errors import email_already_registered, member_already_exists
from src.modules.team.schema import (
    CheckEmailOut,
    CheckEmailRequest,
    CreatedMemberOut,
    CreateMemberRequest,
    EmailAvailability,
    ListMembersQuery,
    MemberStatus,
    TeamMemberOut,
    TeamSummaryOut,
)

logger = logging.getLogger(__name__)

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


_AVAILABILITY = {
    auth.EmailStatus.AVAILABLE: EmailAvailability.AVAILABLE,
    auth.EmailStatus.SAME_COMPANY: EmailAvailability.ALREADY_MEMBER,
    auth.EmailStatus.OTHER_COMPANY: EmailAvailability.EMAIL_IN_USE,
}


async def check_email(
    session: AsyncSession, ctx: auth.SecurityContext, data: CheckEmailRequest
) -> CheckEmailOut:
    status = await auth.get_email_status(session, email=data.email, company_id=ctx.company_id)
    return CheckEmailOut(status=_AVAILABILITY[status])


async def create_member(
    session: AsyncSession, ctx: auth.SecurityContext, data: CreateMemberRequest
) -> CreatedMemberOut:
    """New employee with a temporary password, shown to the admin only in this response."""
    # 1. Common case: the right error before spending an Argon2 hash. The unique
    #    e-mail in the database still decides a race between two creations.
    match await auth.get_email_status(session, email=data.email, company_id=ctx.company_id):
        case auth.EmailStatus.SAME_COMPANY:
            raise member_already_exists()
        case auth.EmailStatus.OTHER_COMPANY:
            raise email_already_registered()

    # 2. User + membership in one transaction.
    try:
        issued = await auth.create_member_user(
            session,
            company_id=ctx.company_id,
            name=data.name,
            email=data.email,
            phone=data.phone,
            role=data.role,
            issued_by=ctx.user_id,
        )
    except auth.EmailAlreadyInUseError:
        raise email_already_registered() from None

    await session.commit()
    # Ids only: never the password, the e-mail, the name or the phone
    logger.info(
        "team_member_created",
        extra={
            "company_id": str(ctx.company_id),
            "member_id": str(issued.member.member_id),
            "actor_id": str(ctx.user_id),
            "role": data.role.value,
        },
    )
    return CreatedMemberOut(
        member=to_member_out(issued.member), temporary_password=issued.temporary_password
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
