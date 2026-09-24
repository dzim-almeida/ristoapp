from sqlalchemy import exists, select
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
