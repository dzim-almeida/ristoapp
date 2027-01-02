"""Team 02: POST /api/v1/team/members."""

import asyncio
import re
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.database.session import get_db
from src.main import app
from src.modules.auth import public as auth
from src.modules.auth.database.model import Company, CompanyMember, User
from tests.modules.team.conftest import bearer, create_company, create_member, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/team/members"
EMAIL = "fernanda.santos@exemplo.com"
FORMAT = re.compile(r"^[A-HJKMNP-Z2-9]{4}(-[A-HJKMNP-Z2-9]{4}){2}$")


def body(**overrides) -> dict:
    values = {"email": EMAIL, "name": "Fernanda Santos", "phone": "(11) 98452-9011", "role": "stockist"}
    return {k: v for k, v in {**values, **overrides}.items() if v is not ...}


async def create(client, headers, **overrides):
    return await client.post(URL, headers=headers, json=body(**overrides))


async def users_with_email(session, email: str = EMAIL) -> int:
    return await session.scalar(select(func.count()).select_from(User).where(User.email == email))


# --- access ----------------------------------------------------------------------------------


async def test_create_member_requires_an_admin(client, make_member, company_a):
    """Team 02 · case 12."""
    stockist, _ = await make_member(company_a, role="stockist")

    without_token = await client.post(URL, json=body())
    as_stockist = await create(client, bearer(stockist, company_a, "stockist"))

    assert (without_token.status_code, as_stockist.status_code) == (401, 403)
    assert error(as_stockist)["code"] == "FORBIDDEN_ROLE"


# --- success ---------------------------------------------------------------------------------


