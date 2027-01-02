"""Spec 14: POST /auth/change-password, the end of the temporary password step."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from pwdlib import PasswordHash
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core.config import get_settings
from src.core.database.session import get_db
from src.main import app
from src.modules.auth import public as auth
from src.modules.auth.constants import TERMS_VERSION
from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.password import verify_password
from src.modules.auth.security.tokens import generate_refresh_token, hash_refresh_token

pytestmark = pytest.mark.anyio

LOGIN = "/api/v1/auth/login"
URL = "/api/v1/auth/change-password"
REFRESH = "/api/v1/auth/refresh"
EMAIL = "funcionario@ristoapp.com.br"
NEW_PASSWORD = "MinhaSenhaNova123!"


@pytest.fixture(scope="module")
def admin_hash() -> str:
    return PasswordHash.recommended().hash("SenhaDoAdmin123!")


async def seed(session: AsyncSession, admin_hash: str) -> tuple[Company, User, auth.IssuedTemporaryPassword]:
    """Company, its admin and a pending employee created through the Spec 13 contract."""
    company = Company(trade_name="Trattoria")
    admin = User(name="Admin", email=f"admin-{uuid.uuid4().hex[:6]}@ristoapp.com.br", password_hash=admin_hash)
    session.add_all([company, admin])
    await session.flush()
    session.add(CompanyMember(user_id=admin.id, company_id=company.id, role="admin"))
    await session.flush()
    issued = await auth.create_member_user(
        session,
        company_id=company.id,
        name="Funcionario Novo",
        email=EMAIL,
        phone=None,
        role=auth.CompanyRole.COOK,
        issued_by=admin.id,
    )
    return company, admin, issued


@pytest.fixture
async def pending(db_session, admin_hash):
    return await seed(db_session, admin_hash)


async def start_step(client: AsyncClient, password: str, remember_me: bool = False) -> str:
    response = await client.post(
        LOGIN, json={"email": EMAIL, "password": password, "remember_me": remember_me}
    )
    assert response.json()["data"]["next_step"] == "change_password"
    return response.json()["data"]["challenge_token"]


async def change(client: AsyncClient, token: str, **overrides):
    body = {"challenge_token": token, "new_password": NEW_PASSWORD, "accept_terms": True, **overrides}
    body = {k: v for k, v in body.items() if v is not ...}
    return await client.post(URL, json=body)


async def employee(session: AsyncSession) -> User | None:
    session.expunge_all()
    return await session.scalar(select(User).where(User.email == EMAIL))


async def tokens_of(session: AsyncSession, user_id: uuid.UUID) -> list[RefreshToken]:
    session.expunge_all()
    return list(await session.scalars(select(RefreshToken).where(RefreshToken.user_id == user_id)))


def error(response) -> dict:
    return response.json()["error"]


def cookie_attributes(response) -> dict[str, str]:
    parts = [p.strip() for p in response.headers["set-cookie"].split(";")[1:]]
    return {p.split("=", 1)[0].lower(): (p.split("=", 1)[1] if "=" in p else "") for p in parts}


async def snapshot(session: AsyncSession) -> tuple:
    user = await employee(session)
    return (user.password_hash, user.must_change_password, user.temporary_password_expires_at, user.terms_accepted_at)


# --- success ---------------------------------------------------------------------------------


async def test_change_password_opens_the_session(client, pending):
    """Spec 14 · case 20."""
    company, _, issued = pending
    token = await start_step(client, issued.temporary_password)

    response = await change(client, token)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["next_step"] == "session"
    assert data["user"]["email"] == EMAIL
    assert data["company"] == {"id": str(company.id), "trade_name": "Trattoria", "role": "cook", "is_owner": False}
    assert response.headers["set-cookie"].startswith("refresh_token=")


@pytest.mark.parametrize("is_owner", [False, True])
async def test_change_password_returns_the_owner_marker_of_the_membership(
    client, db_session, pending, is_owner
):
    """Auth 22 · case 13: an employee is never the owner; the owner with a temporary password still is."""
    company, admin, issued = pending
    if is_owner:
        member = await db_session.scalar(
            select(CompanyMember).where(CompanyMember.id == issued.member.member_id)
        )
        member.role = "admin"
        member.is_owner = True
        await db_session.flush()
    token = await start_step(client, issued.temporary_password)

    response = await change(client, token)

    assert response.json()["data"]["company"]["is_owner"] is is_owner


async def test_change_password_stores_password_and_terms(client, db_session, pending):
    """Spec 14 · case 21."""
    _, admin, issued = pending
    token = await start_step(client, issued.temporary_password)
    before = await employee(db_session)
    issued_at = before.temporary_password_issued_at

    await change(client, token)

    user = await employee(db_session)
    assert (await verify_password(NEW_PASSWORD, user.password_hash))[0] is True
    assert user.must_change_password is False
    assert user.temporary_password_expires_at is None
    assert user.temporary_password_issued_at == issued_at
    assert user.temporary_password_issued_by == admin.id
    assert user.terms_accepted_at is not None
    assert user.terms_version == TERMS_VERSION


async def test_new_password_logs_in_and_temporary_does_not(client, pending):
    """Spec 14 · cases 22 and 23."""
    _, _, issued = pending
    await change(client, await start_step(client, issued.temporary_password))

    with_new = await client.post(LOGIN, json={"email": EMAIL, "password": NEW_PASSWORD})
    with_temporary = await client.post(LOGIN, json={"email": EMAIL, "password": issued.temporary_password})

    assert with_new.status_code == 200
    assert with_new.json()["data"]["next_step"] == "session"
    assert with_temporary.status_code == 401
    assert error(with_temporary)["code"] == "INVALID_CREDENTIALS"


async def test_remember_me_of_the_login_makes_a_persistent_session(client, db_session, pending):
    """Spec 14 · case 24."""
    _, _, issued = pending

    response = await change(client, await start_step(client, issued.temporary_password, remember_me=True))

    assert abs(int(cookie_attributes(response)["max-age"]) - 30 * 24 * 3600) <= 5
    [token] = await tokens_of(db_session, issued.member.user_id)
    assert token.is_persistent is True


async def test_without_remember_me_the_cookie_is_session_only(client, db_session, pending):
    """Spec 14 · case 25."""
    _, _, issued = pending

    response = await change(client, await start_step(client, issued.temporary_password))

    assert "max-age" not in cookie_attributes(response)
    [token] = await tokens_of(db_session, issued.member.user_id)
    assert token.is_persistent is False


# --- step token no longer valid --------------------------------------------------------------


async def test_step_token_works_only_once(client, pending):
    """Spec 14 · case 26."""
    _, _, issued = pending
    token = await start_step(client, issued.temporary_password)
    await change(client, token)

    response = await change(client, token, new_password="OutraSenhaNova456!")

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"


async def test_step_token_dies_when_the_admin_issues_another_password(client, db_session, pending):
    """Spec 14 · case 27."""
    company, admin, issued = pending
    # The first issue happened a minute ago: the new one gets another second (tpi has 1 s resolution)
    user = await employee(db_session)
    user.temporary_password_issued_at -= timedelta(minutes=1)
    await db_session.flush()
    token = await start_step(client, issued.temporary_password)
    await auth.reset_temporary_password(
        db_session, company_id=company.id, member_id=issued.member.member_id, issued_by=admin.id
    )

    response = await change(client, token)

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"


async def test_step_token_of_a_deleted_user_is_invalid(client, db_session, pending):
    """Spec 14 · case 28."""
    company, _, issued = pending
    token = await start_step(client, issued.temporary_password)
    await auth.delete_pending_member(db_session, company_id=company.id, member_id=issued.member.member_id)

    response = await change(client, token)

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"


async def test_expired_step_token_is_invalid(client, pending):
    """Spec 14 · case 29."""
    _, _, issued = pending
    settings = get_settings()
    past = datetime.now(UTC) - timedelta(minutes=30)
    token = jwt.encode(
        {
            "sub": str(issued.member.user_id),
            "type": "challenge",
            "purpose": "change_password",
            "rm": False,
            "tpi": 0,
            "iat": past,
            "exp": past + timedelta(minutes=10),
        },
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    response = await change(client, token)

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"


async def test_access_token_is_not_accepted_as_step_token(client, pending, db_session, admin_hash):
    """Spec 14 · case 30."""
    _, admin, _ = pending
    session_login = await client.post(LOGIN, json={"email": admin.email, "password": "SenhaDoAdmin123!"})

    response = await change(client, session_login.json()["data"]["access_token"])

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"


# --- account state changed during the step ---------------------------------------------------


async def test_temporary_password_expiring_during_the_step(client, db_session, pending):
    """Spec 14 · case 31."""
    _, _, issued = pending
    token = await start_step(client, issued.temporary_password)
    user = await employee(db_session)
    user.temporary_password_expires_at = datetime.now(UTC) - timedelta(seconds=1)
    await db_session.flush()
    before = await snapshot(db_session)

    response = await change(client, token)

    assert response.status_code == 403
    assert error(response)["code"] == "TEMPORARY_PASSWORD_EXPIRED"
    assert await snapshot(db_session) == before


async def test_membership_deactivated_during_the_step(client, db_session, pending):
    """Spec 14 · case 32."""
    company, _, issued = pending
    token = await start_step(client, issued.temporary_password)
    await auth.set_member_active(
        db_session, company_id=company.id, member_id=issued.member.member_id, is_active=False
    )
    before = await snapshot(db_session)

    response = await change(client, token)

    assert response.status_code == 403
    assert error(response)["code"] == "NO_ACTIVE_COMPANY"
    assert await snapshot(db_session) == before


async def test_account_disabled_during_the_step(client, db_session, pending):
    """Spec 14 · case 33."""
    _, _, issued = pending
    token = await start_step(client, issued.temporary_password)
    user = await employee(db_session)
    user.is_active = False
    await db_session.flush()
    before = await snapshot(db_session)

    response = await change(client, token)

    assert response.status_code == 403
    assert error(response)["code"] == "ACCOUNT_DISABLED"
    assert await snapshot(db_session) == before


# --- validation ------------------------------------------------------------------------------


async def test_new_password_equal_to_the_temporary_one_is_refused(client, db_session, pending):
    """Spec 14 · case 34."""
    _, _, issued = pending
    token = await start_step(client, issued.temporary_password)
    before = await snapshot(db_session)

    response = await change(client, token, new_password=issued.temporary_password)

    assert response.status_code == 422
    assert error(response)["code"] == "PASSWORD_REUSED"
    assert error(response)["field"] == "new_password"
    assert await snapshot(db_session) == before


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"new_password": "1234567"}, id="case-35-short-password"),
        pytest.param({"accept_terms": False}, id="case-36-terms-refused"),
        pytest.param({"accept_terms": ...}, id="case-36-terms-missing"),
        pytest.param({"company_id": str(uuid.uuid4())}, id="case-37-extra-field"),
    ],
)
async def test_invalid_body_is_a_validation_error(client, pending, overrides):
    """Spec 14 · cases 35, 36 and 37."""
    _, _, issued = pending
    token = await start_step(client, issued.temporary_password)

    response = await change(client, token, **overrides)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


# --- sessions, concurrency, headers and logs -------------------------------------------------


async def test_old_sessions_are_deleted_and_never_end_the_new_one(client, db_session, pending):
    """Spec 14 · case 38; Auth 24 · case 10: deleted, so an old device renewing later is not a theft."""
    company, _, issued = pending
    old_raw, old_hash = generate_refresh_token()
    old = RefreshToken(
        user_id=issued.member.user_id,
        company_id=company.id,
        token_hash=old_hash,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    db_session.add(old)
    await db_session.flush()
    old_id = old.id

    done = await change(client, await start_step(client, issued.temporary_password))

    new_raw = done.cookies["refresh_token"]
    tokens = await tokens_of(db_session, issued.member.user_id)
    assert old_id not in [t.id for t in tokens]
    assert [t.token_hash for t in tokens] == [hash_refresh_token(new_raw)]

    # Long after the reuse tolerance, had the old one been revoked instead of deleted
    await db_session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == issued.member.user_id, RefreshToken.revoked_at.is_not(None))
        .values(revoked_at=datetime.now(UTC) - timedelta(minutes=5))
    )
    for raw, status in ((old_raw, 401), (new_raw, 200)):
        client.cookies.clear()
        response = await client.post(REFRESH, headers={"Cookie": f"refresh_token={raw}"})
        assert response.status_code == status


@pytest.fixture
async def committed(db_engine, admin_hash):
    """Real sessions and commits, for the lock between the change and the deletion."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        company, admin, issued = await seed(session, admin_hash)
        await session.commit()
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield factory, company, issued
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await session.execute(delete(User).where(User.id.in_([admin.id, issued.member.user_id])))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


