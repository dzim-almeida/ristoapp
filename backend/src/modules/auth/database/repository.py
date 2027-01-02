import uuid
from datetime import datetime

from sqlalchemy import Select, and_, delete, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import (
    Company,
    CompanyMember,
    CompanyRole,
    LoginThrottle,
    PasswordResetCode,
    RefreshToken,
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


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    return await session.scalar(select(User).where(User.email == email))


async def get_user_for_update(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    """Lock the user: the password change waits for a deletion or a new temporary password."""
    stmt = select(User).where(User.id == user_id).with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def get_user_for_login(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    """Lock the user at the end of the password check (the login version of lock_user).

    populate_existing: the copy read before Argon2 may be stale.
    """
    stmt = select(User).where(User.id == user_id).with_for_update(key_share=True)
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
    # populate_existing: the link is read again under the user lock (Auth 25)
    row = (await session.execute(stmt.execution_options(populate_existing=True))).first()
    return (row[0], row[1]) if row else None


async def revoke_refresh_token_by_hash(session: AsyncSession, token_hash: str) -> None:
    # Only unrevoked tokens: the original revoked_at decides between REFRESH_RACE
    # and reuse (Spec 06). Validity and owner are not checked on purpose.
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == token_hash, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=func.now(), updated_at=func.now())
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


# --- lock order of auth: `users` before `refresh_tokens` (Auth 24) -------------------------------
# Whoever opens, renews or ends sessions of a user locks the user row before touching its tokens.
# So an ending waits for a request in flight and then deletes what that request inserted, and the
# two never wait for each other.


async def lock_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    # FOR NO KEY UPDATE: rows that reference the user can still be inserted
    await session.execute(select(User.id).where(User.id == user_id).with_for_update(key_share=True))


async def get_refresh_token_owner(session: AsyncSession, token_hash: str) -> uuid.UUID | None:
    """Whose token it is, without locking: only to know which user to lock."""
    return await session.scalar(
        select(RefreshToken.user_id).where(RefreshToken.token_hash == token_hash)
    )


async def get_refresh_token_for_update(
    session: AsyncSession, token_hash: str
) -> RefreshToken | None:
    # Row lock: a logout or a login on the same token waits for this transaction.
    # populate_existing: the row may have changed while waiting for the user lock
    stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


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


async def delete_user_tokens_except(
    session: AsyncSession, user_id: uuid.UUID, keep_token_hash: str | None
) -> None:
    """Ends every session of the user but the one of this cookie, by deleting the rows (Auth 18
    and 24).

    Not `revoked_at`: a revoked token that comes back after the grace period is read as a theft
    (Spec 06) and ends every session of the user, the ones opened later included. An unknown
    token is just an invalid session. Without a cookie, `keep_token_hash` is None and every
    session goes."""
    stmt = delete(RefreshToken).where(RefreshToken.user_id == user_id)
    if keep_token_hash is not None:
        stmt = stmt.where(RefreshToken.token_hash != keep_token_hash)
    await session.execute(stmt)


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
    # populate_existing: the caller decides permissions with this row, so a copy already in the
    # session must not outlive a change committed by another request (Team 06)
    row = (await session.execute(stmt.execution_options(populate_existing=True))).first()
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
    # Every active admin link is locked, but only who can act is returned: an admin who never
    # did the first access, or with a disabled account, does not keep the company managed.
    # Ordered by id: concurrent transactions take the locks in the same order
    can_act = and_(User.is_active.is_(True), User.must_change_password.is_(False))
    stmt = (
        select(CompanyMember.id, can_act)
        .join(User, User.id == CompanyMember.user_id)
        .where(
            CompanyMember.company_id == company_id,
            CompanyMember.role == CompanyRole.ADMIN.value,
            CompanyMember.is_active.is_(True),
        )
        .order_by(CompanyMember.id)
        .with_for_update(of=CompanyMember)
    )
    return [member_id for member_id, acts in (await session.execute(stmt)).all() if acts]


async def delete_company_user_tokens(
    session: AsyncSession, user_id: uuid.UUID, company_id: uuid.UUID
) -> None:
    """Ends the user's sessions in this company only, by deleting the rows (see
    delete_user_tokens_except)."""
    await session.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user_id, RefreshToken.company_id == company_id
        )
    )


async def delete_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    # The database cascades remove the memberships and the refresh tokens
    await session.execute(delete(User).where(User.id == user_id))


