"""Member functions of the auth public contract, used by the team module (Spec 13 §6).

Rules: no ORM model leaves this file (DTOs only), nothing here commits (the
caller owns the transaction), and every function that receives a member_id also
receives the company_id: a member of another company does not exist (None/False).
Business rules of the team module (last admin, self-edit) live in that module.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.auth.database import repository
from src.modules.auth.database.model import CompanyMember, CompanyRole, RevokeReason, User
from src.modules.auth.security.password import (
    generate_temporary_password,
    hash_password,
    temporary_password_expires_at,
)


@dataclass(frozen=True, slots=True)
class MemberInfo:
    member_id: uuid.UUID
    user_id: uuid.UUID
    name: str
    email: str
    phone: str | None
    role: CompanyRole
    is_active: bool  # company_members.is_active
    must_change_password: bool  # pending first access
    joined_at: datetime


@dataclass(frozen=True, slots=True)
class IssuedTemporaryPassword:
    member: MemberInfo
    temporary_password: str = field(repr=False)  # never in logs or reprs


class EmailStatus(StrEnum):
    AVAILABLE = "available"
    SAME_COMPANY = "same_company"
    OTHER_COMPANY = "other_company"


class MemberStatusFilter(StrEnum):
    ACTIVE = "active"  # active membership, first access done
    PENDING = "pending"  # active membership, must_change_password = true
    INACTIVE = "inactive"  # membership deactivated


@dataclass(frozen=True, slots=True)
class MemberFilters:
    role: CompanyRole | None = None
    status: MemberStatusFilter | None = None
    search: str | None = None


class MemberContractError(Exception): ...


class EmailAlreadyInUseError(MemberContractError): ...


class MemberAlreadyVerifiedError(MemberContractError): ...


async def get_email_status(session: AsyncSession, *, email: str, company_id: uuid.UUID) -> EmailStatus:
    """Status of an already normalized e-mail. An inactive member keeps the e-mail taken."""
    link = await repository.get_email_company_link(session, email, company_id)
    if link is None:
        return EmailStatus.AVAILABLE
    _, member_id = link
    return EmailStatus.SAME_COMPANY if member_id else EmailStatus.OTHER_COMPANY


async def create_member_user(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    name: str,
    email: str,
    phone: str | None,
    role: CompanyRole,
    issued_by: uuid.UUID,
) -> IssuedTemporaryPassword:
    """Create a pending user and its active membership; return the password in clear once."""
    temporary_password = generate_temporary_password()
    password_hash = await hash_password(temporary_password)  # before any insert: Argon2 is slow
    now = datetime.now(UTC)
    try:
        # Savepoint: after a duplicated e-mail the caller's session stays usable
        async with session.begin_nested():
            user = await repository.add_user(
                session,
                User(
                    name=name,
                    email=email,
                    phone=phone,
                    password_hash=password_hash,
                    must_change_password=True,
                    temporary_password_expires_at=temporary_password_expires_at(now),
                    temporary_password_issued_at=now,
                    temporary_password_issued_by=issued_by,
                ),
            )
            member = await repository.add_member(
                session, CompanyMember(user_id=user.id, company_id=company_id, role=role.value)
            )
    except IntegrityError as exc:
        if _constraint_name(exc) == "uq_users_email":
            # from None: the database message carries the e-mail
            raise EmailAlreadyInUseError from None
        raise
    return IssuedTemporaryPassword(member=_to_info(member, user), temporary_password=temporary_password)


async def get_member(
    session: AsyncSession, *, company_id: uuid.UUID, member_id: uuid.UUID, for_update: bool = False
) -> MemberInfo | None:
    """for_update locks the membership and the user rows until the caller's transaction ends."""
    row = await repository.get_member(session, company_id, member_id, for_update=for_update)
    return _to_info(*row) if row else None


async def get_active_member_by_user(
    session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID
) -> MemberInfo | None:
    """The member able to operate (Auth 17; operational decision 23): active user, active link
    and active company, read from the database. None never says why, so nothing of another
    company leaks."""
    row = await repository.get_active_member_by_user(session, company_id, user_id)
    return _to_info(*row) if row else None


async def list_active_user_ids(
    session: AsyncSession, *, company_id: uuid.UUID, roles: Collection[CompanyRole]
) -> list[uuid.UUID]:
    """Ids of who can receive the company's notices (Settings 03): active user, link in one
    of the roles and active company. Ids only, nothing else leaves the auth module."""
    return await repository.list_active_user_ids(session, company_id, roles)


