"""Fixtures of the team module tests: companies, members and access tokens.

Members are inserted directly (fast, no Argon2); tests that need the real
creation path use the Spec 13 contract.
"""

import logging
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import Company, CompanyMember, CompanyRole, RefreshToken, User
from src.modules.auth.security.tokens import create_access_token, generate_refresh_token

MemberFactory = Callable[..., Awaitable[tuple[User, CompanyMember]]]


async def create_company(session: AsyncSession, name: str = "Trattoria") -> Company:
    company = Company(trade_name=name)
    session.add(company)
    await session.flush()
    return company


async def create_member(
    session: AsyncSession,
    company: Company,
    *,
    name: str = "Fulano de Tal",
    email: str | None = None,
    role: str = "cook",
    is_active: bool = True,
    pending: bool = False,
    joined_at: datetime | None = None,
    phone: str | None = None,
    password_hash: str = "hash",
    is_owner: bool = False,
) -> tuple[User, CompanyMember]:
    now = datetime.now(UTC)
    user = User(
        name=name,
        email=email or f"membro-{uuid.uuid4().hex[:8]}@ristoapp.com.br",
        password_hash=password_hash,
        phone=phone,
        must_change_password=pending,
        temporary_password_expires_at=now + timedelta(days=7) if pending else None,
        temporary_password_issued_at=now if pending else None,
    )
    session.add(user)
    await session.flush()
    member = CompanyMember(
        user_id=user.id, company_id=company.id, role=role, is_active=is_active, is_owner=is_owner
    )
    if joined_at:
        member.joined_at = joined_at
    session.add(member)
    await session.flush()
    return user, member


def bearer(user: User, company: Company, role: str | CompanyRole) -> dict[str, str]:
    token = create_access_token(
        user_id=user.id, company_id=company.id, role=CompanyRole(role), name=user.name
    )
    return {"Authorization": f"Bearer {token}"}


async def create_session_token(session: AsyncSession, user: User, company: Company) -> RefreshToken:
    token = RefreshToken(
        user_id=user.id,
        company_id=company.id,
        token_hash=uuid.uuid4().hex,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    session.add(token)
    await session.flush()
    return token


async def issue_refresh_token(session: AsyncSession, user: User, company: Company) -> str:
    """A real session of the member: returns the raw cookie value for /auth/refresh."""
    raw, token_hash = generate_refresh_token()
    session.add(
        RefreshToken(
            user_id=user.id,
            company_id=company.id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
    )
    await session.flush()
    return raw


@pytest.fixture
def make_member(db_session) -> MemberFactory:
    async def factory(company: Company, **overrides) -> tuple[User, CompanyMember]:
        return await create_member(db_session, company, **overrides)

    return factory


@pytest.fixture
async def company_a(db_session) -> Company:
    return await create_company(db_session, "Trattoria A")


@pytest.fixture
async def company_b(db_session) -> Company:
    return await create_company(db_session, "Bistro B")


@pytest.fixture
async def admin_a(db_session, company_a) -> tuple[User, CompanyMember]:
    """Admin A, the owner of company A: the one making the requests in the team tests."""
    return await create_member(
        db_session,
        company_a,
        name="Admin A",
        role="admin",
        is_owner=True,
        joined_at=datetime(2024, 1, 1, tzinfo=UTC),
    )


@pytest.fixture
def as_admin(admin_a, company_a) -> dict[str, str]:
    return bearer(admin_a[0], company_a, "admin")


def error(response) -> dict:
    return response.json()["error"]


async def snapshot(session: AsyncSession, user_id: uuid.UUID) -> tuple:
    """Everything a team write can change for one person. Columns only: never the identity map."""
    link = select(CompanyMember.role, CompanyMember.is_active, CompanyMember.is_owner).where(
        CompanyMember.user_id == user_id
    )
    account = select(
        User.name,
        User.phone,
        User.password_hash,
        User.must_change_password,
        User.temporary_password_expires_at,
        User.temporary_password_issued_at,
        User.temporary_password_issued_by,
    ).where(User.id == user_id)
    sessions = (
        select(RefreshToken.id, RefreshToken.revoked_at)
        .where(RefreshToken.user_id == user_id)
        .order_by(RefreshToken.id)
    )
    return tuple([(await session.execute(query)).all() for query in (link, account, sessions)])


@pytest.fixture
def no_temporary_password(monkeypatch):
    """A refusal comes before any temporary password and any Argon2 hash."""

    def refuse(*args, **kwargs):
        raise AssertionError("a refused request must not issue or hash a password")

    monkeypatch.setattr("src.modules.auth.members.generate_temporary_password", refuse)
    monkeypatch.setattr("src.modules.auth.members.hash_password", refuse)


@pytest.fixture
def team_logs(caplog):
    """The team logger does not propagate to the root handler used by caplog."""
    caplog.set_level(logging.DEBUG)
    logger = logging.getLogger("src.modules.team")
    logger.addHandler(caplog.handler)
    yield caplog
    logger.removeHandler(caplog.handler)
