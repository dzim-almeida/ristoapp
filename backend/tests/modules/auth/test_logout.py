from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.tokens import generate_refresh_token, hash_refresh_token

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/logout"
REFRESH_URL = "/api/v1/auth/refresh"


@pytest.fixture
async def account(db_session) -> tuple[User, Company]:
    user = User(name="Carlos Almeida", email="operador@ristoapp.com", password_hash="not-used-here")
    company = Company(corporate_name="RistoApp Matriz Ltda.", trade_name="RistoApp Matriz")
    db_session.add_all([user, company])
    await db_session.flush()
    db_session.add(CompanyMember(user_id=user.id, company_id=company.id, role="admin"))
    await db_session.flush()
    return user, company


async def issue_token(session, user, company, **overrides) -> str:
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


async def token_by_raw(session, raw: str) -> RefreshToken:
    token = await session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    await session.refresh(token)
    return token


async def post(client, url: str, raw: str | None = None, headers: dict | None = None):
    client.cookies.clear()  # the cookie is always sent explicitly
    request_headers = dict(headers or {})
    if raw is not None:
        request_headers["Cookie"] = f"refresh_token={raw}"
    return await client.post(url, headers=request_headers)


def cookie_attributes(response) -> dict[str, str]:
    parts = [p.strip() for p in response.headers["set-cookie"].split(";")[1:]]
    return {p.split("=", 1)[0].lower(): (p.split("=", 1)[1] if "=" in p else "") for p in parts}


def assert_logged_out(response) -> None:
    assert response.status_code == 204
    assert response.content == b""
    assert response.headers["set-cookie"].startswith("refresh_token=")
    attributes = cookie_attributes(response)
    assert attributes["max-age"] == "0"
    assert attributes["path"] == "/api/v1/auth"
    assert attributes["samesite"] == "lax"
    assert "httponly" in attributes


async def test_logout_revokes_the_cookie_token(client, db_session, account):
    """Spec 07 · cases 01, 10 (no Authorization header)."""
    raw = await issue_token(db_session, *account)

    response = await post(client, URL, raw)

    assert_logged_out(response)
    assert (await token_by_raw(db_session, raw)).revoked_at is not None


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(None, id="case-02-no-cookie"),
        pytest.param("random-value-that-was-never-issued", id="case-03-unknown-token"),
    ],
)
async def test_logout_without_a_known_token_still_succeeds(client, raw):
    """Spec 07 · cases 02, 03."""
    assert_logged_out(await post(client, URL, raw))


async def test_logout_keeps_the_original_revocation_time(client, db_session, account):
    """Spec 07 · case 04."""
    revoked_at = datetime.now(UTC) - timedelta(hours=1)
    raw = await issue_token(db_session, *account, revoked_at=revoked_at)
    other_session = await issue_token(db_session, *account)

    response = await post(client, URL, raw)

    assert_logged_out(response)
    assert (await token_by_raw(db_session, raw)).revoked_at == revoked_at
    assert (await token_by_raw(db_session, other_session)).revoked_at is None


async def test_logout_with_expired_token_succeeds(client, db_session, account):
    """Spec 07 · case 05."""
    raw = await issue_token(db_session, *account, expires_at=datetime.now(UTC) - timedelta(days=1))

    assert_logged_out(await post(client, URL, raw))


async def test_logout_ends_only_the_current_session(client, db_session, account):
    """Spec 07 · case 06."""
    current = await issue_token(db_session, *account)
    other_device = await issue_token(db_session, *account)

    await post(client, URL, current)

    assert (await token_by_raw(db_session, current)).revoked_at is not None
    assert (await token_by_raw(db_session, other_device)).revoked_at is None


async def test_refresh_with_the_logged_out_cookie_fails(client, db_session, account):
    """Spec 07 · case 07 (Auth 21 D1: a logged-out token is never a race between tabs)."""
    raw = await issue_token(db_session, *account)
    await post(client, URL, raw)

    right_after = await post(client, REFRESH_URL, raw)
    token = await token_by_raw(db_session, raw)
    token.revoked_at = datetime.now(UTC) - timedelta(minutes=1)
    await db_session.flush()
    later = await post(client, REFRESH_URL, raw)

    assert (right_after.status_code, right_after.json()["error"]["code"]) == (401, "SESSION_INVALID")
    assert (later.status_code, later.json()["error"]["code"]) == (401, "SESSION_INVALID")


async def test_logout_twice_succeeds_both_times(client, db_session, account):
    """Spec 07 · case 08."""
    raw = await issue_token(db_session, *account)

    first = await post(client, URL, raw)
    second = await post(client, URL, raw)

    assert_logged_out(first)
    assert_logged_out(second)


async def test_logout_from_foreign_origin_is_rejected(client, db_session, account):
    """Spec 07 · case 09."""
    raw = await issue_token(db_session, *account)

    response = await post(client, URL, raw, headers={"Origin": "https://site-malicioso.com"})

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"
    assert (await token_by_raw(db_session, raw)).revoked_at is None


async def test_logout_response_is_never_cached(client):
    """Spec 07 · case 11."""
    response = await post(client, URL)

    assert response.headers.get("cache-control") == "no-store"
