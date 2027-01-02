import asyncio
import logging
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from pwdlib import PasswordHash
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.database.session import get_db
from src.main import app
from src.modules.auth import public as auth
from src.modules.auth.database import repository
from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.tokens import (
    decode_access_token,
    generate_refresh_token,
    hash_refresh_token,
)

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/refresh"
LOGIN = "/api/v1/auth/login"
CHANGE_PASSWORD = "/api/v1/auth/change-password"
PASSWORD = "SenhaDeTeste123!"
ALLOWED_ORIGIN = "http://localhost:5173"


# --- helpers ---------------------------------------------------------------------


def new_account(email: str = "operador@ristoapp.com", role: str = "admin"):
    user = User(name="Carlos Almeida", email=email, password_hash="not-used-here")
    company = Company(trade_name="RistoApp Matriz")
    return user, company, role


async def persist_account(session, email: str = "operador@ristoapp.com", role: str = "admin"):
    user, company, role = new_account(email, role)
    session.add_all([user, company])
    await session.flush()
    member = CompanyMember(user_id=user.id, company_id=company.id, role=role)
    session.add(member)
    await session.flush()
    return user, company, member


async def issue_token(session, user, company, **overrides) -> str:
    """Store a refresh token and return its raw value (what the cookie carries)."""
    raw, token_hash = generate_refresh_token()
    values = {
        "user_id": user.id,
        "company_id": company.id,
        "token_hash": token_hash,
        "expires_at": datetime.now(UTC) + timedelta(days=7),
    }
    session.add(RefreshToken(**{**values, **overrides}))
    await session.flush()
    return raw


async def token_by_raw(session, raw: str) -> RefreshToken | None:
    token = await session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    if token is not None:
        await session.refresh(token)
    return token


async def tokens_of(session, user) -> list[RefreshToken]:
    tokens = list(await session.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id)))
    for token in tokens:
        await session.refresh(token)
    return tokens


async def refresh(client, raw: str | None = None, headers: dict | None = None):
    # The cookie is always sent explicitly, never from the client jar
    client.cookies.clear()
    request_headers = dict(headers or {})
    if raw is not None:
        request_headers["Cookie"] = f"refresh_token={raw}"
    return await client.post(URL, headers=request_headers)


def cookie_attributes(response) -> dict[str, str]:
    parts = [p.strip() for p in response.headers["set-cookie"].split(";")[1:]]
    return {p.split("=", 1)[0].lower(): (p.split("=", 1)[1] if "=" in p else "") for p in parts}


def assert_cookie_cleared(response) -> None:
    assert response.headers["set-cookie"].startswith("refresh_token=")
    assert cookie_attributes(response)["max-age"] == "0"


def error_code(response) -> str:
    return response.json()["error"]["code"]


@pytest.fixture
async def account(db_session):
    return await persist_account(db_session)


@pytest.fixture(scope="module")
def password_hash() -> str:
    return PasswordHash.recommended().hash(PASSWORD)


@pytest.fixture
async def login_account(db_session, password_hash):
    """An account that can sign in through the real endpoint."""
    user, company, member = await persist_account(db_session, role="cook")
    user.password_hash = password_hash
    await db_session.flush()
    return user, company, member


async def log_in(client, user) -> str:
    """A device signs in; returns the value of its refresh cookie."""
    client.cookies.clear()
    response = await client.post(LOGIN, json={"email": user.email, "password": PASSWORD})
    assert response.status_code == 200
    return response.cookies["refresh_token"]


async def past_the_grace_period(session, user) -> None:
    """Time passes: whatever is revoked by now was revoked long before the reuse tolerance."""
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_not(None))
        .values(revoked_at=datetime.now(UTC) - timedelta(minutes=5))
    )


async def assert_only_the_old_device_is_signed_out(client, logs, old_device: str, new_device: str) -> None:
    alarms = logged(logs, "refresh_token_reuse_detected")

    response = await refresh(client, old_device)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert (await refresh(client, new_device)).status_code == 200
    assert logged(logs, "refresh_token_reuse_detected") == alarms


def logged(logs, message: str) -> int:
    return [r.getMessage() for r in logs.records].count(message)


# --- rotation ----------------------------------------------------------------------


