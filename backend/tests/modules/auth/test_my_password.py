"""Auth 21: the logged user changes the own password (POST /auth/me/password)."""

import logging
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from src.modules.auth.database.model import RefreshToken
from src.modules.auth.security.password import hash_password, verify_password
from src.modules.auth.security.tokens import generate_refresh_token, hash_refresh_token
from tests.modules.team.conftest import bearer, create_company, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/me/password"
OLD_PASSWORD = "senha-antiga-123"
NEW_PASSWORD = "senha-nova-456"


@pytest.fixture
def auth_logs(caplog):
    caplog.set_level(logging.INFO)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        auth_logger.removeHandler(caplog.handler)


@pytest.fixture
async def account(db_session):
    company = await create_company(db_session, "La Piazza")
    user, _ = await create_member(
        db_session,
        company,
        name="Carlos Almeida",
        email="carlos@ristoapp.com.br",
        role="stockist",
        password_hash=await hash_password(OLD_PASSWORD),
    )
    return user, company


async def session_token(db_session, user, company, *, persistent: bool = False) -> str:
    raw, token_hash = generate_refresh_token()
    db_session.add(
        RefreshToken(
            user_id=user.id,
            company_id=company.id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) + timedelta(days=7),
            is_persistent=persistent,
        )
    )
    await db_session.flush()
    return raw


async def token_of(db_session, raw: str) -> RefreshToken:
    token = await db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    await db_session.refresh(token)
    return token


async def change(client, user, company, raw: str | None = None, **body):
    client.cookies.clear()
    headers = bearer(user, company, "stockist")
    if raw is not None:
        headers["Cookie"] = f"refresh_token={raw}"
    payload = {"current_password": OLD_PASSWORD, "new_password": NEW_PASSWORD, **body}
    return await client.post(URL, json=payload, headers=headers)


async def refresh(client, raw: str):
    client.cookies.clear()
    return await client.post("/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={raw}"})


def error(response) -> dict:
    return response.json()["error"]


async def test_change_stores_new_hash_and_returns_new_session(client, db_session, account):
    """Auth 21 · case 1."""
    user, company = account
    current = await session_token(db_session, user, company)

    response = await change(client, user, company, current)

    assert response.status_code == 200
    assert response.json()["data"]["access_token"]
    new_raw = response.cookies["refresh_token"]
    assert new_raw != current
    await db_session.refresh(user)
    assert (await verify_password(NEW_PASSWORD, user.password_hash))[0]
    assert (await token_of(db_session, current)).revoke_reason == "rotated"


async def test_new_cookie_refreshes_and_old_password_no_longer_logs_in(client, db_session, account):
    """Auth 21 · case 2."""
    user, company = account
    current = await session_token(db_session, user, company)
    new_raw = (await change(client, user, company, current)).cookies["refresh_token"]

    assert (await refresh(client, new_raw)).status_code == 200
    client.cookies.clear()
    login = await client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": OLD_PASSWORD}
    )
    assert login.status_code == 401


async def test_other_devices_fall_and_the_current_session_survives(client, db_session, account):
    """Auth 21 · case 3."""
    user, company = account
    current = await session_token(db_session, user, company)
    other_device = await session_token(db_session, user, company)
    new_raw = (await change(client, user, company, current)).cookies["refresh_token"]

    other = await refresh(client, other_device)

    assert other.status_code == 401
    assert error(other)["code"] == "SESSION_INVALID"
    assert (await token_of(db_session, other_device)).revoke_reason == "password_changed"
    assert (await token_of(db_session, new_raw)).revoked_at is None
    assert (await refresh(client, new_raw)).status_code == 200


async def test_remember_me_is_kept(client, db_session, account):
    """Auth 21 · case 4."""
    user, company = account
    current = await session_token(db_session, user, company, persistent=True)

    response = await change(client, user, company, current)

    assert "max-age" in response.headers["set-cookie"].lower()
    assert (await token_of(db_session, response.cookies["refresh_token"])).is_persistent


async def test_without_cookie_every_session_ends_and_a_new_one_starts(client, db_session, account):
    """Auth 21 · case 5."""
    user, company = account
    other_device = await session_token(db_session, user, company, persistent=True)

    response = await change(client, user, company)

    assert response.status_code == 200
    assert (await token_of(db_session, other_device)).revoked_at is not None
    new_token = await token_of(db_session, response.cookies["refresh_token"])
    assert new_token.is_persistent is False


async def test_expired_cookie_is_not_the_current_session(client, db_session, account):
    """Auth 21 · case 5 (review): an expired cookie counts as no cookie."""
    user, company = account
    expired_raw, token_hash = generate_refresh_token()
    db_session.add(
        RefreshToken(
            user_id=user.id,
            company_id=company.id,
            token_hash=token_hash,
            expires_at=datetime.now(UTC) - timedelta(minutes=1),
            is_persistent=True,
        )
    )
    await db_session.flush()

    response = await change(client, user, company, expired_raw)

    assert response.status_code == 200
    assert (await token_of(db_session, expired_raw)).revoked_at is None  # never rotated
    assert (await token_of(db_session, response.cookies["refresh_token"])).is_persistent is False


async def test_wrong_current_password_is_400_and_changes_nothing(client, db_session, account):
    """Auth 21 · case 6."""
    user, company = account
    current = await session_token(db_session, user, company)

    response = await change(client, user, company, current, current_password="senha-errada-000")

    assert response.status_code == 400
    assert (error(response)["code"], error(response)["field"]) == (
        "CURRENT_PASSWORD_INVALID",
        "current_password",
    )
    assert error(response)["message"] == "Senha atual incorreta."
    await db_session.refresh(user)
    assert (await verify_password(OLD_PASSWORD, user.password_hash))[0]
    assert (await token_of(db_session, current)).revoked_at is None


async def test_new_password_equal_to_current_is_422(client, db_session, account):
    """Auth 21 · case 7."""
    user, company = account

    response = await change(client, user, company, new_password=OLD_PASSWORD)

    assert response.status_code == 422
    assert error(response)["code"] == "PASSWORD_REUSED"
    assert error(response)["field"] == "new_password"
    assert error(response)["message"] == "A nova senha precisa ser diferente da senha atual."


@pytest.mark.parametrize("new_password", ["x" * 7, " " * 8])
async def test_new_password_outside_the_policy_is_422(client, db_session, account, new_password):
    """Auth 21 · case 8."""
    user, company = account

    response = await change(client, user, company, new_password=new_password)

    assert response.status_code == 422
    assert "new_password" in [detail["field"] for detail in error(response)["details"]]


async def test_password_changed_log_has_only_the_user_id(client, db_session, account, auth_logs):
    """Auth 21 · case 9."""
    user, company = account
    await change(client, user, company)
    await db_session.refresh(user)

    [record] = [r for r in auth_logs.records if r.getMessage() == "password_changed"]
    assert record.user_id == str(user.id)
    logged = " ".join(str(value) for value in vars(record).values())
    for secret in (OLD_PASSWORD, NEW_PASSWORD, user.password_hash):
        assert secret not in logged
