"""Auth 19: password reset by code, admins only (request, verify and confirm)."""

import asyncio
import logging
import re
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.config import get_settings
from src.core.database.session import get_db
from src.core.email import EmailSendError, get_email_sender
from src.main import app
from src.modules.auth.constants import TERMS_VERSION
from src.modules.auth.database.model import (
    Company,
    CompanyMember,
    CompanyRole,
    PasswordResetCode,
    RefreshToken,
    User,
)
from src.modules.auth.security.password import hash_password, verify_password
from src.modules.auth.security.reset_codes import hash_reset_code
from src.modules.auth.security.tokens import (
    ChallengePurpose,
    create_access_token,
    create_challenge_token,
    create_reset_challenge_token,
)
from tests.modules.team.conftest import create_company, create_member, issue_refresh_token

pytestmark = pytest.mark.anyio

REQUEST = "/api/v1/auth/password-reset/request"
VERIFY = "/api/v1/auth/password-reset/verify"
CONFIRM = "/api/v1/auth/password-reset/confirm"
OLD_PASSWORD = "Senha@2026"
NEW_PASSWORD = "Nova@2026x"
SUBJECT = "Código para redefinir sua senha — RistoApp"


async def make_admin(session, company: Company | None = None, role: str = "admin", **overrides):
    company = company or await create_company(session)
    user, member = await create_member(
        session, company, role=role, password_hash=await hash_password(OLD_PASSWORD), **overrides
    )
    user.terms_accepted_at = datetime.now(UTC)
    user.terms_version = TERMS_VERSION
    await session.flush()
    return company, user, member


async def request_code(client, email: str):
    return await client.post(REQUEST, json={"email": email})


def code_from(outbox) -> str:
    match = re.search(r"\b(\d{6})\b", outbox[-1].text)
    assert match, outbox[-1].text
    return match.group(1)


async def rows_of(session, user: User) -> list[PasswordResetCode]:
    rows = (
        await session.scalars(
            select(PasswordResetCode)
            .where(PasswordResetCode.user_id == user.id)
            .order_by(PasswordResetCode.created_at, PasswordResetCode.id)
        )
    ).all()
    for row in rows:
        await session.refresh(row)
    return list(rows)


async def open_row(session, user: User) -> PasswordResetCode:
    rows = [r for r in await rows_of(session, user) if r.revoked_at is None and r.used_at is None]
    assert len(rows) == 1
    return rows[0]


async def verify(client, email: str, code: str):
    return await client.post(VERIFY, json={"email": email, "code": code})


async def verified_token(client, session, outbox, user: User) -> str:
    await request_code(client, user.email)
    response = await verify(client, user.email, code_from(outbox))
    assert response.status_code == 200, response.text
    return response.json()["data"]["challenge_token"]


async def confirm(client, token: str, password: str = NEW_PASSWORD):
    return await client.post(CONFIRM, json={"challenge_token": token, "new_password": password})


def error(response) -> dict:
    return response.json()["error"]


async def password_is(user: User, password: str) -> bool:
    ok, _ = await verify_password(password, user.password_hash)
    return ok


# --- request -------------------------------------------------------------------------------------


async def test_request_for_an_eligible_admin_stores_a_code_and_sends_it(client, db_session, email_outbox):
    """Auth 19 · case 01."""
    _, user, _ = await make_admin(db_session)

    response = await request_code(client, user.email)

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"expires_in": 900}}
    assert len(await rows_of(db_session, user)) == 1
    assert len(email_outbox) == 1
    assert email_outbox[0].subject == SUBJECT
    assert email_outbox[0].to == user.email
    assert re.search(r"\b\d{6}\b", email_outbox[0].text)
    assert not re.search(r"\d{6}", email_outbox[0].subject)