async def list_members(
    session: AsyncSession, *, company_id: uuid.UUID, filters: MemberFilters, params: PaginationParams
) -> tuple[list[MemberInfo], int]:
    """Active (pending included) first, then joined_at; search in name and e-mail is literal."""
    rows, total = await repository.list_members(
        session,
        company_id,
        role=filters.role,
        status=filters.status.value if filters.status else None,
        search=filters.search,
        offset=params.offset,
        limit=params.page_size,
    )
    return [_to_info(member, user) for member, user in rows], total


async def count_active_members_by_role(
    session: AsyncSession, *, company_id: uuid.UUID
) -> dict[CompanyRole, int]:
    """Active memberships per role, pending included. Roles without anyone are left out."""
    counts = await repository.count_active_members_by_role(session, company_id)
    return {CompanyRole(role): total for role, total in counts.items()}


async def lock_active_admins(session: AsyncSession, *, company_id: uuid.UUID) -> list[uuid.UUID]:
    """SELECT ... FOR UPDATE on the active admin memberships; returns their member ids."""
    return await repository.lock_active_admins(session, company_id)


async def update_member_role(
    session: AsyncSession, *, company_id: uuid.UUID, member_id: uuid.UUID, role: CompanyRole
) -> MemberInfo | None:
    """Sessions are kept: the new role is read on the next refresh (decision 4)."""
    row = await repository.get_member(session, company_id, member_id, for_update=True)
    if row is None:
        return None
    member, user = row
    member.role = role.value
    await session.flush()
    return _to_info(member, user)


async def set_member_active(
    session: AsyncSession, *, company_id: uuid.UUID, member_id: uuid.UUID, is_active: bool
) -> MemberInfo | None:
    """Deactivating revokes the user's sessions in this company; reactivating creates none."""
    row = await repository.get_member(session, company_id, member_id, for_update=True)
    if row is None:
        return None
    member, user = row
    member.is_active = is_active
    await session.flush()
    if not is_active:
        await repository.revoke_company_user_tokens(
            session, user.id, company_id, RevokeReason.MEMBER_ACCESS
        )
    return _to_info(member, user)


async def update_member_profile(
    session: AsyncSession, *, company_id: uuid.UUID, member_id: uuid.UUID, name: str, phone: str | None
) -> MemberInfo | None:
    """Name and phone of the member's user. The e-mail (the login) never changes here."""
    row = await repository.get_member(session, company_id, member_id, for_update=True)
    if row is None:
        return None
    member, user = row
    user.name = name
    user.phone = phone
    await session.flush()
    return _to_info(member, user)


async def reset_temporary_password(
    session: AsyncSession, *, company_id: uuid.UUID, member_id: uuid.UUID, issued_by: uuid.UUID
) -> IssuedTemporaryPassword | None:
    """New temporary password; the user is pending again and loses every session."""
    temporary_password = generate_temporary_password()
    password_hash = await hash_password(temporary_password)  # before the lock
    row = await repository.get_member(session, company_id, member_id, for_update=True)
    if row is None:
        return None
    member, user = row
    now = datetime.now(UTC)
    user.password_hash = password_hash
    user.must_change_password = True
    user.temporary_password_expires_at = temporary_password_expires_at(now)
    user.temporary_password_issued_at = now
    user.temporary_password_issued_by = issued_by
    await session.flush()
    # Everywhere, not only in this company: the old credential must stop working (D6)
    await repository.revoke_all_user_tokens(session, user.id, RevokeReason.TEMPORARY_PASSWORD)
    return IssuedTemporaryPassword(member=_to_info(member, user), temporary_password=temporary_password)


async def delete_pending_member(session: AsyncSession, *, company_id: uuid.UUID, member_id: uuid.UUID) -> bool:
    """Delete a user that never finished the first access (membership and tokens cascade).

    The pending flag is checked again under the lock: the user may have changed the
    password between the admin's screen and this call.
    """
    row = await repository.get_member(session, company_id, member_id, for_update=True)
    if row is None:
        return False
    member, user = row
    if not user.must_change_password:
        raise MemberAlreadyVerifiedError
    user_id = user.id
    # The bulk DELETE and the cascades happen in the database: drop the stale objects
    session.expunge(member)
    session.expunge(user)
    await repository.delete_user(session, user_id)
    return True


async def revoke_member_sessions(session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID) -> None:
    """Revoke the user's refresh tokens in this company only."""
    await repository.revoke_company_user_tokens(
        session, user_id, company_id, RevokeReason.MEMBER_ACCESS
    )


def _to_info(member: CompanyMember, user: User) -> MemberInfo:
    return MemberInfo(
        member_id=member.id,
        user_id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        role=CompanyRole(member.role),
        is_active=member.is_active,
        must_change_password=user.must_change_password,
        joined_at=member.joined_at,
    )


def _constraint_name(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
