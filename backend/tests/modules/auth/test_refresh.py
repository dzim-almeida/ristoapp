import asyncio
import logging
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.database.session import get_db
from src.main import app
from src.modules.auth.database import repository
from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.tokens import (
    decode_access_token,
    generate_refresh_token,
    hash_refresh_token,
)

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/refresh"
ALLOWED_ORIGIN = "http://localhost:5173"


# --- helpers ---------------------------------------------------------------------


def new_account(email: str = "operador@ristoapp.com", role: str = "admin"):
    user = User(name="Carlos Almeida", email=email, password_hash="not-used-here")
    company = Company(corporate_name="RistoApp Matriz Ltda.", trade_name="RistoApp Matriz")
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


# --- rotation ----------------------------------------------------------------------


async def test_refresh_rotates_the_token(client, db_session, account):
    """Spec 06 · cases 01, 02."""
    user, company, _ = account
    old_raw = await issue_token(db_session, user, company)

    response = await refresh(client, old_raw)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["user"]["id"] == str(user.id)
    assert data["company"] == {"id": str(company.id), "trade_name": "RistoApp Matriz", "role": "admin"}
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
async def test_refresh_revokes_token_when_session_context_is_disabled(
    client, db_session, account, target
):
    """Spec 06 · cases 13, 14, 15."""
    user, company, member = account
    raw = await issue_token(db_session, user, company)
    {"user": user, "member": member, "company": company}[target].is_active = False
    await db_session.flush()

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert (await token_by_raw(db_session, raw)).revoked_at is not None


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


async def test_reused_token_revokes_every_session_of_the_user(
    client, db_session, account, auth_logs
):
    """Spec 06 · cases 10, 11, 12."""
    user, company, _ = account
    stolen = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - timedelta(minutes=5))
    other_device = await issue_token(db_session, user, company)
    other_user, other_company, _ = await persist_account(db_session, email="outro@ristoapp.com")
    unrelated = await issue_token(db_session, other_user, other_company)

    response = await refresh(client, stolen)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert (await token_by_raw(db_session, other_device)).revoked_at is not None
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
    """Spec 06 revision 4 (Team 03): a deactivated member's sessions just end."""
    user, company, member = account
    raw = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - revoked_ago)
    member.is_active = False  # what PATCH /team/members/{id}/status does with the revocation
    await db_session.flush()

    response = await refresh(client, raw)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert_cookie_cleared(response)
    assert "refresh_token_reuse_detected" not in [r.getMessage() for r in auth_logs.records]


def wait_for_new_password(user: User) -> None:
    """What POST /team/members/{id}/temporary-password does besides revoking the tokens."""
    now = datetime.now(UTC)
    user.must_change_password = True
    user.temporary_password_issued_at = now
    user.temporary_password_expires_at = now + timedelta(days=7)


@pytest.mark.parametrize("revoked_ago", [timedelta(seconds=5), timedelta(minutes=5)], ids=["in-grace", "after-grace"])
async def test_token_revoked_by_a_new_temporary_password_is_not_a_race_nor_a_theft(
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
    assert (await token_by_raw(db_session, raw)).revoked_at is not None


async def test_replaying_an_old_token_after_rotations_revokes_the_chain(client, db_session, account):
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
    assert (await token_by_raw(db_session, raw_b)).revoked_at is not None
    assert (await token_by_raw(db_session, raw_c)).revoked_at is not None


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


# --- revoke reason (Auth 21 D1) ------------------------------------------------------------


async def test_rotated_token_coming_back_still_means_reuse(client, db_session, account, auth_logs):
    """Auth 21 · case 21."""
    user, company, _ = account
    stolen = await issue_token(
        db_session, user, company,
        revoked_at=datetime.now(UTC) - timedelta(minutes=5), revoke_reason="rotated",
    )
    other_device = await issue_token(db_session, user, company)

    response = await refresh(client, stolen)

    assert error_code(response) == "SESSION_INVALID"
    assert (await token_by_raw(db_session, other_device)).revoked_at is not None
    assert "refresh_token_reuse_detected" in [r.getMessage() for r in auth_logs.records]


@pytest.mark.parametrize("reason", ["ended_by_user", "password_changed", "logout"])
async def test_session_ended_on_purpose_does_not_end_the_others(
    client, db_session, account, auth_logs, reason
):
    """Auth 21 · case 22."""
    user, company, _ = account
    ended = await issue_token(
        db_session, user, company,
        revoked_at=datetime.now(UTC) - timedelta(minutes=5), revoke_reason=reason,
    )
    current = await issue_token(db_session, user, company)

    response = await refresh(client, ended)

    assert response.status_code == 401
    assert error_code(response) == "SESSION_INVALID"
    assert (await token_by_raw(db_session, current)).revoked_at is None
    assert "refresh_token_reuse_detected" not in [r.getMessage() for r in auth_logs.records]


async def test_token_revoked_before_the_reason_existed_keeps_the_old_rule(
    client, db_session, account, auth_logs
):
    """Auth 21 · case 23."""
    user, company, _ = account
    old = await issue_token(db_session, user, company, revoked_at=datetime.now(UTC) - timedelta(minutes=5))
    other_device = await issue_token(db_session, user, company)

    await refresh(client, old)

    assert (await token_by_raw(db_session, other_device)).revoked_at is not None
    assert "refresh_token_reuse_detected" in [r.getMessage() for r in auth_logs.records]


async def test_rotation_and_logout_record_their_reasons(client, db_session, account):
    """Auth 21 · case 24."""
    user, company, _ = account
    old = await issue_token(db_session, user, company)

    response = await refresh(client, old)
    new = response.cookies["refresh_token"]
    client.cookies.clear()
    await client.post("/api/v1/auth/logout", headers={"Cookie": f"refresh_token={new}"})

    assert (await token_by_raw(db_session, old)).revoke_reason == "rotated"
    assert (await token_by_raw(db_session, new)).revoke_reason == "logout"
