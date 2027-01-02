"""Auth 25: attempt limit of the login.

The counter cases run on the rolled-back connection of `db_session`. The concurrency cases (22 to
25) need real sessions and commits: one shared connection cannot show two transactions.
"""

import asyncio
import logging
import re
import uuid
from datetime import UTC, datetime, timedelta, timezone

import pytest
from httpx import ASGITransport, AsyncClient
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from sqlalchemy import delete, event, func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.database.session import get_db
from src.core.logging import ExtraFormatter
from src.main import app
from src.modules.auth import errors, service, throttle
from src.modules.auth import public as auth
from src.modules.auth.database import repository
from src.modules.auth.database.model import (
    Company,
    CompanyMember,
    LoginThrottle,
    PasswordResetCode,
    RefreshToken,
    User,
)
from src.modules.auth.security import throttle_keys
from src.modules.auth.security.tokens import create_reset_challenge_token
from tests.modules.team.conftest import bearer, create_company, create_member

pytestmark = pytest.mark.anyio

LOGIN = "/api/v1/auth/login"
PASSWORD = "SenhaDeTeste123!"
NEW_PASSWORD = "OutraSenha456!"
WRONG = "senha-errada-do-teste"
EMAIL = "gerente@ristoapp.com.br"
OTHER_EMAIL = "estoquista@ristoapp.com.br"
UNKNOWN_EMAIL = "ninguem@ristoapp.com.br"
MINUTE = timedelta(minutes=1)
TOLERANCE = timedelta(seconds=10)
BLOCKED_MESSAGE = "Muitas tentativas com senha incorreta. Tente de novo em {}."


@pytest.fixture(scope="module")
def password_hash() -> str:
    # Argon2 is slow: hash once for the whole module
    return PasswordHash.recommended().hash(PASSWORD)


@pytest.fixture
def make_account(db_session, password_hash):
    async def factory(email: str = EMAIL, **overrides):
        company = await create_company(db_session)
        user, member = await create_member(
            db_session,
            company,
            role="admin",
            email=email,
            password_hash=password_hash,
            **overrides,
        )
        await db_session.commit()
        return user, company, member

    return factory


@pytest.fixture
def auth_logs(caplog):
    # The auth loggers do not propagate to the root handler used by caplog
    caplog.set_level(logging.DEBUG)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    yield caplog
    auth_logger.removeHandler(caplog.handler)


async def attempt(client, email: str = EMAIL, password: str = WRONG, **kwargs):
    return await client.post(LOGIN, json={"email": email, "password": password}, **kwargs)


async def fail(client, times: int, email: str = EMAIL) -> list:
    return [await attempt(client, email) for _ in range(times)]


def statuses(responses) -> list[int]:
    return [response.status_code for response in responses]


def error(response) -> dict:
    return response.json()["error"]


def locked_until(response) -> datetime:
    [detail] = error(response)["details"]
    assert detail["field"] == "locked_until"
    return datetime.fromisoformat(detail["message"])


def without_time(response) -> dict:
    body = response.json()
    for detail in body["error"]["details"]:
        detail["message"] = "<time>"
    return body


def assert_about(moment: datetime, duration: timedelta) -> None:
    remaining = moment - datetime.now(UTC)
    assert duration - TOLERANCE < remaining <= duration, remaining


async def buckets(session, subject_hash: str | None = None) -> list:
    """Columns only, never the identity map: the counter writes from its own sessions."""
    stmt = select(*LoginThrottle.__table__.columns)
    if subject_hash:
        stmt = stmt.where(LoginThrottle.subject_hash == subject_hash)
    return list((await session.execute(stmt)).mappings())


async def age(session, elapsed: timedelta) -> None:
    """Move every counter back in time, as if `elapsed` had passed."""
    await session.execute(
        update(LoginThrottle).values(
            window_started_at=LoginThrottle.window_started_at - elapsed,
            last_attempt_at=LoginThrottle.last_attempt_at - elapsed,
            locked_until=LoginThrottle.locked_until - elapsed,
        )
    )
    await session.commit()


async def reserve(email: str = EMAIL, times: int = 1) -> list[throttle.Reservation]:
    return [
        await throttle.reserve(
            throttle.LOGIN,
            key_hash=throttle_keys.login_key(email),
            subject_hash=throttle_keys.email_subject(email),
        )
        for _ in range(times)
    ]


