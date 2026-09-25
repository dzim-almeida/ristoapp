import uuid

from sqlalchemy import delete, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User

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
    """User, link and company of the session, only if all three are still active."""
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
    row = (await session.execute(stmt)).first()
    return (row[0], row[1], row[2]) if row else None


async def revoke_all_user_tokens(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=func.now(), updated_at=func.now())
    )
