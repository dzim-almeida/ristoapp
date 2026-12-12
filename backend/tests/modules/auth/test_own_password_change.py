"""Auth 18: POST /auth/me/password, the signed-in user changes their own password."""

import asyncio
import logging
import re

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core.database.session import get_db
from src.core.email import EmailSendError, get_email_sender
from src.main import app
from src.modules.auth.database.model import Company, CompanyMember, PasswordResetCode, RefreshToken, User
from src.modules.auth.security.password import hash_password, verify_password
from src.modules.auth.security.tokens import hash_refresh_token
from tests.modules.team.conftest import bearer, create_company, create_member, issue_refresh_token

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/me/password"
OLD_PASSWORD = "Senha@2026"
NEW_PASSWORD = "Nova@2026x"
ORIGIN = {"Origin": "http://localhost:5173"}


async def make_user(session: AsyncSession, role: str = "admin", **overrides):
    company = await create_company(session)
    user, _ = await create_member(
        session, company, role=role, password_hash=await hash_password(OLD_PASSWORD), **overrides
    )
    return company, user


async def post(client, company, user, role="admin", *, raw: str | None = None, headers=None, extra=None, **body):
    client.cookies.clear()  # the cookie is always sent explicitly
    request_headers = {**ORIGIN, **bearer(user, company, role), **(headers or {})}
    if raw is not None:
        request_headers["Cookie"] = f"refresh_token={raw}"
    payload = {"current_password": OLD_PASSWORD, "new_password": NEW_PASSWORD, **body, **(extra or {})}
    return await client.post(URL, json=payload, headers=request_headers)


def error(response) -> dict:
    return response.json()["error"]


async def reload_user(session: AsyncSession, user: User) -> User:
    await session.refresh(user)
    return user


async def open_sessions(session: AsyncSession, user: User) -> list[RefreshToken]:
    tokens = (await session.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id))).all()
    for token in tokens:
        await session.refresh(token)
    return list(tokens)


async def _password_is(user: User, password: str) -> bool:
    ok, _ = await verify_password(password, user.password_hash)
    return ok


async def test_admin_changes_the_password(client, db_session):
    """Auth 18 · case 01."""
    company, user = await make_user(db_session)

    response = await post(client, company, user)

    assert response.status_code == 204
    assert response.content == b""
    await reload_user(db_session, user)
    assert await _password_is(user, NEW_PASSWORD)
    assert not await _password_is(user, OLD_PASSWORD)


async def test_current_session_stays_and_the_others_are_revoked(client, db_session):
    """Auth 18 · case 02."""
    company, user = await make_user(db_session)
    current = await issue_refresh_token(db_session, user, company)
    await issue_refresh_token(db_session, user, company)
    await issue_refresh_token(db_session, user, company)

    response = await post(client, company, user, raw=current)

    assert response.status_code == 204
    # The others are deleted, not revoked: a revoked token coming back would read as a theft and
    # end the session that stays (Spec 06 reuse detection)
    tokens = {t.token_hash: t for t in await open_sessions(db_session, user)}
    assert set(tokens) == {hash_refresh_token(current)}
    assert tokens[hash_refresh_token(current)].revoked_at is None


async def test_without_the_cookie_every_session_is_revoked(client, db_session):
    """Auth 18 · case 03."""
    company, user = await make_user(db_session)
    await issue_refresh_token(db_session, user, company)
    await issue_refresh_token(db_session, user, company)

    response = await post(client, company, user)

    assert response.status_code == 204
    assert await open_sessions(db_session, user) == []


async def test_wrong_current_password_changes_nothing(client, db_session):
    """Auth 18 · case 04."""
    company, user = await make_user(db_session)
    current = await issue_refresh_token(db_session, user, company)
    await issue_refresh_token(db_session, user, company)
    before = user.password_hash

    response = await post(client, company, user, raw=current, current_password="Errada@2026")

    assert response.status_code == 422
    assert error(response)["code"] == "INVALID_PASSWORD"
    assert error(response)["field"] == "current_password"
    await reload_user(db_session, user)
    assert user.password_hash == before
    assert all(t.revoked_at is None for t in await open_sessions(db_session, user))
    assert len(await open_sessions(db_session, user)) == 2  # both sessions stay open