def spy_on_checks(monkeypatch) -> dict[str, int]:
    """How many times each Argon2 function of the login ran."""
    calls = {"real": 0, "dummy": 0}
    real, dummy = service.verify_password, service.verify_dummy_password

    async def spy_real(password, password_hash):
        calls["real"] += 1
        return await real(password, password_hash)

    async def spy_dummy(password):
        calls["dummy"] += 1
        return await dummy(password)

    monkeypatch.setattr(service, "verify_password", spy_real)
    monkeypatch.setattr(service, "verify_dummy_password", spy_dummy)
    return calls


# --- the limit -------------------------------------------------------------------------------------


async def test_the_tenth_wrong_password_blocks_for_one_minute(client, make_account):
    """Auth 25 · case 01."""
    await make_account()

    responses = await fail(client, 10)

    assert statuses(responses) == [401] * 9 + [423]
    assert {error(r)["code"] for r in responses[:9]} == {"INVALID_CREDENTIALS"}
    blocked = responses[-1]
    assert error(blocked)["code"] == "LOGIN_BLOCKED"
    assert error(blocked)["message"] == BLOCKED_MESSAGE.format("1 minuto")
    assert error(blocked)["field"] is None
    assert_about(locked_until(blocked), MINUTE)
    assert "set-cookie" not in blocked.headers


async def test_an_unknown_email_is_answered_and_worked_exactly_like_an_existing_one(
    client, db_engine, make_account, monkeypatch
):
    """Auth 25 · case 02: same bodies, same queries in the same order, same Argon2 work."""
    await make_account()
    calls = spy_on_checks(monkeypatch)
    statements: list[str] = []

    def record(conn, cursor, statement, *args):
        statements.append(re.sub(r"sa_savepoint_\d+", "sp", statement))

    event.listen(db_engine.sync_engine, "before_cursor_execute", record)
    try:
        seen = {}
        for email in (EMAIL, UNKNOWN_EMAIL):
            statements.clear()
            calls.update(real=0, dummy=0)
            trail = []
            for _ in range(11):
                response = await attempt(client, email)
                body = without_time(response) if response.status_code == 423 else response.json()
                trail.append((response.status_code, body, list(statements), sum(calls.values())))
                statements.clear()
            seen[email] = (trail, dict(calls))
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", record)

    known, unknown = seen[EMAIL], seen[UNKNOWN_EMAIL]
    assert [step[0] for step in known[0]] == [401] * 9 + [423] * 2
    assert known[0] == unknown[0]
    # Ten checks each: the 11th attempt spends no Argon2 at all
    assert known[1] == {"real": 10, "dummy": 0}
    assert unknown[1] == {"real": 0, "dummy": 10}


async def test_a_blocked_account_refuses_the_right_password_without_argon2(
    client, make_account, monkeypatch
):
    """Auth 25 · case 03."""
    await make_account()
    await fail(client, 10)

    async def refuse(*args):
        raise AssertionError("no Argon2 while blocked")

    monkeypatch.setattr(service, "verify_password", refuse)
    monkeypatch.setattr(service, "verify_dummy_password", refuse)

    for _ in range(2):
        response = await attempt(client, password=PASSWORD)

        assert response.status_code == 423
        assert error(response)["code"] == "LOGIN_BLOCKED"
        assert "set-cookie" not in response.headers


async def test_a_right_password_before_the_limit_clears_the_count(client, db_session, make_account):
    """Auth 25 · case 04."""
    await make_account()
    await fail(client, 9)

    assert (await attempt(client, password=PASSWORD)).status_code == 200

    assert await buckets(db_session) == []
    assert statuses(await fail(client, 9)) == [401] * 9


async def test_an_expired_window_starts_a_new_count(client, db_session, make_account):
    """Auth 25 · case 05."""
    await make_account()
    await fail(client, 9)
    await age(db_session, 16 * MINUTE)

    assert statuses(await fail(client, 9)) == [401] * 9

    [bucket] = await buckets(db_session)
    assert bucket["attempts"] == 9


