"""Auth 22 §5.2: the backfill that marks the owner of the companies created before the column.

The SQL is the one the migration runs, imported from it, applied to rows created here.
"""

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import Company, CompanyMember, User

pytestmark = pytest.mark.anyio

ALEMBIC_INI = Path(__file__).resolve().parents[3] / "alembic.ini"
REVISION = "39023720fef9"
SIGNUP = datetime(2025, 3, 10, 14, 30, 0, 123456, tzinfo=UTC)
LATER = SIGNUP + timedelta(days=30)


def backfill_sql() -> str:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    return script.get_revision(REVISION).module.BACKFILL_OWNERS_SQL


async def make_company(session: AsyncSession) -> Company:
    company = Company(trade_name="Trattoria", created_at=SIGNUP, updated_at=SIGNUP)
    session.add(company)
    await session.flush()
    return company


async def make_member(
    session: AsyncSession,
    company: Company,
    *,
    created_at: datetime = SIGNUP,
    role: str = "admin",
    is_active: bool = True,
) -> CompanyMember:
    user = User(name="Fulano de Tal", email=f"user-{uuid.uuid4().hex[:8]}@ristoapp.com.br", password_hash="hash")
    session.add(user)
    await session.flush()
    member = CompanyMember(
        user_id=user.id,
        company_id=company.id,
        role=role,
        is_active=is_active,
        created_at=created_at,
        updated_at=created_at,
    )
    session.add(member)
    await session.flush()
    return member


async def run_backfill(session: AsyncSession, company: Company) -> list[uuid.UUID]:
    """Run the migration's backfill and return the owners of the company."""
    await session.execute(text(backfill_sql()))
    owners = await session.scalars(
        select(CompanyMember.id).where(CompanyMember.company_id == company.id, CompanyMember.is_owner)
    )
    return list(owners)


async def test_member_born_with_the_company_becomes_the_owner(db_session):
    """Auth 22 · case 05."""
    company = await make_company(db_session)
    founder = await make_member(db_session, company)
    await make_member(db_session, company, created_at=LATER)

    assert await run_backfill(db_session, company) == [founder.id]
    updated_at = await db_session.scalar(
        select(CompanyMember.updated_at).where(CompanyMember.id == founder.id)
    )
    assert updated_at == SIGNUP


async def test_company_without_a_member_of_its_signup_gets_no_owner(db_session):
    """Auth 22 · case 06: the oldest admin is not a substitute for the founder."""
    company = await make_company(db_session)
    await make_member(db_session, company, created_at=LATER)

    assert await run_backfill(db_session, company) == []


@pytest.mark.parametrize(
    ("role", "is_active"),
    [
        ("cook", True),  # case 07: demoted
        ("stockist", True),  # case 07: demoted
        ("admin", False),  # case 08: deactivated
    ],
)
async def test_founder_demoted_or_deactivated_leaves_no_owner(db_session, role, is_active):
    """Auth 22 · cases 07 and 08: nobody else inherits the company."""
    company = await make_company(db_session)
    await make_member(db_session, company, role=role, is_active=is_active)
    await make_member(db_session, company, created_at=LATER)

    assert await run_backfill(db_session, company) == []


@pytest.mark.parametrize("other_role", ["admin", "cook"])
async def test_two_members_with_the_signup_time_leave_no_owner(db_session, other_role):
    """Auth 22 · case 09: nothing is guessed between two candidates."""
    company = await make_company(db_session)
    await make_member(db_session, company)
    await make_member(db_session, company, role=other_role)

    assert await run_backfill(db_session, company) == []