async def test_refresh_rotates_the_token(client, db_session, account):
    """Spec 06 · cases 01, 02."""
    user, company, _ = account
    old_raw = await issue_token(db_session, user, company)

    response = await refresh(client, old_raw)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["user"]["id"] == str(user.id)
    assert data["company"] == {
        "id": str(company.id), "trade_name": "RistoApp Matriz", "role": "admin", "is_owner": False
    }
    new_raw = response.cookies["refresh_token"]
    assert new_raw != old_raw
    assert (await token_by_raw(db_session, old_raw)).revoked_at is not None
    new_token = await token_by_raw(db_session, new_raw)
    assert new_token.revoked_at is None
    assert new_token.company_id == company.id


@pytest.mark.parametrize("persistent", [True, False])
async def test_new_token_inherits_persistence(client, db_session, account, persistent):
    """Spec 06 · cases 03, 04."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company, is_persistent=persistent)

    response = await refresh(client, raw)

    new_token = await token_by_raw(db_session, response.cookies["refresh_token"])
    assert new_token.is_persistent is persistent
    assert ("max-age" in cookie_attributes(response)) is persistent


async def test_refresh_tells_the_owner_apart_from_another_admin(client, db_session, account):
    """Auth 22 · case 12: read from the membership on every rotation."""
    owner, company, member = account
    member.is_owner = True
    other = User(name="Outro Admin", email="outro.admin@ristoapp.com", password_hash="not-used-here")
    db_session.add(other)
    await db_session.flush()
    db_session.add(CompanyMember(user_id=other.id, company_id=company.id, role="admin"))
    owner_raw = await issue_token(db_session, owner, company)
    other_raw = await issue_token(db_session, other, company)

    owner_data = (await refresh(client, owner_raw)).json()["data"]
    other_data = (await refresh(client, other_raw)).json()["data"]

    assert owner_data["company"]["is_owner"] is True
    assert other_data["company"]["is_owner"] is False


async def test_refresh_uses_the_current_role(client, db_session, account):
    """Spec 06 · case 05."""
    user, company, member = account
    raw = await issue_token(db_session, user, company)
    member.role = "cook"
    await db_session.flush()

    data = (await refresh(client, raw)).json()["data"]

    assert data["company"]["role"] == "cook"
    assert decode_access_token(data["access_token"]).role == "cook"


async def test_sequential_refreshes_use_the_cookie_of_the_previous_one(client, db_session, account):
    """Spec 06 · case 17."""
    user, company, _ = account
    raw_a = await issue_token(db_session, user, company)

    response_b = await refresh(client, raw_a)
    response_c = await refresh(client, response_b.cookies["refresh_token"])

    assert (response_b.status_code, response_c.status_code) == (200, 200)
    active = [t for t in await tokens_of(db_session, user) if t.revoked_at is None]
    assert [t.token_hash for t in active] == [hash_refresh_token(response_c.cookies["refresh_token"])]


# --- invalid sessions -------------------------------------------------------------------


async def test_refresh_without_cookie_is_invalid(client):
    """Spec 06 · case 06."""
    response = await refresh(client)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)


async def test_refresh_with_unknown_token_is_invalid(client, account):
    """Spec 06 · case 07."""
    response = await refresh(client, "random-value-that-was-never-issued")

    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)


async def test_refresh_with_expired_token_is_invalid(client, db_session, account):
    """Spec 06 · case 08."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company, expires_at=datetime.now(UTC) - timedelta(minutes=1))

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)


@pytest.mark.parametrize(
    "target",
    [
        pytest.param("user", id="case-13-user-disabled"),
        pytest.param("member", id="case-14-membership-disabled"),
        pytest.param("company", id="case-15-company-disabled"),
    ],
)
async def test_refresh_deletes_token_when_session_context_is_disabled(
    client, db_session, account, target
):
    """Spec 06 · cases 13, 14, 15; Auth 24 · case 05."""
    user, company, member = account
    raw = await issue_token(db_session, user, company)
    {"user": user, "member": member, "company": company}[target].is_active = False
    await db_session.flush()

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert await token_by_raw(db_session, raw) is None


# --- tabs and reuse ------------------------------------------------------------------------