async def test_each_new_block_lasts_longer_and_the_last_duration_repeats(db_session):
    """Auth 25 · case 06."""
    for minutes in (1, 5, 15, 60, 60):
        allowed = await reserve(times=10)

        assert [r.allowed for r in allowed] == [True] * 10
        assert [r.attempts for r in allowed] == list(range(1, 11))
        assert [r.locked_until for r in allowed[:9]] == [None] * 9
        assert_about(allowed[-1].locked_until, minutes * MINUTE)

        [refused] = await reserve()
        assert refused.allowed is False
        assert refused.locked_until == allowed[-1].locked_until
        [bucket] = await buckets(db_session)
        assert bucket["attempts"] == 10  # a refused attempt writes nothing

        await age(db_session, minutes * MINUTE + timedelta(seconds=1))


@pytest.mark.parametrize(
    ("silence", "expected"),
    [
        pytest.param(timedelta(hours=25), MINUTE, id="case-07-a-day-without-attempts"),
        pytest.param(timedelta(hours=23), 15 * MINUTE, id="less-than-a-day-keeps-the-level"),
    ],
)
async def test_the_block_level_is_forgotten_after_a_day(db_session, silence, expected):
    """Auth 25 · case 07."""
    for served in (MINUTE, 5 * MINUTE):
        await reserve(times=10)
        await age(db_session, served + timedelta(seconds=1))
    await age(db_session, silence)

    *_, last = await reserve(times=10)

    assert_about(last.locked_until, expected)


async def test_after_the_block_the_right_password_enters(client, db_session, make_account):
    """Auth 25 · case 08."""
    await make_account()
    await fail(client, 10)
    await age(db_session, MINUTE + timedelta(seconds=1))

    response = await attempt(client, password=PASSWORD)

    assert response.status_code == 200
    assert await buckets(db_session) == []


async def test_a_right_tenth_attempt_enters_and_clears(client, db_session, make_account):
    """Auth 25 · case 09."""
    await make_account()
    await fail(client, 9)

    response = await attempt(client, password=PASSWORD)

    assert response.status_code == 200
    assert await buckets(db_session) == []


async def test_upper_case_and_spaces_fall_in_the_same_bucket(client, db_session, make_account):
    """Auth 25 · case 10."""
    await make_account()
    await fail(client, 5, "  GERENTE@RistoApp.COM.br ")

    responses = await fail(client, 5)

    assert statuses(responses) == [401] * 4 + [423]
    assert len(await buckets(db_session)) == 1


async def test_one_account_blocked_does_not_affect_another(client, make_account):
    """Auth 25 · case 11."""
    await make_account()
    await make_account(OTHER_EMAIL)
    await fail(client, 10)

    assert (await attempt(client, OTHER_EMAIL)).status_code == 401
    assert (await attempt(client, OTHER_EMAIL, PASSWORD)).status_code == 200


async def test_the_right_password_of_a_disabled_account_is_not_counted(
    client, db_session, make_account
):
    """Auth 25 · case 12."""
    user, _, _ = await make_account()
    user.is_active = False
    await db_session.commit()
    await fail(client, 9)

    responses = [await attempt(client, password=PASSWORD) for _ in range(12)]

    assert statuses(responses) == [403] * 12
    assert await buckets(db_session) == []


async def test_a_right_temporary_password_clears_the_count(client, db_session, make_account):
    """Auth 25 · case 13."""
    await make_account(pending=True)
    await fail(client, 9)

    response = await attempt(client, password=PASSWORD)

    assert response.json()["data"]["next_step"] == "change_password"
    assert await buckets(db_session) == []


# --- a new password clears the account ------------------------------------------------------------


async def block_two_accounts(user: User, other: User) -> None:
    for account in (user, other):
        await reserve(account.email, times=10)
        # A bucket known only by the user id, as a signed-in check will have (Auth 26)
        await throttle.reserve(
            throttle.LOGIN,
            key_hash=uuid.uuid4().hex,
            subject_hash=throttle_keys.user_subject(account.id),
        )


async def assert_only_the_first_was_cleared(session, user: User, other: User) -> None:
    subjects = sorted(bucket["subject_hash"] for bucket in await buckets(session))
    assert subjects == sorted(
        [throttle_keys.email_subject(other.email), throttle_keys.user_subject(other.id)]
    )


