"""Team 06 and Team 03: team writes under real concurrency (decision 10).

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
from tests.modules.team.conftest import bearer, create_company, create_member, snapshot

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
        a_user, a_member = await create_member(
            session, company, name="Admin A", role="admin", is_owner=True
        )
        b_user, b_member = await create_member(session, company, name="Admin B", role="admin")
        # Pending: every write of an admin would accept this member
        cook_user, cook_member = await create_member(session, company, name="Cozinheiro", pending=True)
        await session.commit()
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield {
            "factory": factory,
            "company": company,
            "a": (bearer(a_user, company, "admin"), a_member),
            "b": (bearer(b_user, company, "admin"), b_member),
            "cook": (cook_user, cook_member),
        }
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await session.execute(delete(User).where(User.id.in_([a_user.id, b_user.id, cook_user.id])))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


@pytest.fixture
def slow_first_lock(monkeypatch):
    """The first request to lock the admins keeps the lock for 0.3 s. The second one already has
    the members of the company loaded when it reaches the lock, as any earlier read of the request
    would leave them: what it decides after the wait must not come from those copies."""
    original = auth.lock_active_admins
    calls = 0
    loaded = []  # strong references keep the rows in the identity map of the request session

    async def slow(session, *, company_id):
        nonlocal calls
        calls += 1
        if calls == 2:
            rows = await session.execute(
                select(CompanyMember, User)
                .join(User, User.id == CompanyMember.user_id)
                .where(CompanyMember.company_id == company_id)
            )
            loaded.extend(rows.all())
        locked = await original(session, company_id=company_id)
        if calls == 1:
            await asyncio.sleep(0.3)
        return locked

    monkeypatch.setattr(auth, "lock_active_admins", slow)


async def race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.gather(one, two)


@pytest.mark.parametrize(
    ("method", "suffix", "json"),
    [
        pytest.param("PATCH", "/role", {"role": "stockist"}, id="role"),
        pytest.param("PATCH", "/status", {"is_active": False}, id="status"),
        pytest.param("PATCH", "", {"name": "Nome Trocado", "phone": None}, id="profile"),
        pytest.param("POST", "/temporary-password", None, id="temporary-password"),
        pytest.param("DELETE", "", None, id="delete"),
    ],
)
async def test_admin_demoted_while_writing(two_admins, slow_first_lock, method, suffix, json):
    """Team 06 · case 28, in place of Team 03 cases 43 to 45 (two admins who are not the owner can
    no longer remove each other): B's write waits for the demotion of B and is refused."""
    factory = two_admins["factory"]
    a_headers, _ = two_admins["a"]
    b_headers, b_member = two_admins["b"]
    cook_user, cook_member = two_admins["cook"]
    async with factory() as session:
        before = await snapshot(session, cook_user.id)

    demotion, write = await race(
        lambda client: client.patch(f"{BASE}/{b_member.id}/role", headers=a_headers, json={"role": "cook"}),
        lambda client: client.request(
            method, f"{BASE}/{cook_member.id}{suffix}", headers=b_headers, json=json
        ),
    )

    assert demotion.status_code == 200
    assert write.status_code == 403
    assert write.json()["error"]["code"] == "FORBIDDEN_ROLE"
    async with factory() as session:
        assert await snapshot(session, cook_user.id) == before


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

