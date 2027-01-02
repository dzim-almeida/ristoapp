"""Use cases of the team module. Members live in the auth tables and are reached only
through the auth public contract (Spec 13); the company always comes from the token."""

import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError
from src.modules.auth import public as auth
from src.modules.team.errors import (
    cannot_modify_self,
    email_already_registered,
    forbidden_role,
    last_admin_cannot_be_removed,
    member_already_exists,
    member_already_verified,
    member_not_found,
    owner_only_action,
    owner_protected,
)
from src.modules.team.schema import (
    CheckEmailOut,
    CheckEmailRequest,
    CreatedMemberOut,
    CreateMemberRequest,
    EmailAvailability,
    IssuedPasswordOut,
    ListMembersQuery,
    MemberStatus,
    TeamMemberOut,
    TeamSummaryOut,
    UpdateProfileRequest,
    UpdateRoleRequest,
    UpdateStatusRequest,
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
    # Before anything about the e-mail and before the Argon2 hash. No lock: creating just
    # before or just after a concurrent demotion are both valid orders.
    actor = await _require_acting_admin(session, ctx)
    if data.role == auth.CompanyRole.ADMIN and not actor.is_owner:
        raise _refused(owner_only_action(), ctx)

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


# --- member lifecycle (Team 03) ---------------------------------------------------------------
# Checks always in the same order (Team 06 §5): 403 (caller is no longer an admin) -> 404 (other
# company or unknown) -> 403 (self) -> 403 (owner) -> 403 (admin) -> 409.


async def _require_acting_admin(session: AsyncSession, ctx: auth.SecurityContext) -> auth.MemberInfo:
    """The token keeps the role for up to 15 minutes after a demotion: the database decides."""
    actor = await auth.get_active_member_by_user(
        session, company_id=ctx.company_id, user_id=ctx.user_id
    )
    if actor is None or actor.role != auth.CompanyRole.ADMIN or actor.must_change_password:
        raise forbidden_role()
    return actor


def _refused(error: AppError, ctx: auth.SecurityContext, member_id: uuid.UUID | None = None) -> AppError:
    """Log an attempt on the owner or on an admin. Ids only; `error` and not `code`, which the
    log filter masks."""
    extra = {"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "error": error.code}
    if member_id is not None:
        extra["member_id"] = str(member_id)
    logger.warning("team_member_change_refused", extra=extra)
    return error


async def _load_target(
    session: AsyncSession,
    ctx: auth.SecurityContext,
    member_id: uuid.UUID,
    *,
    new_role: auth.CompanyRole | None = None,
    allow_self: bool = False,
) -> tuple[auth.MemberInfo, list[uuid.UUID]]:
    """Lock, read the member and check who may change it. Every write locks in the same order
    (company admins, then the member), so two concurrent actions never deadlock; the caller is
    read after the locks, to see a demotion committed while this request waited."""
    admins = await auth.lock_active_admins(session, company_id=ctx.company_id)
    member = await auth.get_member(
        session, company_id=ctx.company_id, member_id=member_id, for_update=True
    )
    actor = await _require_acting_admin(session, ctx)
    if member is None:
        raise member_not_found()
    # The token carries the user id, not the member id
    if member.user_id == ctx.user_id:
        if not allow_self:
            raise cannot_modify_self()
        return member, admins  # the own profile: nothing below is about oneself
    if member.is_owner:
        raise _refused(owner_protected(), ctx, member_id)
    if not actor.is_owner and auth.CompanyRole.ADMIN in (member.role, new_role):
        raise _refused(owner_only_action(), ctx, member_id)
    return member, admins


def _guard_last_admin(member: auth.MemberInfo, admins: list[uuid.UUID]) -> None:
    """The count comes from the locked rows, not from the token: an admin demoted a moment
    ago still holds an admin token for up to 15 minutes."""
    if member.member_id in admins and len(admins) <= 1:
        raise last_admin_cannot_be_removed()


def _log(event: str, ctx: auth.SecurityContext, member: auth.MemberInfo, **extra: str) -> None:
    # Ids only: never the name, the e-mail, the phone or a password
    logger.info(
        event,
        extra={
            "company_id": str(ctx.company_id),
            "member_id": str(member.member_id),
            "actor_id": str(ctx.user_id),
            **extra,
        },
    )


async def change_role(
    session: AsyncSession, ctx: auth.SecurityContext, member_id: uuid.UUID, data: UpdateRoleRequest
) -> TeamMemberOut:
    """Sessions are kept: the new role is read on the member's next refresh (decision 4)."""
    member, admins = await _load_target(session, ctx, member_id, new_role=data.role)
    if member.role == data.role:
        return to_member_out(member)  # idempotent: no write
    if member.role == auth.CompanyRole.ADMIN:
        _guard_last_admin(member, admins)
    updated = await auth.update_member_role(
        session, company_id=ctx.company_id, member_id=member_id, role=data.role
    )
    await session.commit()
    _log("team_member_role_changed", ctx, updated, old_role=member.role.value, new_role=data.role.value)
    return to_member_out(updated)


async def change_status(
    session: AsyncSession, ctx: auth.SecurityContext, member_id: uuid.UUID, data: UpdateStatusRequest
) -> TeamMemberOut:
    """Deactivating revokes the member's sessions in this company (decision 3)."""
    member, admins = await _load_target(session, ctx, member_id)
    if member.is_active == data.is_active:
        return to_member_out(member)  # idempotent: no write, no second revocation
    if not data.is_active:
        _guard_last_admin(member, admins)
    updated = await auth.set_member_active(
        session, company_id=ctx.company_id, member_id=member_id, is_active=data.is_active
    )
    await session.commit()
    _log("team_member_status_changed", ctx, updated, is_active=str(data.is_active).lower())
    return to_member_out(updated)


async def update_profile(
    session: AsyncSession, ctx: auth.SecurityContext, member_id: uuid.UUID, data: UpdateProfileRequest
) -> TeamMemberOut:
    """Name and phone. Allowed on the admin's own row: it does not touch the access (decision 12)."""
    await _load_target(session, ctx, member_id, allow_self=True)
    updated = await auth.update_member_profile(
        session, company_id=ctx.company_id, member_id=member_id, name=data.name, phone=data.phone
    )
    await session.commit()
    _log("team_member_profile_updated", ctx, updated)
    return to_member_out(updated)


async def reset_password(
    session: AsyncSession, ctx: auth.SecurityContext, member_id: uuid.UUID
) -> IssuedPasswordOut:
    """New temporary password for another member (decision 15), within the owner rules.

    The rows are locked before the hash (Team 03 §6.4, user's decision): the member and the
    company admins are held for one Argon2, so the checks share the locked read.
    """
    await _load_target(session, ctx, member_id)
    issued = await auth.reset_temporary_password(
        session, company_id=ctx.company_id, member_id=member_id, issued_by=ctx.user_id
    )
    await session.commit()
    _log("team_member_password_reset", ctx, issued.member)
    return IssuedPasswordOut(
        member=to_member_out(issued.member), temporary_password=issued.temporary_password
    )


async def delete_member(session: AsyncSession, ctx: auth.SecurityContext, member_id: uuid.UUID) -> None:
    """Only a member who never did the first access; anyone else is deactivated instead."""
    member, admins = await _load_target(session, ctx, member_id)
    if not member.must_change_password:
        raise member_already_verified()
    if member.role == auth.CompanyRole.ADMIN:
        _guard_last_admin(member, admins)
    try:
        deleted = await auth.delete_pending_member(
            session, company_id=ctx.company_id, member_id=member_id
        )
    except auth.MemberAlreadyVerifiedError:
        raise member_already_verified() from None
    if not deleted:
        raise member_not_found()
    await session.commit()
    _log("team_member_deleted", ctx, member)


def to_member_out(info: auth.MemberInfo) -> TeamMemberOut:
    return TeamMemberOut(
        id=info.member_id,
        user_id=info.user_id,
        name=info.name,
        email=info.email,
        phone=info.phone,
        role=info.role,
        is_owner=info.is_owner,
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