async def test_the_first_access_password_clears_the_account(client, db_session, make_account):
    """Auth 25 · case 14."""
    user, _, _ = await make_account(pending=True)
    other, _, _ = await make_account(OTHER_EMAIL)
    step = (await attempt(client, password=PASSWORD)).json()["data"]["challenge_token"]
    await block_two_accounts(user, other)

    response = await client.post(
        "/api/v1/auth/change-password",
        json={"challenge_token": step, "new_password": NEW_PASSWORD, "accept_terms": True},
    )

    assert response.status_code == 200, response.text
    await assert_only_the_first_was_cleared(db_session, user, other)


async def test_the_own_password_change_clears_the_account(client, db_session, make_account):
    """Auth 25 · case 15."""
    user, company, _ = await make_account()
    other, _, _ = await make_account(OTHER_EMAIL)
    await block_two_accounts(user, other)

    response = await client.post(
        "/api/v1/auth/me/password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        headers={**bearer(user, company, "admin"), "Origin": "http://localhost:5173"},
    )

    assert response.status_code == 204, response.text
    await assert_only_the_first_was_cleared(db_session, user, other)


async def test_the_password_reset_clears_the_account(client, db_session, make_account):
    """Auth 25 · case 16."""
    user, _, _ = await make_account()
    other, _, _ = await make_account(OTHER_EMAIL)
    user.terms_accepted_at, user.terms_version = datetime.now(UTC), "2026-09"
    now = datetime.now(UTC)
    code = await repository.add_reset_code(  # already typed: the step before the new password
        db_session,
        PasswordResetCode(
            user_id=user.id, code_hash="x" * 64, expires_at=now + 15 * MINUTE, verified_at=now
        ),
    )
    await db_session.commit()
    await block_two_accounts(user, other)

    response = await client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "challenge_token": create_reset_challenge_token(user_id=user.id, reset_id=code.id),
            "new_password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 200, response.text
    await assert_only_the_first_was_cleared(db_session, user, other)
    assert (await attempt(client, password=NEW_PASSWORD)).status_code == 200


async def test_a_new_temporary_password_clears_the_account(db_session, make_account):
    """Auth 25 · case 17."""
    user, company, member = await make_account()
    other, _, _ = await make_account(OTHER_EMAIL)
    await block_two_accounts(user, other)

    await auth.reset_temporary_password(
        db_session, company_id=company.id, member_id=member.id, issued_by=other.id
    )
    await db_session.commit()

    await assert_only_the_first_was_cleared(db_session, user, other)


async def test_a_new_temporary_password_of_another_company_clears_nothing(
    db_session, make_account
):
    """Auth 25: a member of another company does not exist, so its counter stays."""
    user, _, member = await make_account()
    other, other_company, _ = await make_account(OTHER_EMAIL)
    await reserve(times=10)

    assert (
        await auth.reset_temporary_password(
            db_session, company_id=other_company.id, member_id=member.id, issued_by=other.id
        )
        is None
    )

    assert len(await buckets(db_session)) == 1


# --- cleanup ---------------------------------------------------------------------------------------


def bucket_row(name: str, *, last_attempt: timedelta, locked_for: timedelta | None = None):
    now = datetime.now(UTC)
    return LoginThrottle(
        scope="login",
        key_hash=name,
        subject_hash=name,
        attempts=3,
        window_started_at=now - last_attempt,
        last_attempt_at=now - last_attempt,
        locked_until=None if locked_for is None else now + locked_for,
    )


async def test_purge_removes_only_the_old_and_unblocked_buckets(db_session):
    """Auth 25 · case 18."""
    day = timedelta(hours=25)
    db_session.add_all(
        [
            bucket_row("old", last_attempt=day),
            bucket_row("old-block-served", last_attempt=day, locked_for=-MINUTE),
            bucket_row("old-still-blocked", last_attempt=day, locked_for=MINUTE),
            bucket_row("recent", last_attempt=timedelta(hours=23)),
        ]
    )
    await db_session.commit()

    await throttle.purge_stale()

    assert sorted(b["key_hash"] for b in await buckets(db_session)) == ["old-still-blocked", "recent"]


async def test_purge_removes_at_most_one_hundred_buckets_at_a_time(db_session):
    """Auth 25 · case 18."""
    db_session.add_all(
        bucket_row(f"old-{n}", last_attempt=timedelta(hours=25)) for n in range(101)
    )
    await db_session.commit()

    await throttle.purge_stale()

    assert len(await buckets(db_session)) == 1


