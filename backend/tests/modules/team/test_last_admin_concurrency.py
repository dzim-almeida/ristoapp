"""Team 03: last admin rule and pending deletion under real concurrency (decision 10).

Real sessions and commits; the first request holds its locks for a moment, so the
second one always arrives while the first transaction is still open.
"""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.database.session import get_db
from src.main import app
from src.modules.auth import public as auth
from src.modules.auth.database.model import Company, CompanyMember, User
from tests.modules.team.conftest import bearer, create_company, create_member

pytestmark = pytest.mark.anyio

BASE = "/api/v1/team/members"


@pytest.fixture
async def two_admins(db_engine):
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        company = await create_company(session, "Dois Admins")
        a_user, a_member = await create_member(session, company, name="Admin A", role="admin")
        b_user, b_member = await create_member(session, company, name="Admin B", role="admin")
        await session.commit()
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield {
            "factory": factory,
            "company": company,
            "a": (bearer(a_user, company, "admin"), a_member),
            "b": (bearer(b_user, company, "admin"), b_member),
        }
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await session.execute(delete(User).where(User.id.in_([a_user.id, b_user.id])))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


@pytest.fixture
def slow_first_lock(monkeypatch):
    """The first request to lock the admins keeps the lock for 0.3 s."""
    original = auth.lock_active_admins
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        calls += 1
        locked = await original(*args, **kwargs)
        if calls == 1:
            await asyncio.sleep(0.3)
        return locked

    monkeypatch.setattr(auth, "lock_active_admins", slow)


async def active_admins(factory, company) -> int:
    async with factory() as session:
        return await session.scalar(
            select(func.count())
            .select_from(CompanyMember)
            .where(
                CompanyMember.company_id == company.id,
                CompanyMember.role == "admin",
                CompanyMember.is_active.is_(True),
            )
        )


async def race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.gather(one, two)


def demote(headers, member):
    return lambda client: client.patch(f"{BASE}/{member.id}/role", headers=headers, json={"role": "cook"})


def deactivate(headers, member):
    return lambda client: client.patch(f"{BASE}/{member.id}/status", headers=headers, json={"is_active": False})


@pytest.mark.parametrize(
    ("first", "second"),
    [
        pytest.param(demote, demote, id="case-43-demote-each-other"),
        pytest.param(deactivate, deactivate, id="case-44-deactivate-each-other"),
        pytest.param(demote, deactivate, id="case-45-demote-and-deactivate"),
    ],
)
async def test_two_admins_never_remove_each_other(two_admins, slow_first_lock, first, second):
    """Team 03 · cases 43, 44 and 45."""
    a_headers, a_member = two_admins["a"]
    b_headers, b_member = two_admins["b"]

    responses = await race(first(a_headers, b_member), second(b_headers, a_member))

    assert sorted(r.status_code for r in responses) == [200, 409]
    conflict = next(r for r in responses if r.status_code == 409)
    assert conflict.json()["error"]["code"] == "LAST_ADMIN_CANNOT_BE_REMOVED"
    assert await active_admins(two_admins["factory"], two_admins["company"]) == 1


async def test_deletion_while_the_member_changes_the_password(two_admins, monkeypatch):
    """Team 03 · case 46: the change holds the user row; the deletion sees a verified member."""
    from src.modules.auth.database import repository

    factory, company = two_admins["factory"], two_admins["company"]
    a_headers, _ = two_admins["a"]
    async with factory() as session:
        admin_id = await session.scalar(select(User.id).where(User.name == "Admin A"))
        issued = await auth.create_member_user(
            session,
            company_id=company.id,
            name="Pendente Corrida",
            email="pendente.corrida@ristoapp.com.br",
            phone=None,
            role=auth.CompanyRole.COOK,
            issued_by=admin_id,
        )
        await session.commit()

    original = repository.get_user_for_update

    async def slow_lock(*args, **kwargs):
        user = await original(*args, **kwargs)
        await asyncio.sleep(0.3)
        return user

    monkeypatch.setattr(repository, "get_user_for_update", slow_lock)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            login = await client.post(
                "/api/v1/auth/login",
                json={"email": "pendente.corrida@ristoapp.com.br", "password": issued.temporary_password},
            )
            token = login.json()["data"]["challenge_token"]
            changing = asyncio.create_task(
                client.post(
                    "/api/v1/auth/change-password",
                    json={"challenge_token": token, "new_password": "SenhaNova123!", "accept_terms": True},
                )
            )
            await asyncio.sleep(0.1)
            deleting = asyncio.create_task(client.delete(f"{BASE}/{issued.member.member_id}", headers=a_headers))
            change, deletion = await asyncio.gather(changing, deleting)

        assert (deletion.status_code, change.status_code) in [(204, 401), (409, 200)]
        if deletion.status_code == 409:
            assert deletion.json()["error"]["code"] == "MEMBER_ALREADY_VERIFIED"
        async with factory() as session:
            remaining = await session.scalar(
                select(func.count()).select_from(User).where(User.id == issued.member.user_id)
            )
        assert remaining == (1 if change.status_code == 200 else 0)
    finally:
        async with factory() as session:
            await session.execute(delete(User).where(User.id == issued.member.user_id))
            await session.commit()

