import uuid
from collections.abc import Collection
from datetime import datetime

from sqlalchemy import Select, and_, delete, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import (
    CnpjLookup,
    Company,
    CompanyMember,
    CompanyRole,
    RefreshToken,
    RevokeReason,
    User,
)

# add_* functions flush so ids and database defaults become available.
# None of them commits: the service owns the transaction.


async def email_exists(session: AsyncSession, email: str) -> bool:
    return bool(await session.scalar(select(exists().where(User.email == email))))


async def cnpj_exists(session: AsyncSession, cnpj: str) -> bool:
    return bool(await session.scalar(select(exists().where(Company.document == cnpj))))


async def add_user(session: AsyncSession, user: User) -> User:
    session.add(user)
    await session.flush()
    return user


async def add_company(session: AsyncSession, company: Company) -> Company:
    session.add(company)
    await session.flush()
    return company


async def add_member(session: AsyncSession, member: CompanyMember) -> CompanyMember:
    session.add(member)
    await session.flush()
    return member


async def add_refresh_token(session: AsyncSession, token: RefreshToken) -> RefreshToken:
    session.add(token)
    await session.flush()
    return token


async def get_company(session: AsyncSession, company_id: uuid.UUID) -> Company | None:
    return await session.scalar(select(Company).where(Company.id == company_id))


async def get_company_for_update(session: AsyncSession, company_id: uuid.UUID) -> Company | None:
    """Lock an active company: two admins saving the profile at once apply one after the other."""
    stmt = (
        select(Company)
        .where(Company.id == company_id, Company.is_active.is_(True))
        .with_for_update()
    )
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def get_account(
    session: AsyncSession, user_id: uuid.UUID, company_id: uuid.UUID, *, for_update: bool = False
) -> tuple[User, CompanyMember, Company] | None:
    """User, membership and company of the logged context, all active (Auth 20 §6.1).

    With for_update, locks the user row: two tabs saving the profile apply one after the other.
    """
    stmt = (
        select(User, CompanyMember, Company)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            User.id == user_id,
            Company.id == company_id,
            User.is_active.is_(True),
            CompanyMember.is_active.is_(True),
            Company.is_active.is_(True),
        )
    )
    if for_update:
        stmt = stmt.with_for_update(of=User).execution_options(populate_existing=True)
    row = (await session.execute(stmt)).one_or_none()
    return None if row is None else (row[0], row[1], row[2])


async def list_active_user_ids(
    session: AsyncSession, company_id: uuid.UUID, roles: Collection[CompanyRole]
) -> list[uuid.UUID]:
    """Users with an active account, an active link in one of the roles and an active company."""
    stmt = (
        select(User.id)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            CompanyMember.company_id == company_id,
            CompanyMember.role.in_([role.value for role in roles]),
            CompanyMember.is_active.is_(True),
            User.is_active.is_(True),
            Company.is_active.is_(True),
        )
    )
    return list(await session.scalars(stmt))


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    return await session.scalar(select(User).where(User.email == email))


async def get_user_for_update(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    """Lock the user: the password change waits for a deletion or a new temporary password."""
    stmt = select(User).where(User.id == user_id).with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def get_first_active_membership(
    session: AsyncSession, user_id: uuid.UUID
) -> tuple[CompanyMember, Company] | None:
    """MVP rule: the oldest active link to an active company.

    The id tiebreaker keeps the same user always landing in the same company.
    """
    stmt = (
        select(CompanyMember, Company)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            CompanyMember.user_id == user_id,
            CompanyMember.is_active.is_(True),
            Company.is_active.is_(True),
        )
        .order_by(CompanyMember.joined_at, CompanyMember.id)
        .limit(1)
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1]) if row else None


def _revoked(reason: RevokeReason) -> dict:
    return {"revoked_at": func.now(), "updated_at": func.now(), "revoke_reason": reason.value}


async def revoke_refresh_token_by_hash(
    session: AsyncSession, token_hash: str, reason: RevokeReason
) -> None:
    # Only unrevoked tokens: the original revoked_at decides between REFRESH_RACE
    # and reuse (Spec 06). Validity and owner are not checked on purpose.
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == token_hash, RefreshToken.revoked_at.is_(None))
        .values(**_revoked(reason))
    )