async def test_request_for_an_unknown_email_gets_the_same_answer(client, db_session, email_outbox):
    """Auth 19 · case 02."""
    _, user, _ = await make_admin(db_session)
    known = await request_code(client, user.email)
    count_before = await db_session.scalar(select(func.count()).select_from(PasswordResetCode))

    response = await request_code(client, "ninguem@restaurante-exemplo.com")

    assert response.json() == known.json()
    assert await db_session.scalar(select(func.count()).select_from(PasswordResetCode)) == count_before
    assert len(email_outbox) == 1  # only the known admin's


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_request_for_a_member_gets_the_same_answer_and_sends_nothing(client, db_session, email_outbox, role):
    """Auth 19 · case 03."""
    _, user, _ = await make_admin(db_session, role=role)

    response = await request_code(client, user.email)

    assert response.status_code == 200
    assert response.json()["data"] == {"expires_in": 900}
    assert await rows_of(db_session, user) == []
    assert email_outbox == []


async def test_request_for_an_ineligible_admin_gets_the_same_answer_and_sends_nothing(
    client, db_session, email_outbox
):
    """Auth 19 · case 04."""
    _, inactive, _ = await make_admin(db_session, is_active=True)
    inactive.is_active = False
    _, inactive_link, _ = await make_admin(db_session, is_active=False)
    company_off, inactive_company, _ = await make_admin(db_session)
    company_off.is_active = False
    _, no_terms, _ = await make_admin(db_session)
    no_terms.terms_accepted_at = None
    no_terms.terms_version = None
    await db_session.flush()

    for user in (inactive, inactive_link, inactive_company, no_terms):
        response = await request_code(client, user.email)
        assert response.status_code == 200
        assert response.json()["data"] == {"expires_in": 900}
        assert await rows_of(db_session, user) == []

    assert email_outbox == []


async def test_fourth_request_in_the_same_hour_is_ignored(client, db_session, email_outbox, caplog):
    """Auth 19 · case 05."""
    _, user, _ = await make_admin(db_session)
    caplog.set_level(logging.DEBUG)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        responses = [await request_code(client, user.email) for _ in range(4)]
    finally:
        auth_logger.removeHandler(caplog.handler)

    assert {r.text for r in responses} == {responses[0].text}
    assert len(await rows_of(db_session, user)) == 3
    assert len(email_outbox) == 3
    limited = [r for r in caplog.records if r.getMessage() == "password_reset_rate_limited"]
    assert [r.user_id for r in limited] == [str(user.id)]


async def test_the_stored_code_is_an_hmac_of_the_sent_code(client, db_session, email_outbox):
    """Auth 19 · case 06."""
    _, user, _ = await make_admin(db_session)

    await request_code(client, user.email)

    code = code_from(email_outbox)
    row = (await rows_of(db_session, user))[0]
    assert re.fullmatch(r"[0-9a-f]{64}", row.code_hash)
    assert row.code_hash != code
    assert row.code_hash == hash_reset_code(user.id, code)


async def test_second_request_revokes_the_previous_code(client, db_session, email_outbox):
    """Auth 19 · case 07."""
    _, user, _ = await make_admin(db_session)

    await request_code(client, user.email)
    await request_code(client, user.email)

    # Both rows share the test transaction's now(): tell them apart by state, not by order
    rows = await rows_of(db_session, user)
    assert len(rows) == 2
    assert sorted(r.revoked_at is None for r in rows) == [False, True]
    assert (await open_row(db_session, user)).code_hash == hash_reset_code(user.id, code_from(email_outbox))


async def test_the_email_is_normalized(client, db_session, email_outbox):
    """Auth 19 · case 08."""
    _, user, _ = await make_admin(db_session, email="helena@seurestaurante.com")

    response = await request_code(client, "  Helena@SeuRestaurante.com ")

    assert response.status_code == 200
    assert len(email_outbox) == 1
    assert email_outbox[0].to == "helena@seurestaurante.com"


async def test_request_with_an_empty_email_is_a_validation_error(client):
    """Auth 19 §4.1."""
    response = await request_code(client, "   ")

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


# --- verify --------------------------------------------------------------------------------------


async def test_verify_with_the_right_code_returns_the_step_token(client, db_session, email_outbox):
    """Auth 19 · case 09."""
    _, user, _ = await make_admin(db_session)
    await request_code(client, user.email)

    response = await verify(client, user.email, code_from(email_outbox))

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["expires_in"] == 600
    assert data["challenge_token"]
    assert "set-cookie" not in response.headers
    assert (await rows_of(db_session, user))[0].verified_at is not None