async def test_recently_rotated_token_is_a_race_not_a_theft(client, db_session, account):
    """Spec 06 · case 09."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - timedelta(seconds=5))
    other_device = await issue_token(db_session, user, company)

    response = await refresh(client, raw)

    assert response.status_code == 409
    assert error_code(response) == "REFRESH_RACE"
    assert "set-cookie" not in response.headers
    assert (await token_by_raw(db_session, other_device)).revoked_at is None


@pytest.fixture
def auth_logs(caplog):
    # The auth loggers do not propagate to the root handler used by caplog
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        auth_logger.removeHandler(caplog.handler)


async def test_reused_token_ends_every_session_of_the_user(
    client, db_session, account, auth_logs
):
    """Spec 06 · cases 10, 11, 12; Auth 24 · case 03."""
    user, company, _ = account
    stolen = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - timedelta(minutes=5))
    other_device = await issue_token(db_session, user, company)
    other_user, other_company, _ = await persist_account(db_session, email="outro@ristoapp.com")
    unrelated = await issue_token(db_session, other_user, other_company)

    response = await refresh(client, stolen)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert await tokens_of(db_session, user) == []
    assert await token_by_raw(db_session, other_device) is None
    assert (await token_by_raw(db_session, unrelated)).revoked_at is None

    [record] = [r for r in auth_logs.records if r.getMessage() == "refresh_token_reuse_detected"]
    assert record.levelno == logging.WARNING
    assert record.user_id == str(user.id)
    logged = " ".join(str(value) for value in vars(record).values())
    assert stolen not in logged
    assert hash_refresh_token(stolen) not in logged


@pytest.mark.parametrize("revoked_ago", [timedelta(seconds=5), timedelta(minutes=5)], ids=["in-grace", "after-grace"])
async def test_token_revoked_because_the_access_ended_is_not_a_race_nor_a_theft(
    client, db_session, account, auth_logs, revoked_ago
):
    """Spec 06 revision 4 (Team 03): a token already revoked when the access ends is not an alarm."""
    user, company, member = account
    raw = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - revoked_ago)
    member.is_active = False
    await db_session.flush()

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert "refresh_token_reuse_detected" not in [r.getMessage() for r in auth_logs.records]


def wait_for_new_password(user: User) -> None:
    """What POST /team/members/{id}/temporary-password does besides deleting the tokens."""
    now = datetime.now(UTC)
    user.must_change_password = True
    user.temporary_password_issued_at = now
    user.temporary_password_expires_at = now + timedelta(days=7)


@pytest.mark.parametrize("revoked_ago", [timedelta(seconds=5), timedelta(minutes=5)], ids=["in-grace", "after-grace"])
async def test_token_revoked_before_a_new_temporary_password_is_not_a_race_nor_a_theft(
    client, db_session, account, auth_logs, revoked_ago
):
    """Spec 06 revision 5 (Team 05 E2E): the sessions of who must pick a new password just end."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - revoked_ago)
    wait_for_new_password(user)
    await db_session.flush()

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert "refresh_token_reuse_detected" not in [r.getMessage() for r in auth_logs.records]