async def test_an_accepted_password_purges_and_a_wrong_one_does_not(
    client, db_session, make_account
):
    """Auth 25 · case 18."""
    await make_account()
    db_session.add(bucket_row("old", last_attempt=timedelta(hours=25)))
    await db_session.commit()

    await attempt(client)
    assert len(await buckets(db_session)) == 2

    await attempt(client, password=PASSWORD)
    assert await buckets(db_session) == []


# --- what is stored, logged and shown ---------------------------------------------------------------


async def test_the_logs_name_the_account_without_email_or_password(client, make_account, auth_logs):
    """Auth 25 · case 19."""
    user, _, _ = await make_account()
    proxy = {"headers": {"X-Forwarded-For": "203.0.113.7"}}

    for email in (EMAIL, UNKNOWN_EMAIL):
        auth_logs.clear()
        for _ in range(11):
            await attempt(client, email, **proxy)

        records = [r for r in auth_logs.records if r.getMessage().startswith("login_")]
        assert [(r.getMessage(), r.levelno) for r in records] == (
            [("login_failed", logging.INFO)] * 10 + [("login_blocked", logging.WARNING)]
        )
        account = throttle_keys.email_subject(email)[:12]
        user_id = str(user.id) if email == EMAIL else None
        assert [r.user_id for r in records] == [user_id] * 11
        assert [r.account for r in records] == [account] * 11
        assert [r.attempts for r in records] == [*range(1, 11), 10]
        assert {r.client_ip for r in records} == {"203.0.113.7"}

        lines = [ExtraFormatter("%(message)s").format(r) for r in records]
        assert f'account="{account}" attempts=1 client_ip="203.0.113.7"' in lines[0]
        for line in lines:
            assert "[redacted]" not in line
            for secret in (WRONG, PASSWORD, email, email.split("@")[0]):
                assert secret not in line


async def test_no_column_holds_the_email(client, db_session, make_account):
    """Auth 25 · case 20."""
    await make_account()
    await fail(client, 10)

    [bucket] = await buckets(db_session)

    assert bucket["scope"] == "login"
    assert bucket["key_hash"] == throttle_keys.login_key(EMAIL)
    assert bucket["subject_hash"] == throttle_keys.email_subject(EMAIL)
    for value in bucket.values():
        for secret in ("gerente", "ristoapp", WRONG):
            assert secret not in str(value)


def test_each_use_of_a_key_has_its_own_value():
    """Auth 25 · §5.3."""
    user_id = uuid.uuid4()
    keys = [
        throttle_keys.login_key(str(user_id)),
        throttle_keys.email_subject(str(user_id)),
        throttle_keys.user_subject(user_id),
    ]

    assert len(set(keys)) == 3
    assert all(re.fullmatch(r"[0-9a-f]{64}", key) for key in keys)


@pytest.mark.parametrize(
    ("remaining", "expected"),
    [
        pytest.param(timedelta(seconds=-5), "1 minuto", id="just-over"),
        pytest.param(timedelta(seconds=30), "1 minuto", id="less-than-a-minute"),
        pytest.param(MINUTE, "1 minuto", id="one-minute"),
        pytest.param(timedelta(seconds=75), "2 minutos", id="rounded-up"),
        pytest.param(5 * MINUTE, "5 minutos", id="five-minutes"),
    ],
)
def test_the_message_rounds_the_minutes_up(remaining, expected):
    """Auth 25 · case 21."""
    moment = datetime.now(UTC) + remaining

    # A time read back from the database comes in the offset of its session
    failure = errors.login_blocked(moment.astimezone(timezone(timedelta(hours=-3))))

    assert (failure.status_code, failure.code) == (423, "LOGIN_BLOCKED")
    assert failure.message == BLOCKED_MESSAGE.format(expected)
    [detail] = failure.details
    assert (detail.field, detail.message) == ("locked_until", moment.isoformat())


async def test_the_second_block_says_five_minutes(client, db_session, make_account):
    """Auth 25 · case 21."""
    await make_account()
    await fail(client, 10)
    await age(db_session, MINUTE + timedelta(seconds=1))

    responses = await fail(client, 10)
    repeated = await attempt(client)

    for blocked in (responses[-1], repeated):
        assert error(blocked)["message"] == BLOCKED_MESSAGE.format("5 minutos")
        assert locked_until(blocked).utcoffset() == timedelta(0)