async def test_change_and_deletion_at_the_same_time_never_leave_a_session(committed):
    """Spec 14 · case 39."""
    factory, company, issued = committed
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        token = await start_step(client, issued.temporary_password)
        async with factory() as removal:
            # The deletion holds the user row; the change waits for it
            await auth.delete_pending_member(
                removal, company_id=company.id, member_id=issued.member.member_id
            )
            changing = asyncio.create_task(change(client, token))
            await asyncio.sleep(0.3)
            assert not changing.done()
            await removal.commit()
            response = await changing

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"
    async with factory() as session:
        users = await session.scalar(select(func.count()).select_from(User).where(User.email == EMAIL))
        tokens = await session.scalar(
            select(func.count()).select_from(RefreshToken).where(RefreshToken.user_id == issued.member.user_id)
        )
    assert (users, tokens) == (0, 0)


async def test_step_responses_are_never_cached(client, pending):
    """Spec 14 · case 40."""
    _, _, issued = pending
    step = await client.post(LOGIN, json={"email": EMAIL, "password": issued.temporary_password})

    done = await change(client, step.json()["data"]["challenge_token"])

    assert step.headers.get("cache-control") == "no-store"
    assert done.headers.get("cache-control") == "no-store"


async def test_step_never_logs_passwords_nor_tokens(client, pending, caplog):
    """Spec 14 · case 41."""
    _, _, issued = pending
    caplog.set_level(logging.DEBUG)
    # The auth loggers do not propagate to the root handler used by caplog
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        token = await start_step(client, issued.temporary_password)
        response = await change(client, token)
    finally:
        auth_logger.removeHandler(caplog.handler)

    assert "password_changed_first_access" in caplog.text
    secrets = [issued.temporary_password, NEW_PASSWORD, token, response.json()["data"]["access_token"]]
    assert all(secret not in caplog.text for secret in secrets)