async def test_valid_token_of_who_must_pick_a_new_password_does_not_rotate(client, db_session, account):
    """Spec 06 revision 5: no session lives while a temporary password is pending."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company)
    wait_for_new_password(user)
    await db_session.flush()

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert await token_by_raw(db_session, raw) is None


async def test_replaying_an_old_token_after_rotations_ends_the_chain(client, db_session, account):
    """Spec 06 · case 18."""
    user, company, _ = account
    raw_a = await issue_token(db_session, user, company)
    raw_b = (await refresh(client, raw_a)).cookies["refresh_token"]
    raw_c = (await refresh(client, raw_b)).cookies["refresh_token"]
    token_a = await token_by_raw(db_session, raw_a)
    token_a.revoked_at = datetime.now(UTC) - timedelta(minutes=1)
    await db_session.flush()

    response = await refresh(client, raw_a)

    assert response.status_code == 401
    assert await token_by_raw(db_session, raw_b) is None
    assert await token_by_raw(db_session, raw_c) is None


# --- an old device never takes the new session down (Auth 24 §3.1) --------------------------------


@pytest.mark.parametrize("ending", ["deactivation", "revoke_member_sessions"])
async def test_old_device_of_ended_sessions_does_not_end_the_new_one(
    client, db_session, login_account, auth_logs, ending
):
    """Auth 24 · case 01."""
    user, company, member = login_account
    old_device = await log_in(client, user)
    if ending == "deactivation":
        for is_active in (False, True):
            await auth.set_member_active(
                db_session, company_id=company.id, member_id=member.id, is_active=is_active
            )
    else:
        await auth.revoke_member_sessions(db_session, user_id=user.id, company_id=company.id)
    new_device = await log_in(client, user)
    await past_the_grace_period(db_session, user)

    await assert_only_the_old_device_is_signed_out(client, auth_logs, old_device, new_device)


async def test_old_device_after_a_new_temporary_password_does_not_end_the_new_session(
    client, db_session, login_account, auth_logs
):
    """Auth 24 · case 02: new temporary password, then the first access again."""
    user, company, member = login_account
    old_device = await log_in(client, user)
    issued = await auth.reset_temporary_password(
        db_session, company_id=company.id, member_id=member.id, issued_by=user.id
    )
    client.cookies.clear()
    step = await client.post(LOGIN, json={"email": user.email, "password": issued.temporary_password})
    done = await client.post(
        CHANGE_PASSWORD,
        json={
            "challenge_token": step.json()["data"]["challenge_token"],
            "new_password": "OutraSenhaNova123!",
            "accept_terms": True,
        },
    )
    assert done.status_code == 200
    await past_the_grace_period(db_session, user)

    await assert_only_the_old_device_is_signed_out(
        client, auth_logs, old_device, done.cookies["refresh_token"]
    )


async def test_old_device_after_a_detected_reuse_does_not_end_the_next_login(
    client, db_session, login_account, auth_logs
):
    """Auth 24 · case 04."""
    user, _, _ = login_account
    rotated = await log_in(client, user)
    other_old_device = await log_in(client, user)
    assert (await refresh(client, rotated)).status_code == 200
    await past_the_grace_period(db_session, user)
    assert (await refresh(client, rotated)).status_code == 401  # the theft alarm
    new_device = await log_in(client, user)
    await past_the_grace_period(db_session, user)

    await assert_only_the_old_device_is_signed_out(client, auth_logs, other_old_device, new_device)
    assert logged(auth_logs, "refresh_token_reuse_detected") == 1


async def test_old_device_after_the_access_came_back_does_not_end_the_new_session(
    client, db_session, login_account, auth_logs
):
    """Auth 24 · case 05: it renewed while the access was ended, and renews again later."""
    user, company, _ = login_account
    old_device = await log_in(client, user)
    company.is_active = False
    await db_session.flush()
    assert (await refresh(client, old_device)).status_code == 401
    company.is_active = True
    await db_session.flush()
    new_device = await log_in(client, user)
    await past_the_grace_period(db_session, user)

    await assert_only_the_old_device_is_signed_out(client, auth_logs, old_device, new_device)


# --- absolute cap of a session (Auth 24 §3.2) -------------------------------------------------------


def days(value: float) -> timedelta:
    return timedelta(days=value)


def assert_close(actual: datetime, expected: datetime) -> None:
    assert abs(actual - expected) < timedelta(minutes=1)


async def test_rotation_inherits_the_start_of_the_session(client, db_session, account):
    """Auth 24 · case 06."""
    user, company, _ = account
    started_at = datetime.now(UTC) - days(10)
    raw = await issue_token(db_session, user, company, session_started_at=started_at)

    first = (await refresh(client, raw)).cookies["refresh_token"]
    second = (await refresh(client, first)).cookies["refresh_token"]

    assert (await token_by_raw(db_session, second)).session_started_at == started_at


async def test_validity_never_goes_past_the_cap(client, db_session, account):
    """Auth 24 · case 07: on the 89th day there is one day left, not another 30."""
    user, company, _ = account
    raw = await issue_token(
        db_session, user, company, is_persistent=True, session_started_at=datetime.now(UTC) - days(89)
    )

    response = await refresh(client, raw)

    new_token = await token_by_raw(db_session, response.cookies["refresh_token"])
    assert_close(new_token.expires_at, datetime.now(UTC) + days(1))
    assert abs(int(cookie_attributes(response)["max-age"]) - days(1).total_seconds()) < 60


@pytest.mark.parametrize(
    "expires_in",
    [
        pytest.param(days(5), id="issued-before-the-cap"),
        pytest.param(-days(1), id="capped-expiry"),
    ],
)
async def test_session_past_the_cap_is_invalid_and_deleted(client, db_session, account, expires_in):
    """Auth 24 · case 08."""
    user, company, _ = account
    raw = await issue_token(
        db_session,
        user,
        company,
        session_started_at=datetime.now(UTC) - days(91),
        expires_at=datetime.now(UTC) + expires_in,
    )

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert await token_by_raw(db_session, raw) is None


async def test_login_starts_a_new_cap(client, db_session, login_account):
    """Auth 24 · case 09: the password was asked again, even over the cookie of an old session."""
    user, company, _ = login_account
    old_raw = await issue_token(db_session, user, company, session_started_at=datetime.now(UTC) - days(89))
    client.cookies.clear()

    response = await client.post(
        LOGIN,
        json={"email": user.email, "password": PASSWORD, "remember_me": True},
        headers={"Cookie": f"refresh_token={old_raw}"},
    )

    new_token = await token_by_raw(db_session, response.cookies["refresh_token"])
    assert_close(new_token.session_started_at, datetime.now(UTC))
    assert_close(new_token.expires_at, datetime.now(UTC) + days(30))


async def test_remembered_session_renewed_every_day_ends_on_the_90th_day(client, db_session, login_account):
    """Auth 24 §5: each turn of the loop is one day later, seen as every timestamp one day older."""
    user, _, _ = login_account
    client.cookies.clear()
    login = await client.post(LOGIN, json={"email": user.email, "password": PASSWORD, "remember_me": True})
    raw = login.cookies["refresh_token"]

    for day in range(1, 91):
        await db_session.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == hash_refresh_token(raw))
            .values(
                session_started_at=RefreshToken.session_started_at - days(1),
                expires_at=RefreshToken.expires_at - days(1),
            )
            .execution_options(synchronize_session=False)
        )
        db_session.expire_all()
        response = await refresh(client, raw)
        if response.status_code != 200:
            break
        raw = response.cookies["refresh_token"]

    assert (day, response.status_code) == (90, 401)


# --- concurrency ------------------------------------------------------------------------


@pytest.fixture
async def committed_session(db_engine):
    """Independent sessions with real commits on the test database.

    The shared rolled-back test connection cannot show SELECT ... FOR UPDATE
    between two concurrent requests, so this fixture binds get_db to a real
    session factory and removes the rows it created at the end.
    """
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    created: list[tuple[User, Company]] = []
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield factory, created
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            for user, company in created:
                # Cascades remove memberships and refresh tokens
                await session.execute(delete(User).where(User.id == user.id))
                await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


async def test_concurrent_refreshes_with_the_same_cookie_rotate_once(
    committed_session, monkeypatch
):
    """Spec 06 · case 16."""
    factory, created = committed_session
    read_token = repository.get_refresh_token_for_update

    async def slow_read(*args):
        # Hold the transaction open after reading the token, so the second
        # request always arrives before the first one commits
        token = await read_token(*args)
        await asyncio.sleep(0.3)
        return token

    monkeypatch.setattr(repository, "get_refresh_token_for_update", slow_read)
    async with factory() as session:
        user, company, _ = await persist_account(session, email="concorrencia@ristoapp.com")
        created.append((user, company))
        raw = await issue_token(session, user, company)
        await session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        headers = {"Cookie": f"refresh_token={raw}"}
        responses = await asyncio.gather(ac.post(URL, headers=headers), ac.post(URL, headers=headers))

    assert sorted(r.status_code for r in responses) == [200, 409]
    async with factory() as session:
        active = list(
            await session.scalars(
                select(RefreshToken).where(
                    RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)
                )
            )
        )
    assert len(active) == 1


# --- origin and headers ----------------------------------------------------------------------


async def test_foreign_origin_is_rejected_without_rotating(client, db_session, account):
    """Spec 06 · case 19."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company)

    response = await refresh(client, raw, headers={"Origin": "https://site-malicioso.com"})

    assert response.status_code == 403
    assert error_code(response) == "ORIGIN_NOT_ALLOWED"
    assert "set-cookie" not in response.headers
    assert [t.revoked_at for t in await tokens_of(db_session, user)] == [None]


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({"Origin": ALLOWED_ORIGIN}, id="case-20-allowed-origin"),
        pytest.param({}, id="case-21-no-origin"),
    ],
)
async def test_allowed_or_missing_origin_is_accepted(client, db_session, account, headers):
    """Spec 06 · cases 20, 21."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company)

    response = await refresh(client, raw, headers=headers)

    assert response.status_code == 200


async def test_refresh_responses_are_never_cached(client, db_session, account):
    """Spec 06 · case 22."""
    user, company, _ = account
    raw = await issue_token(db_session, user, company)
    race = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - timedelta(seconds=5))

    responses = [
        await refresh(client, raw),
        await refresh(client),
        await refresh(client, race),
        await refresh(client, raw, headers={"Origin": "https://site-malicioso.com"}),
    ]

    assert [r.status_code for r in responses] == [200, 401, 409, 403]
    for response in responses:
        assert response.headers.get("cache-control") == "no-store"