async def test_a_failing_counter_stops_the_login(client, make_account, monkeypatch):
    """Auth 25 · §5.2: without counting, no password is checked."""
    await make_account()
    calls = spy_on_checks(monkeypatch)

    async def broken(*args, **kwargs):
        raise RuntimeError("counter unavailable")

    monkeypatch.setattr(repository, "upsert_login_throttle", broken)

    with pytest.raises(RuntimeError, match="counter unavailable"):
        await attempt(client, password=PASSWORD)

    assert calls == {"real": 0, "dummy": 0}


# --- real sessions -----------------------------------------------------------------------------------

WAIT = 0.3  # long enough for a request that is not blocked to finish
LIMIT = 20  # a hang is a failure, not a stuck suite


class Account:
    """A committed member, seen through sessions of its own."""

    def __init__(self, factory, user: User, company: Company, member: CompanyMember) -> None:
        self.factory, self.user, self.company, self.member = factory, user, company, member
        self.email = user.email
        self.unknown_email = f"nobody-{uuid.uuid4().hex[:8]}@ristoapp.com.br"

    async def sessions(self) -> int:
        async with self.factory() as session:
            return await session.scalar(
                select(func.count())
                .select_from(RefreshToken)
                .where(RefreshToken.user_id == self.user.id, RefreshToken.revoked_at.is_(None))
            )

    async def reload(self) -> User:
        async with self.factory() as session:
            return await session.scalar(select(User).where(User.id == self.user.id))


@pytest.fixture
async def real_account(db_engine, password_hash):
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        user = User(
            name="Carlos Almeida",
            email=f"throttle-{uuid.uuid4().hex[:8]}@ristoapp.com.br",
            password_hash=password_hash,
        )
        company = Company(trade_name="Trattoria")
        session.add_all([user, company])
        await session.flush()
        member = CompanyMember(user_id=user.id, company_id=company.id, role="cook")
        session.add(member)
        await session.commit()
    created = Account(factory, user, company, member)

    app.dependency_overrides[get_db] = get_real_db
    try:
        yield created
    finally:
        app.dependency_overrides.pop(get_db, None)
        subjects = [
            throttle_keys.email_subject(created.email),
            throttle_keys.email_subject(created.unknown_email),
        ]
        async with factory() as session:
            await session.execute(
                delete(LoginThrottle).where(LoginThrottle.subject_hash.in_(subjects))
            )
            # Cascades remove the membership and the refresh tokens
            await session.execute(delete(User).where(User.id == user.id))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


@pytest.fixture
async def real_client():
    # An unhandled error (a deadlock) must show up as the 500 the browser would get
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def hold_first_check(monkeypatch) -> tuple[asyncio.Event, asyncio.Event]:
    """Stop the first password check in the middle, until released."""
    original = service.verify_password
    reached, release = asyncio.Event(), asyncio.Event()

    async def held(password, password_hash):
        monkeypatch.setattr(service, "verify_password", original)
        result = await original(password, password_hash)
        reached.set()
        await asyncio.wait_for(release.wait(), LIMIT)
        return result

    monkeypatch.setattr(service, "verify_password", held)
    return reached, release


def pause_after(monkeypatch, name: str) -> tuple[asyncio.Event, asyncio.Event]:
    """Hold the first caller of a repository function, inside its transaction, until released."""
    original = getattr(repository, name)
    reached, release = asyncio.Event(), asyncio.Event()

    async def paused(*args):
        monkeypatch.setattr(repository, name, original)
        result = await original(*args)
        reached.set()
        await asyncio.wait_for(release.wait(), LIMIT)
        return result

    monkeypatch.setattr(repository, name, paused)
    return reached, release


def gate_checks(monkeypatch) -> tuple[list, asyncio.Event]:
    """Every password check waits at the gate; the list counts how many got there."""
    calls: list[str] = []
    release = asyncio.Event()

    def gated(name):
        original = getattr(service, name)

        async def check(*args):
            calls.append(name)
            await asyncio.wait_for(release.wait(), LIMIT)
            return await original(*args)

        monkeypatch.setattr(service, name, check)

    gated("verify_password")
    gated("verify_dummy_password")
    return calls, release