async def test_create_member_returns_the_member_and_the_password(client, as_admin):
    """Team 02 · case 13."""
    response = await create(client, as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    member = data["member"]
    assert member["name"] == "Fernanda Santos"
    assert member["email"] == EMAIL
    assert member["phone"] == "11984529011"
    assert member["role"] == "stockist"
    assert member["status"] == "pending"
    assert member["is_owner"] is False
    assert set(member) == {
        "id", "user_id", "name", "email", "phone", "role", "is_owner", "status", "joined_at"
    }
    assert FORMAT.match(data["temporary_password"])


async def test_created_member_is_stored_pending_in_the_token_company(
    client, db_session, as_admin, admin_a, company_a
):
    """Team 02 · case 14."""
    member_id = (await create(client, as_admin)).json()["data"]["member"]["id"]

    db_session.expunge_all()
    user = await db_session.scalar(select(User).where(User.email == EMAIL))
    member = await db_session.scalar(select(CompanyMember).where(CompanyMember.id == uuid.UUID(member_id)))
    assert user.must_change_password is True
    assert user.temporary_password_issued_by == admin_a[0].id
    assert (member.user_id, member.company_id, member.role, member.is_active) == (
        user.id,
        company_a.id,
        "stockist",
        True,
    )


async def test_masked_phone_is_stored_as_digits(client, db_session, as_admin):
    """Team 02 · case 15."""
    await create(client, as_admin, phone="(11) 3412-5678")

    db_session.expunge_all()
    assert await db_session.scalar(select(User.phone).where(User.email == EMAIL)) == "1134125678"


@pytest.mark.parametrize("phone", [..., None, "", "   "], ids=["missing", "null", "empty", "blank"])
async def test_phone_is_optional(client, as_admin, phone):
    """Team 02 · case 16."""
    response = await create(client, as_admin, phone=phone)

    assert response.status_code == 201, response.text
    assert response.json()["data"]["member"]["phone"] is None


async def test_the_returned_password_starts_the_password_step(client, as_admin):
    """Team 02 · case 17."""
    password = (await create(client, as_admin)).json()["data"]["temporary_password"]

    response = await client.post("/api/v1/auth/login", json={"email": EMAIL, "password": password})

    assert response.status_code == 200
    assert response.json()["data"]["next_step"] == "change_password"


async def test_created_member_shows_in_the_list_and_the_summary(client, as_admin):
    """Team 02 · case 18."""
    await create(client, as_admin)

    listed = await client.get(URL, headers=as_admin, params={"status": "pending"})
    summary = await client.get(f"{URL}/summary", headers=as_admin)

    assert [m["email"] for m in listed.json()["data"]] == [EMAIL]
    assert summary.json()["data"]["stockist"] == 1


async def test_admin_can_create_another_admin(client, as_admin):
    """Team 02 · case 26."""
    response = await create(client, as_admin, role="admin")

    assert response.status_code == 201
    assert response.json()["data"]["member"]["role"] == "admin"


# --- conflicts -------------------------------------------------------------------------------


async def test_email_of_this_team_is_member_already_exists(
    client, db_session, as_admin, make_member, company_a
):
    """Team 02 · case 19."""
    await make_member(company_a, email=EMAIL, is_active=False)

    response = await create(client, as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "MEMBER_ALREADY_EXISTS"
    assert error(response)["field"] == "email"
    assert await users_with_email(db_session) == 1


async def test_email_of_another_restaurant_is_already_registered(
    client, db_session, as_admin, make_member, company_b
):
    """Team 02 · case 20."""
    await make_member(company_b, email=EMAIL)

    response = await create(client, as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "EMAIL_ALREADY_REGISTERED"
    assert error(response)["field"] == "email"
    assert error(response)["message"] == "Este e-mail já está em uso no RistoApp."
    assert await users_with_email(db_session) == 1


@pytest.fixture
async def committed(db_engine):
    """Real sessions and commits: the race between two creations happens in the database."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        company = await create_company(session, "Corrida")
        admin, _ = await create_member(session, company, role="admin")
        await session.commit()
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield factory, bearer(admin, company, "admin")
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await session.execute(delete(User).where(User.email == EMAIL))
            await session.execute(delete(User).where(User.id == admin.id))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


async def test_concurrent_creations_with_the_same_email(committed, monkeypatch):
    """Team 02 · case 21."""
    factory, headers = committed
    original = auth.create_member_user
    calls = 0

    async def slow_first(*args, **kwargs):
        # The first creation keeps its transaction open after the insert, so the
        # second one passes the pre-check and then waits on the unique e-mail
        nonlocal calls
        calls += 1
        issued = await original(*args, **kwargs)
        if calls == 1:
            await asyncio.sleep(0.4)
        return issued

    monkeypatch.setattr(auth, "create_member_user", slow_first)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        first = asyncio.create_task(create(client, headers))
        await asyncio.sleep(0.1)
        second = asyncio.create_task(create(client, headers))
        responses = await asyncio.gather(first, second)

    assert sorted(r.status_code for r in responses) == [201, 409]
    conflict = next(r for r in responses if r.status_code == 409)
    assert error(conflict)["code"] == "EMAIL_ALREADY_REGISTERED"
    async with factory() as session:
        assert await users_with_email(session) == 1


# --- validation ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        pytest.param({"role": "manager"}, "role", id="case-22-role"),
        pytest.param({"name": ...}, "name", id="case-23-missing-name"),
        pytest.param({"name": "   "}, "name", id="case-23-blank-name"),
        pytest.param({"phone": "123"}, "phone", id="case-24-phone"),
    ],
)
async def test_invalid_field_is_a_validation_error(client, as_admin, overrides, field):
    """Team 02 · cases 22, 23 and 24."""
    response = await create(client, as_admin, **overrides)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert field in [d["field"] for d in error(response)["details"]]


@pytest.mark.parametrize("extra", ["company_id", "password", "is_active"])
async def test_extra_fields_are_refused(client, db_session, as_admin, company_b, extra):
    """Team 02 · case 25."""
    value = {"company_id": str(company_b.id), "password": "Senha123!", "is_active": False}[extra]

    response = await create(client, as_admin, **{extra: value})

    assert response.status_code == 422
    assert await users_with_email(db_session) == 0


# --- logs and headers ------------------------------------------------------------------------


async def test_creation_logs_ids_only(client, as_admin, team_logs):
    """Team 02 · case 27."""

    response = await create(client, as_admin)

    password = response.json()["data"]["temporary_password"]
    assert "team_member_created" in team_logs.text
    for secret in (password, EMAIL, "Fernanda Santos", "11984529011"):
        assert secret not in team_logs.text


async def test_creation_responses_are_never_cached(client, as_admin, make_member, company_a):
    """Team 02 · case 28."""
    created = await create(client, as_admin)
    conflict = await create(client, as_admin)

    assert (created.status_code, conflict.status_code) == (201, 409)
    assert created.headers.get("cache-control") == "no-store"
    assert conflict.headers.get("cache-control") == "no-store"
