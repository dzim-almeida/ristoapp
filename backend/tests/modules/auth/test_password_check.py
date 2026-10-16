"""Auth 16: verify_user_password, the password check of the signed-in user (reauthentication)."""

import logging
import uuid

import pytest
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import select, update

from src.modules.auth import credentials
from src.modules.auth.database.model import User
from src.modules.auth.public import verify_user_password
from src.modules.auth.security.password import hash_password
from tests.modules.team.conftest import create_company, create_member

pytestmark = pytest.mark.anyio

PASSWORD = "Senha@2026"


@pytest.fixture(autouse=True)
def no_password_in_logs(caplog):
    """Case 10: no test of this file leaves the password in the captured logs."""
    caplog.set_level(logging.DEBUG)
    yield
    assert PASSWORD not in caplog.text
    assert "x" * 129 not in caplog.text


@pytest.fixture
async def company(db_session):
    return await create_company(db_session, "Trattoria A")


@pytest.fixture
async def password_hash() -> str:
    return await hash_password(PASSWORD)


async def check(session, user, company, password=PASSWORD) -> bool:
    return await verify_user_password(session, user_id=user.id, company_id=company.id, password=password)


async def test_returns_true_when_the_password_is_right(db_session, company, password_hash):
    """Auth 16 · case 01."""
    user, _ = await create_member(db_session, company, role="admin", password_hash=password_hash)

    assert await check(db_session, user, company) is True


async def test_returns_false_when_the_password_is_wrong(db_session, company, password_hash):
    """Auth 16 · case 02."""
    user, _ = await create_member(db_session, company, role="admin", password_hash=password_hash)

    assert await check(db_session, user, company, "Errada@2026") is False


async def test_returns_false_for_another_company(db_session, company, password_hash):
    """Auth 16 · case 03."""
    other = await create_company(db_session, "Bistro B")
    user, _ = await create_member(db_session, company, role="admin", password_hash=password_hash)

    assert await check(db_session, user, other) is False


async def test_returns_false_when_the_user_is_inactive(db_session, company, password_hash):
    """Auth 16 · case 04."""
    user, _ = await create_member(db_session, company, role="admin", password_hash=password_hash)
    await db_session.execute(update(User).where(User.id == user.id).values(is_active=False))

    assert await check(db_session, user, company) is False


async def test_returns_false_when_the_membership_is_inactive(db_session, company, password_hash):
    """Auth 16 · case 05."""
    user, _ = await create_member(
        db_session, company, role="admin", password_hash=password_hash, is_active=False
    )

    assert await check(db_session, user, company) is False


async def test_returns_false_with_a_pending_temporary_password(db_session, company, password_hash):
    """Auth 16 · case 06."""
    user, _ = await create_member(db_session, company, role="admin", password_hash=password_hash, pending=True)

    assert await check(db_session, user, company) is False


async def test_unknown_user_spends_a_dummy_verification(db_session, company, monkeypatch):
    """Auth 16 · case 07."""
    calls: list[str] = []

    async def counting_dummy(password: str) -> None:
        calls.append("dummy")

    monkeypatch.setattr(credentials, "verify_dummy_password", counting_dummy)

    result = await verify_user_password(
        db_session, user_id=uuid.uuid4(), company_id=company.id, password=PASSWORD
    )

    assert result is False
    assert calls == ["dummy"]


async def test_nothing_is_committed_and_a_rollback_undoes_the_rehash(db_session, company):
    """Auth 16 · cases 08 and 09: the rehash stays in the caller's transaction."""
    weak = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=8192, parallelism=1),))
    old_hash = weak.hash(PASSWORD)
    user, _ = await create_member(db_session, company, role="admin", password_hash=old_hash)
    user_id = user.id  # the rollback below expires the instance
    await db_session.commit()  # setup saved; what follows runs in a new transaction

    assert await check(db_session, user, company) is True
    assert db_session.in_transaction()
    pending = await db_session.scalar(select(User.password_hash).where(User.id == user.id))
    assert pending != old_hash  # transparent rehash, flushed but not committed

    await db_session.rollback()
    stored = await db_session.scalar(select(User.password_hash).where(User.id == user_id))
    assert stored == old_hash


@pytest.mark.parametrize("password", ["", "x" * 129])
async def test_empty_or_too_long_password_skips_argon2(db_session, company, password_hash, monkeypatch, password):
    """Auth 16 · case 10."""
    user, _ = await create_member(db_session, company, role="admin", password_hash=password_hash)

    async def fail(*args, **kwargs):
        raise AssertionError("Argon2 must not run")

    monkeypatch.setattr(credentials, "verify_password", fail)
    monkeypatch.setattr(credentials, "verify_dummy_password", fail)

    assert await check(db_session, user, company, password) is False