async def all_checking_or_done(calls: list, tasks: list) -> None:
    """Wait until each request has either answered or is inside its password check."""
    async with asyncio.timeout(LIMIT):
        while len(calls) + sum(task.done() for task in tasks) < len(tasks):
            await asyncio.sleep(0.01)


@pytest.mark.parametrize("known", [True, False], ids=["existing", "unknown"])
async def test_thirty_simultaneous_attempts_check_at_most_ten_passwords(
    real_account, real_client, monkeypatch, known
):
    """Auth 25 · case 22: the attempt is counted before the password is checked."""
    email = real_account.email if known else real_account.unknown_email
    calls, release = gate_checks(monkeypatch)

    tasks = [asyncio.create_task(attempt(real_client, email)) for _ in range(30)]
    await all_checking_or_done(calls, tasks)
    release.set()
    responses = await asyncio.wait_for(asyncio.gather(*tasks), LIMIT)

    assert len(calls) == 10
    assert sorted(statuses(responses)) == [401] * 9 + [423] * 21
    async with real_account.factory() as session:
        [bucket] = await buckets(session, throttle_keys.email_subject(email))
    assert (bucket["attempts"], bucket["lock_level"]) == (10, 1)  # it outlived the failed requests


@pytest.mark.parametrize("change", ["own_password", "temporary_password"])
async def test_a_password_changed_during_the_check_opens_no_session(
    real_account, real_client, monkeypatch, change
):
    """Auth 25 · case 23."""
    reached, release = hold_first_check(monkeypatch)
    logging_in = asyncio.create_task(attempt(real_client, real_account.email, PASSWORD))
    await asyncio.wait_for(reached.wait(), LIMIT)

    async with real_account.factory() as session:
        if change == "temporary_password":
            await auth.reset_temporary_password(
                session,
                company_id=real_account.company.id,
                member_id=real_account.member.id,
                issued_by=real_account.user.id,
            )
        else:
            user = await session.get(User, real_account.user.id)
            user.password_hash = PasswordHash.recommended().hash(NEW_PASSWORD)
        await asyncio.wait_for(session.commit(), LIMIT)  # the login holds no lock meanwhile
    release.set()
    response = await asyncio.wait_for(logging_in, LIMIT)

    assert response.status_code == 401
    assert error(response)["code"] == "INVALID_CREDENTIALS"
    assert "set-cookie" not in response.headers
    assert await real_account.sessions() == 0


async def test_two_logins_that_rehash_the_same_password_both_enter(
    real_account, real_client, monkeypatch
):
    """Auth 25: a rehash by another login is not a password change."""
    outdated = PasswordHash((Argon2Hasher(time_cost=1, memory_cost=8192),)).hash(PASSWORD)
    async with real_account.factory() as session:
        user = await session.get(User, real_account.user.id)
        user.password_hash = outdated
        await session.commit()
    original = service.verify_password
    waiting: list[int] = []
    checks: list[tuple[str, tuple[bool, str | None]]] = []
    release = asyncio.Event()

    async def both_read_the_outdated_hash(password, password_hash):
        if password_hash == outdated:
            waiting.append(1)
            if len(waiting) == 2:
                release.set()
            await asyncio.wait_for(release.wait(), LIMIT)
        result = await original(password, password_hash)
        checks.append((password_hash, result))
        return result

    monkeypatch.setattr(service, "verify_password", both_read_the_outdated_hash)

    responses = await asyncio.wait_for(
        asyncio.gather(
            *(attempt(real_client, real_account.email, PASSWORD) for _ in range(2))
        ),
        LIMIT,
    )

    assert statuses(responses) == [200, 200]
    assert await real_account.sessions() == 2
    # The login that lost the race checked the other one's rehash and rewrote nothing
    [rechecked] = [check for check in checks if check[0] != outdated]
    assert len(checks) == 3
    assert rechecked[1] == (True, None)
    assert (await real_account.reload()).password_hash == rechecked[0]