async def test_wrong_code_counts_an_attempt(client, db_session, email_outbox):
    """Auth 19 · case 10."""
    _, user, _ = await make_admin(db_session)
    await request_code(client, user.email)
    wrong = "000000" if code_from(email_outbox) != "000000" else "111111"

    response = await verify(client, user.email, wrong)

    assert response.status_code == 422
    assert error(response)["code"] == "RESET_CODE_INVALID"
    assert error(response)["field"] == "code"
    assert (await rows_of(db_session, user))[0].failed_attempts == 1


async def test_five_wrong_codes_invalidate_the_code(client, db_session, email_outbox):
    """Auth 19 · case 11."""
    _, user, _ = await make_admin(db_session)
    await request_code(client, user.email)
    right = code_from(email_outbox)
    wrong = "000000" if right != "000000" else "111111"

    responses = [await verify(client, user.email, wrong) for _ in range(5)]

    assert [r.status_code for r in responses] == [422] * 5
    row = (await rows_of(db_session, user))[0]
    assert row.failed_attempts == 5
    assert row.revoked_at is not None
    late = await verify(client, user.email, right)
    assert late.status_code == 422
    assert error(late)["code"] == "RESET_CODE_INVALID"


async def test_expired_code_is_refused(client, db_session, email_outbox):
    """Auth 19 · case 12."""
    _, user, _ = await make_admin(db_session)
    await request_code(client, user.email)
    row = (await rows_of(db_session, user))[0]
    row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    await db_session.flush()

    response = await verify(client, user.email, code_from(email_outbox))

    assert response.status_code == 422
    assert error(response)["code"] == "RESET_CODE_INVALID"


async def test_a_code_works_once_in_verify(client, db_session, email_outbox):
    """Auth 19 · case 13."""
    _, user, _ = await make_admin(db_session)
    await request_code(client, user.email)
    code = code_from(email_outbox)

    first = await verify(client, user.email, code)
    second = await verify(client, user.email, code)

    assert first.status_code == 200
    assert second.status_code == 422
    assert error(second)["code"] == "RESET_CODE_INVALID"


async def test_an_old_code_after_a_new_request_is_refused(client, db_session, email_outbox):
    """Auth 19 · case 14."""
    _, user, _ = await make_admin(db_session)
    await request_code(client, user.email)
    old = code_from(email_outbox)
    await request_code(client, user.email)
    if code_from(email_outbox) == old:  # one in a million: the same code again
        pytest.skip("the new code equals the old one")

    response = await verify(client, user.email, old)

    assert response.status_code == 422
    assert error(response)["code"] == "RESET_CODE_INVALID"


async def test_verify_answers_alike_for_unknown_emails_members_and_wrong_codes(client, db_session, email_outbox):
    """Auth 19 · case 15."""
    _, admin, _ = await make_admin(db_session)
    _, member, _ = await make_admin(db_session, role="cook")
    await request_code(client, admin.email)
    wrong = "000000" if code_from(email_outbox) != "000000" else "111111"

    reference = await verify(client, admin.email, wrong)
    unknown = await verify(client, "ninguem@restaurante-exemplo.com", "123456")
    as_member = await verify(client, member.email, "123456")

    assert reference.status_code == unknown.status_code == as_member.status_code == 422
    assert reference.json() == unknown.json() == as_member.json()


@pytest.mark.parametrize("code", ["12345", "12a456", "1234567", ""])
async def test_code_outside_the_format_is_a_validation_error(client, db_session, code):
    """Auth 19 · case 16."""
    _, user, _ = await make_admin(db_session)

    response = await verify(client, user.email, code)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_a_code_is_tied_to_its_user(client, db_session, email_outbox):
    """Auth 19 · case 17."""
    _, admin_a, _ = await make_admin(db_session)
    _, admin_b, _ = await make_admin(db_session)
    await request_code(client, admin_a.email)
    code_a = code_from(email_outbox)
    await request_code(client, admin_b.email)
    if code_from(email_outbox) == code_a:
        pytest.skip("both codes are equal")

    response = await verify(client, admin_b.email, code_a)

    assert response.status_code == 422
    assert error(response)["code"] == "RESET_CODE_INVALID"


# --- confirm -------------------------------------------------------------------------------------


