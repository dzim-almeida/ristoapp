"""Auth 17: what the operational module uses from the auth public contract."""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth import public
from src.modules.auth.database.model import Company, CompanyMember, User

pytestmark = pytest.mark.anyio


async def _company(session: AsyncSession, *, is_active: bool = True) -> Company:
    company = Company(corporate_name="Trattoria Ltda.", trade_name="Trattoria", is_active=is_active)
    session.add(company)
    await session.flush()
    return company


async def _member(
    session: AsyncSession, company: Company, *, user_active: bool = True, member_active: bool = True, role: str = "cook"
) -> tuple[User, CompanyMember]:
    user = User(name="Marcos", email=f"cook-{uuid.uuid4().hex[:8]}@ristoapp.com.br", password_hash="hash", is_active=user_active)
    session.add(user)
    await session.flush()
    member = CompanyMember(user_id=user.id, company_id=company.id, role=role, is_active=member_active)
    session.add(member)
    await session.flush()
    return user, member


async def test_active_member_of_active_company_returns_member_info(db_session):
    """Auth 17 · case 1."""
    company = await _company(db_session)
    user, member = await _member(db_session, company, role="cook")

    info = await public.get_active_member_by_user(db_session, company_id=company.id, user_id=user.id)

    assert info is not None
    assert info.user_id == user.id
    assert info.member_id == member.id
    assert info.name == "Marcos"
    assert info.role is public.CompanyRole.COOK


@pytest.mark.parametrize(
    ("company_active", "user_active", "member_active"),
    [
        pytest.param(True, False, True, id="case-2-user-inactive"),
        pytest.param(True, True, False, id="case-3-membership-inactive"),
        pytest.param(False, True, True, id="case-4-company-inactive"),
    ],
)
async def test_inactive_user_membership_or_company_returns_none(db_session, company_active, user_active, member_active):
    """Auth 17 · cases 2 to 4."""
    company = await _company(db_session, is_active=company_active)
    user, _ = await _member(db_session, company, user_active=user_active, member_active=member_active)

    assert await public.get_active_member_by_user(db_session, company_id=company.id, user_id=user.id) is None


async def test_member_of_another_company_returns_none(db_session):
    """Auth 17 · case 5."""
    company_a = await _company(db_session)
    company_b = await _company(db_session)
    user, _ = await _member(db_session, company_a)

    assert await public.get_active_member_by_user(db_session, company_id=company_b.id, user_id=user.id) is None


async def test_origin_check_and_password_hash_are_importable_from_the_public_contract():
    """Auth 17 · case 6."""
    for name in ("verify_origin", "hash_password", "verify_password", "get_active_member_by_user"):
        assert name in public.__all__

    hashed = await public.hash_password("4821")
    ok, _ = await public.verify_password("4821", hashed)
    wrong, _ = await public.verify_password("4822", hashed)

    assert hashed != "4821"
    assert ok is True
    assert wrong is False