# --- password reset (Auth 19) ------------------------------------------------------------------


async def get_password_reset_candidate(session: AsyncSession, email: str) -> User | None:
    """The user may get a reset code: active, active admin link, active company, terms
    accepted once (L1; Auth 19 D2). Anyone else gets nothing, with the same answer."""
    stmt = (
        select(User)
        .join(CompanyMember, CompanyMember.user_id == User.id)
        .join(Company, Company.id == CompanyMember.company_id)
        .where(
            User.email == email,
            User.is_active.is_(True),
            User.terms_accepted_at.is_not(None),
            CompanyMember.is_active.is_(True),
            CompanyMember.role == CompanyRole.ADMIN,
            Company.is_active.is_(True),
        )
    )
    return await session.scalar(stmt)


async def count_reset_codes_since(session: AsyncSession, user_id: uuid.UUID, since: datetime) -> int:
    """Every code issued in the window, revoked ones included (L7)."""
    stmt = select(func.count()).select_from(PasswordResetCode).where(
        PasswordResetCode.user_id == user_id, PasswordResetCode.created_at >= since
    )
    return (await session.scalar(stmt)) or 0


async def add_reset_code(session: AsyncSession, row: PasswordResetCode) -> PasswordResetCode:
    session.add(row)
    await session.flush()
    return row


async def revoke_open_reset_codes(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Every code not used yet, confirmed or not (new request, L6)."""
    await session.execute(
        update(PasswordResetCode)
        .where(
            PasswordResetCode.user_id == user_id,
            PasswordResetCode.used_at.is_(None),
            PasswordResetCode.revoked_at.is_(None),
        )
        .values(revoked_at=func.now(), updated_at=func.now())
    )


async def get_open_reset_code_for_update(session: AsyncSession, user_id: uuid.UUID) -> PasswordResetCode | None:
    """The code waiting to be typed. A new request revokes the others, so there is one at most."""
    stmt = (
        select(PasswordResetCode)
        .where(
            PasswordResetCode.user_id == user_id,
            PasswordResetCode.verified_at.is_(None),
            PasswordResetCode.used_at.is_(None),
            PasswordResetCode.revoked_at.is_(None),
            PasswordResetCode.expires_at > func.now(),
        )
        .order_by(PasswordResetCode.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def get_reset_code_for_update(session: AsyncSession, reset_id: uuid.UUID) -> PasswordResetCode | None:
    stmt = select(PasswordResetCode).where(PasswordResetCode.id == reset_id).with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


# --- attempt limit (Auth 25) -------------------------------------------------------------------
# A throttle row is always the last lock a transaction takes, so no one waits in a circle.


async def upsert_login_throttle(
    session: AsyncSession, *, scope: str, key_hash: str, subject_hash: str, now: datetime
) -> LoginThrottle:
    """Creates or locks the bucket in one statement; the row stays locked until the commit."""
    stmt = (
        insert(LoginThrottle)
        .values(
            scope=scope,
            key_hash=key_hash,
            subject_hash=subject_hash,
            window_started_at=now,
            last_attempt_at=now,
        )
        .on_conflict_do_update(
            index_elements=[LoginThrottle.key_hash], set_={"updated_at": func.now()}
        )
        .returning(LoginThrottle)
    )
    return (await session.scalars(stmt.execution_options(populate_existing=True))).one()


async def delete_login_throttle(session: AsyncSession, key_hash: str) -> None:
    await session.execute(delete(LoginThrottle).where(LoginThrottle.key_hash == key_hash))


async def delete_login_throttles_of(session: AsyncSession, subject_hashes: list[str]) -> None:
    await session.execute(
        delete(LoginThrottle).where(LoginThrottle.subject_hash.in_(subject_hashes))
    )


async def delete_stale_login_throttles(
    session: AsyncSession, *, idle_since: datetime, now: datetime, limit: int
) -> None:
    """Rows in use by another transaction are left for the next time (SKIP LOCKED)."""
    stale = (
        select(LoginThrottle.id)
        .where(
            LoginThrottle.last_attempt_at < idle_since,
            or_(LoginThrottle.locked_until.is_(None), LoginThrottle.locked_until <= now),
        )
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    ids = list(await session.scalars(stale))
    if ids:
        await session.execute(delete(LoginThrottle).where(LoginThrottle.id.in_(ids)))