async def test_a_hash_changed_again_during_the_new_check_opens_no_session(
    real_account, real_client, db_engine, monkeypatch
):
    """Auth 25: one new check, with no new count, lock nor connection, and no loop."""
    original_check, original_reserve = service.verify_password, throttle.reserve
    connections_held: list[int] = []
    reservations: list[str] = []

    async def change_after_each_check(password, password_hash):
        connections_held.append(db_engine.pool.checkedout())
        result = await original_check(password, password_hash)
        async with real_account.factory() as session:
            user = await session.get(User, real_account.user.id)
            user.password_hash = PasswordHash.recommended().hash(PASSWORD)  # a new salt
            await asyncio.wait_for(session.commit(), LIMIT)  # the login holds no lock meanwhile
        return result

    async def counted_reserve(*args, **kwargs):
        reservations.append(kwargs["key_hash"])
        return await original_reserve(*args, **kwargs)

    monkeypatch.setattr(service, "verify_password", change_after_each_check)
    monkeypatch.setattr(throttle, "reserve", counted_reserve)

    response = await asyncio.wait_for(attempt(real_client, real_account.email, PASSWORD), LIMIT)

    assert response.status_code == 401
    assert error(response)["code"] == "INVALID_CREDENTIALS"
    assert "set-cookie" not in response.headers
    assert connections_held == [0, 0]
    assert len(reservations) == 1
    assert await real_account.sessions() == 0


@pytest.mark.parametrize("known", [True, False], ids=["existing", "unknown"])
async def test_no_connection_is_held_during_argon2_and_never_two(
    real_account, real_client, db_engine, monkeypatch, known
):
    """Auth 25 · case 24."""
    during_check: list[int] = []
    at_checkout: list[int] = []
    for name in ("verify_password", "verify_dummy_password"):
        original = getattr(service, name)

        async def check(*args, original=original):
            during_check.append(db_engine.pool.checkedout())
            return await original(*args)

        monkeypatch.setattr(service, name, check)

    def record(*args):
        at_checkout.append(db_engine.pool.checkedout())

    assert db_engine.pool.checkedout() == 0
    event.listen(db_engine.sync_engine, "checkout", record)
    try:
        email = real_account.email if known else real_account.unknown_email
        response = await attempt(real_client, email, PASSWORD)
    finally:
        event.remove(db_engine.sync_engine, "checkout", record)

    assert response.status_code == (200 if known else 401)
    assert during_check == [0]
    assert at_checkout and max(at_checkout) == 1


async def deactivate(account: Account, active: bool = False) -> None:
    async with account.factory() as session:
        await auth.set_member_active(
            session, company_id=account.company.id, member_id=account.member.id, is_active=active
        )
        await session.commit()


async def test_a_login_in_flight_ends_with_the_deactivation(
    real_account, real_client, monkeypatch
):
    """Auth 25 · case 25: the login came first, so the deactivation waits and deletes its session."""
    reached, release = pause_after(monkeypatch, "get_first_active_membership")
    logging_in = asyncio.create_task(attempt(real_client, real_account.email, PASSWORD))
    await asyncio.wait_for(reached.wait(), LIMIT)

    ending = asyncio.create_task(deactivate(real_account))
    await asyncio.sleep(WAIT)
    waited = not ending.done()
    release.set()
    response, _ = await asyncio.wait_for(asyncio.gather(logging_in, ending), LIMIT)

    assert waited, "the deactivation did not overlap the login"
    assert response.status_code == 200
    assert await real_account.sessions() == 0
    await deactivate(real_account, active=True)
    assert await real_account.sessions() == 0
    refreshed = await real_client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"refresh_token={response.cookies['refresh_token']}"},
    )
    assert refreshed.status_code == 401


async def test_a_login_during_the_deactivation_is_refused(real_account, real_client, monkeypatch):
    """Auth 25 · case 25: the deactivation came first, so the login reads the membership after it."""
    reached, release = pause_after(monkeypatch, "delete_company_user_tokens")
    ending = asyncio.create_task(deactivate(real_account))
    await asyncio.wait_for(reached.wait(), LIMIT)

    logging_in = asyncio.create_task(attempt(real_client, real_account.email, PASSWORD))
    await asyncio.sleep(WAIT)
    waited = not logging_in.done()
    release.set()
    _, response = await asyncio.wait_for(asyncio.gather(ending, logging_in), LIMIT)

    assert waited, "the login did not overlap the deactivation"
    assert response.status_code == 403
    assert error(response)["code"] == "NO_ACTIVE_COMPANY"
    assert await real_account.sessions() == 0
    await deactivate(real_account, active=True)
    assert await real_account.sessions() == 0