async def delete_expired_refresh_tokens(session: AsyncSession, user_id: uuid.UUID) -> None:
    # Only expired ones: revoked tokens still within validity are needed to
    # detect refresh token reuse (Spec 06).
    await session.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.expires_at < func.now(),
        )
    )


async def get_refresh_token_for_update(
    session: AsyncSession, token_hash: str
) -> RefreshToken | None:
    # Row lock: a concurrent request with the same token waits for this
    # transaction and then sees the token already revoked.
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
    return await session.scalar(stmt)


async def get_session_context(
    session: AsyncSession, user_id: uuid.UUID, company_id: uuid.UUID
) -> tuple[User, CompanyMember, Company] | None:
    """User, link and company of the session, only if all three are still active.

    A user waiting to replace a temporary password has no session either: login only
    gives them the password step, and a new temporary password ends the ones they had
    (Spec 06 revision 5).
    """
    stmt = (
        select(User, CompanyMember, Company)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            User.id == user_id,
            Company.id == company_id,
            User.is_active.is_(True),
            User.must_change_password.is_(False),
            CompanyMember.is_active.is_(True),
            Company.is_active.is_(True),
        )
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1], row[2]) if row else None


async def revoke_all_user_tokens(
    session: AsyncSession, user_id: uuid.UUID, reason: RevokeReason
) -> None:
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(**_revoked(reason))
    )


# --- members (Spec 13 §6.5) ------------------------------------------------------------------
# Every query below filters by company_id: a member of another company does not exist.


async def get_email_company_link(
    session: AsyncSession, email: str, company_id: uuid.UUID
) -> tuple[uuid.UUID, uuid.UUID | None] | None:
    """(user id, membership id in this company or None), or None for an unknown e-mail."""
    stmt = (
        select(User.id, CompanyMember.id)
        .outerjoin(
            CompanyMember,
            and_(CompanyMember.user_id == User.id, CompanyMember.company_id == company_id),
        )
        .where(User.email == email)
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1]) if row else None


def _members_of(company_id: uuid.UUID) -> Select[tuple[CompanyMember, User]]:
    return (
        select(CompanyMember, User)
        .join(User, User.id == CompanyMember.user_id)
        .where(CompanyMember.company_id == company_id)
    )


async def get_member(
    session: AsyncSession, company_id: uuid.UUID, member_id: uuid.UUID, *, for_update: bool = False
) -> tuple[CompanyMember, User] | None:
    stmt = _members_of(company_id).where(CompanyMember.id == member_id)
    if for_update:
        # Both rows: the callers change the link (role, status) or the user (password, profile)
        stmt = stmt.with_for_update(of=[CompanyMember, User])
    # populate_existing: a row re-read under the lock must replace a stale copy in the session
    row = (await session.execute(stmt.execution_options(populate_existing=True))).first()
    return (row[0], row[1]) if row else None


async def get_active_member_by_user(
    session: AsyncSession, company_id: uuid.UUID, user_id: uuid.UUID
) -> tuple[CompanyMember, User] | None:
    """The membership of the user in this company, only if user, link and company are active
    (Auth 17). A pending temporary password does not matter here: the PIN outlives it."""
    stmt = (
        _members_of(company_id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            CompanyMember.user_id == user_id,
            CompanyMember.is_active.is_(True),
            User.is_active.is_(True),
            Company.is_active.is_(True),
        )
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1]) if row else None


