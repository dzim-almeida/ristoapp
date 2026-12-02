"""Auth 21: active sessions of the logged user (list, end one, end the others)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from src.modules.auth.database.model import RefreshToken
from src.modules.auth.security.tokens import generate_refresh_token, hash_refresh_token
from src.modules.auth.sessions import describe_device
from tests.modules.team.conftest import bearer, create_company, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/sessions"
CHROME_WINDOWS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
SAFARI_IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
)
EDGE_WINDOWS = CHROME_WINDOWS + " Edg/131.0.0.0"


@pytest.fixture
async def account(db_session):
    company = await create_company(db_session, "La Piazza")
    user, _ = await create_member(db_session, company, role="admin")
    return user, company


async def session_token(db_session, user, company, *, age_minutes: int = 0, **overrides) -> tuple[str, RefreshToken]:
    raw, token_hash = generate_refresh_token()
    token = RefreshToken(
        **{
            "user_id": user.id,
            "company_id": company.id,
            "token_hash": token_hash,
            "device_info": CHROME_WINDOWS,
            "expires_at": datetime.now(UTC) + timedelta(days=7),
            "created_at": datetime.now(UTC) - timedelta(minutes=age_minutes),
            **overrides,
        }
    )
    db_session.add(token)
    await db_session.flush()
    return raw, token


def headers(user, company, raw: str | None = None) -> dict[str, str]:
    values = bearer(user, company, "admin")
    if raw is not None:
        values["Cookie"] = f"refresh_token={raw}"
    return values


async def call(client, method: str, url: str, request_headers: dict[str, str]):
    client.cookies.clear()
    return await client.request(method, url, headers=request_headers)


async def refresh(client, raw: str):
    client.cookies.clear()
    return await client.post("/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={raw}"})


async def reload(db_session, token: RefreshToken) -> RefreshToken:
    await db_session.refresh(token)
    return token


def error_code(response) -> str:
    return response.json()["error"]["code"]


# --- list ----------------------------------------------------------------------------


async def test_list_shows_active_sessions_newest_first_with_the_current_one(client, db_session, account):
    """Auth 21 · case 10."""
    user, company = account
    current_raw, current = await session_token(db_session, user, company, age_minutes=30)
    _, phone = await session_token(db_session, user, company, age_minutes=5, device_info=SAFARI_IPHONE)

    response = await call(client, "GET", URL, headers(user, company, current_raw))

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["id"] for item in data] == [str(phone.id), str(current.id)]
    assert [item["is_current"] for item in data] == [False, True]
    assert [item["device_label"] for item in data] == ["Safari · iPhone", "Chrome · Windows"]
    assert set(data[0]) == {"id", "device_label", "last_activity_at", "expires_at", "is_current"}


async def test_list_hides_revoked_expired_and_foreign_sessions(client, db_session, account):
    """Auth 21 · case 11."""
    user, company = account
    raw, mine = await session_token(db_session, user, company)
    await session_token(db_session, user, company, revoked_at=datetime.now(UTC), revoke_reason="logout")
    await session_token(db_session, user, company, expires_at=datetime.now(UTC) - timedelta(minutes=1))
    colleague, _ = await create_member(db_session, company, role="cook")
    await session_token(db_session, colleague, company)
    other_company = await create_company(db_session, "Outro")
    await session_token(db_session, user, other_company)

    response = await call(client, "GET", URL, headers(user, company, raw))

    assert [item["id"] for item in response.json()["data"]] == [str(mine.id)]


async def test_list_has_at_most_50_sessions(client, db_session, account):
    """Auth 21 · case 12."""
    user, company = account
    for minute in range(55):
        await session_token(db_session, user, company, age_minutes=minute)

    response = await call(client, "GET", URL, headers(user, company))

    assert len(response.json()["data"]) == 50


@pytest.mark.parametrize(
    ("user_agent", "label"),
    [
        (CHROME_WINDOWS, "Chrome · Windows"),
        (SAFARI_IPHONE, "Safari · iPhone"),
        (EDGE_WINDOWS, "Edge · Windows"),
        ("", "Aparelho desconhecido"),
        (None, "Aparelho desconhecido"),
    ],
)
def test_describe_device(user_agent, label):
    """Auth 21 · case 13."""
    assert describe_device(user_agent) == label


# --- end one -------------------------------------------------------------------------


async def test_delete_ends_another_session_and_keeps_the_current(client, db_session, account):
    """Auth 21 · case 14."""
    user, company = account
    current_raw, current = await session_token(db_session, user, company)
    other_raw, other = await session_token(db_session, user, company)

    response = await call(client, "DELETE", f"{URL}/{other.id}", headers(user, company, current_raw))

    assert response.status_code == 204
    assert (await reload(db_session, other)).revoke_reason == "ended_by_user"
    fallen = await refresh(client, other_raw)
    assert (fallen.status_code, error_code(fallen)) == (401, "SESSION_INVALID")
    assert (await reload(db_session, current)).revoked_at is None
    assert (await refresh(client, current_raw)).status_code == 200


async def test_delete_of_the_current_session_is_409(client, db_session, account):
    """Auth 21 · case 15."""
    user, company = account
    current_raw, current = await session_token(db_session, user, company)

    response = await call(client, "DELETE", f"{URL}/{current.id}", headers(user, company, current_raw))

    assert response.status_code == 409
    assert error_code(response) == "CANNOT_END_CURRENT_SESSION"
    assert (await reload(db_session, current)).revoked_at is None


async def test_delete_of_a_foreign_revoked_or_unknown_session_is_404(client, db_session, account):
    """Auth 21 · case 16."""
    user, company = account
    colleague, _ = await create_member(db_session, company, role="cook")
    _, foreign = await session_token(db_session, colleague, company)
    _, revoked = await session_token(
        db_session, user, company, revoked_at=datetime.now(UTC), revoke_reason="logout"
    )

    for session_id in (foreign.id, revoked.id, uuid.uuid4()):
        response = await call(client, "DELETE", f"{URL}/{session_id}", headers(user, company))
        assert response.status_code == 404
        assert error_code(response) == "SESSION_NOT_FOUND"
    assert (await reload(db_session, foreign)).revoked_at is None


# --- end the others ------------------------------------------------------------------


async def test_end_others_keeps_only_the_current(client, db_session, account):
    """Auth 21 · case 17."""
    user, company = account
    current_raw, current = await session_token(db_session, user, company)
    others = [(await session_token(db_session, user, company))[1] for _ in range(2)]

    response = await call(client, "POST", f"{URL}/end-others", headers(user, company, current_raw))

    assert response.status_code == 200
    assert response.json()["data"] == {"ended": 2}
    assert [(await reload(db_session, token)).revoke_reason for token in others] == [
        "ended_by_user",
        "ended_by_user",
    ]
    assert (await reload(db_session, current)).revoked_at is None


async def test_end_others_without_other_sessions_ends_none(client, db_session, account):
    """Auth 21 · case 18."""
    user, company = account
    current_raw, _ = await session_token(db_session, user, company)

    response = await call(client, "POST", f"{URL}/end-others", headers(user, company, current_raw))

    assert response.json()["data"] == {"ended": 0}


async def test_end_others_without_cookie_ends_every_session(client, db_session, account):
    """Auth 21 · case 19."""
    user, company = account
    tokens = [(await session_token(db_session, user, company))[1] for _ in range(2)]

    response = await call(client, "POST", f"{URL}/end-others", headers(user, company))

    assert response.json()["data"] == {"ended": 2}
    for token in tokens:
        assert (await reload(db_session, token)).revoked_at is not None


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", URL),
        ("DELETE", f"{URL}/{uuid.uuid4()}"),
        ("POST", f"{URL}/end-others"),
        ("POST", "/api/v1/auth/me/password"),
    ],
)
async def test_routes_without_access_token_are_401(client, method, path):
    """Auth 21 · case 20."""
    response = await call(client, method, path, {})

    assert response.status_code == 401
    assert error_code(response) == "ACCESS_TOKEN_INVALID"