async def test_confirm_sets_the_new_password(client, db_session, email_outbox):
    """Auth 19 · case 18."""
    _, user, _ = await make_admin(db_session)
    token = await verified_token(client, db_session, email_outbox, user)

    response = await confirm(client, token)

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"email": user.email}}
    assert "set-cookie" not in response.headers
    await db_session.refresh(user)
    assert await password_is(user, NEW_PASSWORD)
    assert (await rows_of(db_session, user))[0].used_at is not None


async def test_confirm_works_once(client, db_session, email_outbox):
    """Auth 19 · case 19."""
    _, user, _ = await make_admin(db_session)
    token = await verified_token(client, db_session, email_outbox, user)
    await confirm(client, token)

    again = await confirm(client, token, "Outra@2026yz")

    assert again.status_code == 401
    assert error(again)["code"] == "STEP_TOKEN_INVALID"
    assert "Peça um novo código" in error(again)["message"]
    await db_session.refresh(user)
    assert await password_is(user, NEW_PASSWORD)


async def test_confirm_refuses_every_wrong_token(client, db_session):
    """Auth 19 · case 20."""
    settings = get_settings()
    user_id = (await make_admin(db_session))[1].id
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": str(user_id),
            "type": "challenge",
            "purpose": "reset_password",
            "rid": str(uuid.uuid4()),
            "iat": now - timedelta(minutes=30),
            "exp": now - timedelta(minutes=20),
        },
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    tampered = create_reset_challenge_token(user_id=user_id, reset_id=uuid.uuid4())[:-4] + "AAAA"
    first_access = create_challenge_token(
        user_id=user_id,
        purpose=ChallengePurpose.CHANGE_PASSWORD,
        remember_me=False,
        temporary_password_issued_at=now,
    )
    access = create_access_token(user_id=user_id, company_id=uuid.uuid4(), role=CompanyRole.ADMIN, name="Ana")

    for token in (expired, tampered, first_access, access):
        response = await confirm(client, token)
        assert response.status_code == 401
        assert error(response)["code"] == "STEP_TOKEN_INVALID"


async def test_confirm_revokes_every_session(client, db_session, email_outbox):
    """Auth 19 · case 21."""
    company, user, _ = await make_admin(db_session)
    for _ in range(3):
        await issue_refresh_token(db_session, user, company)
    token = await verified_token(client, db_session, email_outbox, user)

    await confirm(client, token)

    tokens = (await db_session.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id))).all()
    assert len(tokens) == 3
    for t in tokens:
        await db_session.refresh(t)
        assert t.revoked_at is not None


async def test_confirm_after_a_new_request_is_refused(client, db_session, email_outbox):
    """Auth 19 · case 22."""
    _, user, _ = await make_admin(db_session)
    token = await verified_token(client, db_session, email_outbox, user)
    await request_code(client, user.email)  # revokes the verified row

    response = await confirm(client, token)

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"
    await db_session.refresh(user)
    assert await password_is(user, OLD_PASSWORD)


async def test_confirm_after_the_admin_was_deactivated_is_refused(client, db_session, email_outbox):
    """Auth 19 · case 23."""
    _, user, _ = await make_admin(db_session)
    token = await verified_token(client, db_session, email_outbox, user)
    user.is_active = False
    await db_session.flush()

    response = await confirm(client, token)

    assert response.status_code == 401
    assert error(response)["code"] == "STEP_TOKEN_INVALID"


async def test_confirm_with_the_current_password_is_refused(client, db_session, email_outbox):
    """Auth 19 · case 24."""
    _, user, _ = await make_admin(db_session)
    token = await verified_token(client, db_session, email_outbox, user)

    response = await confirm(client, token, OLD_PASSWORD)

    assert response.status_code == 422
    assert error(response)["code"] == "PASSWORD_REUSED"
    assert error(response)["field"] == "new_password"
    assert "diferente da senha atual" in error(response)["message"]
    row = (await rows_of(db_session, user))[0]
    assert row.verified_at is not None and row.used_at is None
    retry = await confirm(client, token)  # the step is still alive
    assert retry.status_code == 200