def _escape_like(value: str) -> str:
    """Make % and _ literal in an ILIKE pattern (escape character: backslash)."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def list_members(
    session: AsyncSession,
    company_id: uuid.UUID,
    *,
    role: CompanyRole | None,
    status: str | None,
    search: str | None,
    offset: int,
    limit: int,
) -> tuple[list[tuple[CompanyMember, User]], int]:
    stmt = _members_of(company_id)
    if role is not None:
        stmt = stmt.where(CompanyMember.role == role.value)
    match status:
        case "active":
            stmt = stmt.where(CompanyMember.is_active.is_(True), User.must_change_password.is_(False))
        case "pending":
            stmt = stmt.where(CompanyMember.is_active.is_(True), User.must_change_password.is_(True))
        case "inactive":
            stmt = stmt.where(CompanyMember.is_active.is_(False))
    if search:
        pattern = f"%{_escape_like(search)}%"
        stmt = stmt.where(
            or_(User.name.ilike(pattern, escape="\\"), User.email.ilike(pattern, escape="\\"))
        )

    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    page = stmt.order_by(
        CompanyMember.is_active.desc(), CompanyMember.joined_at, CompanyMember.id
    ).offset(offset).limit(limit)
    rows = (await session.execute(page)).all()
    return [(row[0], row[1]) for row in rows], total or 0


async def count_active_members_by_role(
    session: AsyncSession, company_id: uuid.UUID
) -> dict[str, int]:
    stmt = (
        select(CompanyMember.role, func.count())
        .where(CompanyMember.company_id == company_id, CompanyMember.is_active.is_(True))
        .group_by(CompanyMember.role)
    )
    return {role: total for role, total in (await session.execute(stmt)).all()}


async def lock_active_admins(session: AsyncSession, company_id: uuid.UUID) -> list[uuid.UUID]:
    # Ordered by id: concurrent transactions take the locks in the same order
    stmt = (
        select(CompanyMember.id)
        .where(
            CompanyMember.company_id == company_id,
            CompanyMember.role == CompanyRole.ADMIN.value,
            CompanyMember.is_active.is_(True),
        )
        .order_by(CompanyMember.id)
        .with_for_update()
    )
    return list(await session.scalars(stmt))


async def revoke_company_user_tokens(
    session: AsyncSession, user_id: uuid.UUID, company_id: uuid.UUID, reason: RevokeReason
) -> None:
    await session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.company_id == company_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(**_revoked(reason))
    )


async def delete_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    # The database cascades remove the memberships and the refresh tokens
    await session.execute(delete(User).where(User.id == user_id))


# --- CNPJ lookups (Auth 19) ------------------------------------------------------------------


async def count_cnpj_lookups(
    session: AsyncSession, *, since: datetime, ip: str | None = None
) -> int:
    """Lookups since a moment: of one IP, or of every IP when ip is None."""
    stmt = select(func.count()).select_from(CnpjLookup).where(CnpjLookup.requested_at >= since)
    if ip is not None:
        stmt = stmt.where(CnpjLookup.ip == ip)
    return (await session.execute(stmt)).scalar_one()


async def add_cnpj_lookup(session: AsyncSession, lookup: CnpjLookup) -> CnpjLookup:
    session.add(lookup)
    await session.flush()
    return lookup


async def delete_cnpj_lookups_before(session: AsyncSession, moment: datetime) -> None:
    await session.execute(delete(CnpjLookup).where(CnpjLookup.requested_at < moment))


# --- sessions of the logged user (Auth 21) ---------------------------------------------------


def _active_sessions(user_id: uuid.UUID, company_id: uuid.UUID):
    return (
        RefreshToken.user_id == user_id,
        RefreshToken.company_id == company_id,
        RefreshToken.revoked_at.is_(None),
        RefreshToken.expires_at > func.now(),
    )


async def list_active_sessions(
    session: AsyncSession, user_id: uuid.UUID, company_id: uuid.UUID, *, limit: int
) -> list[RefreshToken]:
    stmt = (
        select(RefreshToken)
        .where(*_active_sessions(user_id, company_id))
        .order_by(RefreshToken.created_at.desc(), RefreshToken.id.desc())
        .limit(limit)
    )
    return list(await session.scalars(stmt))


async def get_active_session_for_update(
    session: AsyncSession, user_id: uuid.UUID, company_id: uuid.UUID, session_id: uuid.UUID
) -> RefreshToken | None:
    stmt = (
        select(RefreshToken)
        .where(RefreshToken.id == session_id, *_active_sessions(user_id, company_id))
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return await session.scalar(stmt)


async def revoke_other_sessions(
    session: AsyncSession,
    user_id: uuid.UUID,
    company_id: uuid.UUID,
    *,
    keep_token_hash: str | None,
    reason: RevokeReason,
) -> int:
    """Revoke the active sessions of the user in the company, except the one kept. Returns the count."""
    stmt = update(RefreshToken).where(*_active_sessions(user_id, company_id))
    if keep_token_hash is not None:
        stmt = stmt.where(RefreshToken.token_hash != keep_token_hash)
    result = await session.execute(stmt.values(**_revoked(reason)))
    return result.rowcount