async def test_new_password_equal_to_the_current_is_refused(client, db_session):
    """Auth 18 · case 05."""
    company, user = await make_user(db_session)
    await issue_refresh_token(db_session, user, company)
    before = user.password_hash

    response = await post(client, company, user, new_password=OLD_PASSWORD)

    assert response.status_code == 422
    assert error(response)["code"] == "PASSWORD_REUSED"
    assert error(response)["field"] == "new_password"
    assert "diferente da senha atual" in error(response)["message"]
    await reload_user(db_session, user)
    assert user.password_hash == before
    assert all(t.revoked_at is None for t in await open_sessions(db_session, user))


async def test_short_new_password_is_a_validation_error(client, db_session):
    """Auth 18 · case 06."""
    company, user = await make_user(db_session)

    response = await post(client, company, user, new_password="Abc@123")

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert "new_password" in str(response.json()["error"])


async def test_request_without_bearer_is_refused(client, db_session):
    """Auth 18 · case 07."""
    client.cookies.clear()

    response = await client.post(
        URL, json={"current_password": OLD_PASSWORD, "new_password": NEW_PASSWORD}, headers=ORIGIN
    )

    assert response.status_code == 401
    assert error(response)["code"] == "ACCESS_TOKEN_INVALID"


async def test_foreign_origin_is_refused(client, db_session):
    """Auth 18 · case 08."""
    company, user = await make_user(db_session)
    before = user.password_hash

    response = await post(client, company, user, headers={"Origin": "http://evil.com"})

    assert response.status_code == 403
    assert error(response)["code"] == "ORIGIN_NOT_ALLOWED"
    await reload_user(db_session, user)
    assert user.password_hash == before


async def test_deactivated_user_with_a_valid_access_token_is_refused(client, db_session):
    """Auth 18 · case 09."""
    company, user = await make_user(db_session)
    user.is_active = False
    await db_session.flush()
    before = user.password_hash

    response = await post(client, company, user)

    assert response.status_code == 422
    assert error(response)["code"] == "INVALID_PASSWORD"
    await reload_user(db_session, user)
    assert user.password_hash == before


async def test_user_with_a_pending_temporary_password_is_refused(client, db_session):
    """Auth 18 · case 10."""
    company, user = await make_user(db_session, pending=True)
    before = user.password_hash

    response = await post(client, company, user)

    assert response.status_code == 422
    assert error(response)["code"] == "INVALID_PASSWORD"
    await reload_user(db_session, user)
    assert user.password_hash == before


async def test_admin_gets_the_notice_email(client, db_session, email_outbox):
    """Auth 18 · case 11."""
    company, user = await make_user(db_session)

    response = await post(client, company, user)

    assert response.status_code == 204
    assert len(email_outbox) == 1
    assert email_outbox[0].to == user.email
    assert email_outbox[0].subject == "Sua senha do RistoApp foi alterada"


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_members_get_no_notice_email(client, db_session, email_outbox, role):
    """Auth 18 · case 12."""
    company, user = await make_user(db_session, role=role)

    response = await post(client, company, user, role=role)

    assert response.status_code == 204
    assert email_outbox == []


async def test_logs_have_the_event_and_no_secret_nor_email(client, db_session, email_outbox, caplog):
    """Auth 18 · case 13."""
    company, user = await make_user(db_session)
    caplog.set_level(logging.DEBUG)
    # The auth loggers do not propagate to the root handler used by caplog
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        await post(client, company, user)  # case 01
        await post(client, company, user, current_password="Errada@2026")  # case 04
        await post(client, company, user, current_password=NEW_PASSWORD, new_password="Outra@2026y")  # case 11
    finally:
        auth_logger.removeHandler(caplog.handler)

    # `extra` fields live on the record, not in the formatted text
    assert [r.user_id for r in caplog.records if r.getMessage() == "password_changed"] == [str(user.id)] * 2
    for secret in (OLD_PASSWORD, NEW_PASSWORD, "Errada@2026", "Outra@2026y", user.email):
        assert secret not in caplog.text


async def test_extra_field_is_refused(client, db_session):
    """Auth 18 · case 14."""
    company, user = await make_user(db_session)

    response = await post(client, company, user, extra={"role": "admin"})

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