async def test_confirm_with_a_short_password_is_a_validation_error(client, db_session, email_outbox):
    """Auth 19 · case 25."""
    _, user, _ = await make_admin(db_session)
    token = await verified_token(client, db_session, email_outbox, user)

    response = await confirm(client, token, "Abc@123")

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_confirm_ends_a_pending_temporary_password(client, db_session, email_outbox):
    """Auth 19 · case 26."""
    _, user, _ = await make_admin(db_session, pending=True)
    issued_at = user.temporary_password_issued_at
    token = await verified_token(client, db_session, email_outbox, user)

    response = await confirm(client, token)

    assert response.status_code == 200
    await db_session.refresh(user)
    assert user.must_change_password is False
    assert user.temporary_password_expires_at is None
    assert user.temporary_password_issued_at == issued_at


async def test_confirm_sends_the_changed_password_notice(client, db_session, email_outbox):
    """Auth 19 · case 27."""
    _, user, _ = await make_admin(db_session)
    token = await verified_token(client, db_session, email_outbox, user)
    email_outbox.clear()

    await confirm(client, token)

    assert len(email_outbox) == 1
    assert email_outbox[0].to == user.email
    assert email_outbox[0].subject == "Sua senha do RistoApp foi alterada"


class FailingSender:
    async def send(self, message) -> None:
        raise EmailSendError("Email provider answered 503")


async def test_a_failing_provider_does_not_break_the_request(client, db_session, caplog):
    """Auth 19 · case 28."""
    _, user, _ = await make_admin(db_session)
    app.dependency_overrides[get_email_sender] = lambda: FailingSender()
    caplog.set_level(logging.DEBUG)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        response = await request_code(client, user.email)
    finally:
        auth_logger.removeHandler(caplog.handler)
        app.dependency_overrides.pop(get_email_sender, None)

    assert response.status_code == 200
    assert response.json()["data"] == {"expires_in": 900}
    assert len(await rows_of(db_session, user)) == 1
    failures = [r for r in caplog.records if r.getMessage() == "password_reset_email_failed"]
    assert [r.user_id for r in failures] == [str(user.id)]


async def test_logs_have_the_events_and_no_secret(client, db_session, email_outbox, caplog):
    """Auth 19 · case 29."""
    _, user, _ = await make_admin(db_session)
    caplog.set_level(logging.DEBUG)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        await request_code(client, user.email)
        code = code_from(email_outbox)
        wrong = "000000" if code != "000000" else "111111"
        await verify(client, user.email, wrong)
        token = (await verify(client, user.email, code)).json()["data"]["challenge_token"]
        await confirm(client, token)
    finally:
        auth_logger.removeHandler(caplog.handler)

    events = {r.getMessage(): r for r in caplog.records}
    assert {"password_reset_requested", "password_reset_code_failed", "password_reset_completed"} <= set(events)
    assert events["password_reset_code_failed"].attempts == 1
    for secret in (code, wrong, NEW_PASSWORD, OLD_PASSWORD, user.email, token):
        assert secret not in caplog.text


@pytest.fixture
async def committed(db_engine):
    """Real sessions and commits, for the lock between two requests at the same time."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        company, user, _ = await make_admin(session)
        for _ in range(2):
            session.add(
                PasswordResetCode(
                    user_id=user.id,
                    code_hash="0" * 64,
                    expires_at=datetime.now(UTC) + timedelta(minutes=15),
                    revoked_at=datetime.now(UTC),
                )
            )
        await session.commit()
    app.dependency_overrides[get_db] = get_real_db
    try:
        yield factory, company, user
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            await session.execute(delete(PasswordResetCode).where(PasswordResetCode.user_id == user.id))
            await session.execute(delete(CompanyMember).where(CompanyMember.user_id == user.id))
            await session.execute(delete(User).where(User.id == user.id))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


async def test_two_simultaneous_requests_issue_one_code(committed, email_outbox):
    """Auth 19 · case 30."""
    factory, _, user = committed

    async def ask():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as own_client:
            return await request_code(own_client, user.email)

    first, second = await asyncio.gather(ask(), ask())

    assert first.status_code == second.status_code == 200
    async with factory() as session:
        total = await session.scalar(
            select(func.count()).select_from(PasswordResetCode).where(PasswordResetCode.user_id == user.id)
        )
    assert total == 3
    assert len(email_outbox) == 1