@pytest.fixture
async def committed(db_engine):
    """Real sessions and commits, for the lock between two changes at the same time."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        company, user = await make_user(session)
        await session.commit()
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield factory, company, user
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await session.execute(delete(RefreshToken).where(RefreshToken.user_id == user.id))
            await session.execute(delete(CompanyMember).where(CompanyMember.user_id == user.id))
            await session.execute(delete(User).where(User.id == user.id))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


async def test_two_changes_at_the_same_time_only_one_passes(committed):
    """Auth 18 · case 15."""
    factory, company, user = committed

    async def change(new_password: str):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as own_client:
            return await post(own_client, company, user, new_password=new_password)

    first, second = await asyncio.gather(change("Primeira@2026x"), change("Segunda@2026x"))

    statuses = sorted([first.status_code, second.status_code])
    assert statuses == [204, 422]
    failed = first if first.status_code == 422 else second
    winner = "Primeira@2026x" if first.status_code == 204 else "Segunda@2026x"
    assert error(failed)["code"] == "INVALID_PASSWORD"
    async with factory() as session:
        stored = await session.get(User, user.id)
        assert await _password_is(stored, winner)


class FailingSender:
    async def send(self, message) -> None:
        raise EmailSendError("Email provider answered 503")


async def test_a_failing_provider_does_not_break_the_change(client, db_session, caplog):
    """Auth 18 · case 16."""
    company, user = await make_user(db_session)
    app.dependency_overrides[get_email_sender] = lambda: FailingSender()
    caplog.set_level(logging.DEBUG)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        response = await post(client, company, user)
    finally:
        auth_logger.removeHandler(caplog.handler)
        app.dependency_overrides.pop(get_email_sender, None)

    assert response.status_code == 204
    await reload_user(db_session, user)
    assert await _password_is(user, NEW_PASSWORD)
    failures = [r for r in caplog.records if r.getMessage() == "password_changed_notice_failed"]
    assert [r.user_id for r in failures] == [str(user.id)]
    assert user.email not in caplog.text


async def test_a_foreign_cookie_does_not_keep_this_users_sessions(client, db_session):
    """Auth 18 §6.2: a cookie of another user is harmless; the user filter keeps theirs untouched."""
    company, user = await make_user(db_session)
    other_company, other_user = await make_user(db_session)
    own = await issue_refresh_token(db_session, user, company)
    foreign = await issue_refresh_token(db_session, other_user, other_company)

    response = await post(client, company, user, raw=foreign)

    assert response.status_code == 204
    tokens = {t.token_hash: t for t in await open_sessions(db_session, user)}
    assert hash_refresh_token(own) not in tokens  # the foreign cookie keeps none of this user's sessions
    foreign_tokens = await open_sessions(db_session, other_user)
    assert all(t.revoked_at is None for t in foreign_tokens)


async def test_changing_the_password_invalidates_open_reset_codes(client, db_session, email_outbox):
    """Auth 19 · case 40 (L6)."""
    from datetime import UTC, datetime

    from src.modules.auth.constants import TERMS_VERSION

    company, user = await make_user(db_session)
    user.terms_accepted_at = datetime.now(UTC)
    user.terms_version = TERMS_VERSION
    await db_session.flush()
    await client.post("/api/v1/auth/password-reset/request", json={"email": user.email})
    code = re.search(r"\b(\d{6})\b", email_outbox[-1].text).group(1)

    response = await post(client, company, user)

    assert response.status_code == 204
    row = await db_session.scalar(select(PasswordResetCode).where(PasswordResetCode.user_id == user.id))
    await db_session.refresh(row)
    assert row.revoked_at is not None
    late = await client.post("/api/v1/auth/password-reset/verify", json={"email": user.email, "code": code})
    assert late.status_code == 422
    assert error(late)["code"] == "RESET_CODE_INVALID"


async def test_the_other_device_coming_back_does_not_end_the_session_that_stays(client, db_session):
    """Auth 18 §6.2 (found in the browser check): the old cookie is an unknown session, not a theft."""
    company, user = await make_user(db_session)
    kept = await issue_refresh_token(db_session, user, company)
    gone = await issue_refresh_token(db_session, user, company)
    await post(client, company, user, raw=kept)

    async def refresh(raw: str):
        client.cookies.clear()
        return await client.post("/api/v1/auth/refresh", headers={**ORIGIN, "Cookie": f"refresh_token={raw}"})

    stale = await refresh(gone)
    assert stale.status_code == 401
    assert error(stale)["code"] == "SESSION_INVALID"
    still = await refresh(kept)
    assert still.status_code == 200
