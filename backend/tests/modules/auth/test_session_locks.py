"""Auth 24, revision 1: lock order `users` before `refresh_tokens`.

A request in flight while the sessions are ended must not leave a session behind, deadlock or
answer 500. It needs real sessions and commits: the shared rolled-back connection of `db_session`
cannot show two transactions waiting for each other.
"""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from pwdlib import PasswordHash
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.database.session import get_db
from src.main import app
from src.modules.auth import public as auth
from src.modules.auth.database import repository
from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.tokens import generate_refresh_token

pytestmark = pytest.mark.anyio

LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
PASSWORD = "SenhaDeTeste123!"
ENDINGS = ["reuse", "temporary_password", "deactivation", "revoke_member_sessions"]
WAIT = 0.3  # long enough for a request that is not blocked to finish
LIMIT = 10  # a hang is a failure, not a stuck suite


@pytest.fixture(scope="module")
def password_hash() -> str:
    return PasswordHash.recommended().hash(PASSWORD)


class Account:
    """A committed member with one live session and one token rotated long ago."""

    def __init__(self, factory, user: User, company: Company, member: CompanyMember) -> None:
        self.factory, self.user, self.company, self.member = factory, user, company, member
        self.live = ""
        self.rotated = ""

    async def open_session(self, **values) -> str:
        raw, token_hash = generate_refresh_token()
        async with self.factory() as session:
            session.add(
                RefreshToken(
                    user_id=self.user.id,
                    company_id=self.company.id,
                    token_hash=token_hash,
                    expires_at=datetime.now(UTC) + timedelta(days=7),
                    **values,
                )
            )
            await session.commit()
        return raw

    async def open_rows(self) -> int:
        async with self.factory() as session:
            tokens = await session.scalars(
                select(RefreshToken).where(
                    RefreshToken.user_id == self.user.id, RefreshToken.revoked_at.is_(None)
                )
            )
            return len(list(tokens))


@pytest.fixture
async def account(db_engine, password_hash):
    factory = async_sessionmaker(db_engine, expire_on_commit=False)

    async def get_real_db():
        async with factory() as session:
            yield session

    async with factory() as session:
        user = User(
            name="Carlos Almeida",
            email=f"lock-{uuid.uuid4().hex[:8]}@ristoapp.com.br",
            password_hash=password_hash,
        )
        company = Company(trade_name="Trattoria")
        session.add_all([user, company])
        await session.flush()
        member = CompanyMember(user_id=user.id, company_id=company.id, role="cook")
        session.add(member)
        await session.commit()
    created = Account(factory, user, company, member)
    created.live = await created.open_session()
    created.rotated = await created.open_session(
        revoked_at=datetime.now(UTC) - timedelta(minutes=5)
    )

    app.dependency_overrides[get_db] = get_real_db
    try:
        yield created
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as session:
            # Cascades remove the membership and the refresh tokens
            await session.execute(delete(User).where(User.id == user.id))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


@pytest.fixture
async def client():
    # An unhandled error (a deadlock) must show up as the 500 the browser would get
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def auth_logs(caplog):
    # The auth loggers do not propagate to the root handler used by caplog
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        auth_logger.removeHandler(caplog.handler)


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


async def post_refresh(client: AsyncClient, raw: str):
    # The cookie is always sent explicitly, never from the client jar
    client.cookies.clear()
    return await client.post(REFRESH, headers={"Cookie": f"refresh_token={raw}"})


async def end_sessions(account: Account, client: AsyncClient, ending: str) -> None:
    if ending == "reuse":
        response = await post_refresh(client, account.rotated)
        assert response.status_code == 401
        return
    async with account.factory() as session:
        if ending == "revoke_member_sessions":
            await auth.revoke_member_sessions(
                session, user_id=account.user.id, company_id=account.company.id
            )
        elif ending == "deactivation":
            await auth.set_member_active(
                session, company_id=account.company.id, member_id=account.member.id, is_active=False
            )
        else:
            await auth.reset_temporary_password(
                session,
                company_id=account.company.id,
                member_id=account.member.id,
                issued_by=account.user.id,
            )
        await session.commit()


# --- a request in flight when the sessions are ended ----------------------------------------------


@pytest.mark.parametrize("pause", ["get_session_context", "add_refresh_token"])
@pytest.mark.parametrize("ending", ENDINGS)
async def test_refresh_in_flight_leaves_no_session_behind(
    account, client, monkeypatch, ending, pause
):
    """Auth 24 · revision 1: paused before and after the new token is inserted."""
    reached, release = pause_after(monkeypatch, pause)
    refreshing = asyncio.create_task(post_refresh(client, account.live))
    await asyncio.wait_for(reached.wait(), LIMIT)

    # A client of its own: the two requests must not share a cookie jar
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test"
    ) as other:
        ending_now = asyncio.create_task(end_sessions(account, other, ending))
        await asyncio.sleep(WAIT)
        waited = not ending_now.done()
        release.set()
        response, ended = await asyncio.wait_for(
            asyncio.gather(refreshing, ending_now, return_exceptions=True), LIMIT
        )

    assert waited, "the ending did not overlap the refresh"
    assert ended is None, f"the ending failed: {ended!r}"
    assert response.status_code == 200
    assert await account.open_rows() == 0
    assert (await post_refresh(client, response.cookies["refresh_token"])).status_code == 401


@pytest.mark.parametrize("ending", ["temporary_password", "deactivation", "revoke_member_sessions"])
async def test_token_ended_while_the_refresh_waits_is_only_invalid(
    account, client, monkeypatch, auth_logs, ending
):
    """Auth 24 · revision 1: the token is gone between reading its owner and locking it."""
    reached, release = pause_after(monkeypatch, "delete_company_user_tokens"
                                   if ending != "temporary_password"
                                   else "delete_user_tokens_except")
    ending_now = asyncio.create_task(end_sessions(account, client, ending))
    await asyncio.wait_for(reached.wait(), LIMIT)

    refreshing = asyncio.create_task(post_refresh(client, account.live))
    await asyncio.sleep(WAIT)
    waited = not refreshing.done()
    release.set()
    ended, response = await asyncio.wait_for(asyncio.gather(ending_now, refreshing), LIMIT)

    assert waited, "the refresh did not overlap the ending"
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "SESSION_INVALID"
    assert await account.open_rows() == 0
    assert "refresh_token_reuse_detected" not in [r.getMessage() for r in auth_logs.records]


async def test_login_in_flight_does_not_deadlock_the_ending(account, client, monkeypatch):
    """Auth 24 · revision 1: the login over a cookie writes the old token and inserts another."""
    reached, release = pause_after(monkeypatch, "revoke_refresh_token_by_hash")
    logging_in = asyncio.create_task(
        client.post(
            LOGIN,
            json={"email": account.user.email, "password": PASSWORD},
            headers={"Cookie": f"refresh_token={account.live}"},
        )
    )
    await asyncio.wait_for(reached.wait(), LIMIT)

    ending_now = asyncio.create_task(end_sessions(account, client, "temporary_password"))
    await asyncio.sleep(WAIT)
    waited = not ending_now.done()
    release.set()
    response, ended = await asyncio.wait_for(
        asyncio.gather(logging_in, ending_now, return_exceptions=True), LIMIT
    )

    assert waited, "the ending did not overlap the login"
    assert ended is None, f"the ending failed: {ended!r}"
    assert response.status_code == 200
    assert await account.open_rows() == 0


# --- refreshes that only wait for each other -------------------------------------------------------


@pytest.mark.parametrize(
    ("second", "status"),
    [
        pytest.param("same_cookie", 409, id="same-token-is-a-race"),
        pytest.param("other_device", 200, id="another-device-works"),
    ],
)
async def test_simultaneous_refreshes_of_one_user(account, client, monkeypatch, second, status):
    """Auth 24 · revision 1: they run one after the other, with the answers they had before."""
    other_device = account.live if second == "same_cookie" else await account.open_session()
    reached, release = pause_after(monkeypatch, "get_session_context")
    first = asyncio.create_task(post_refresh(client, account.live))
    await asyncio.wait_for(reached.wait(), LIMIT)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as other:
        waiting = asyncio.create_task(post_refresh(other, other_device))
        await asyncio.sleep(WAIT)
        waited = not waiting.done()
        release.set()
        responses = await asyncio.wait_for(asyncio.gather(first, waiting), LIMIT)

    assert waited, "the second refresh did not overlap the first"
    assert [r.status_code for r in responses] == [200, status]
    if status == 409:
        assert responses[1].json()["error"]["code"] == "REFRESH_RACE"
    assert await account.open_rows() == (1 if second == "same_cookie" else 2)


async def test_unknown_token_locks_nobody(account, client, monkeypatch):
    """Auth 24 · revision 1: no owner, no lock, the same answer as before."""
    locked = []

    async def record(session, user_id):
        locked.append(user_id)

    monkeypatch.setattr(repository, "lock_user", record)

    response = await post_refresh(client, "random-value-that-was-never-issued")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "SESSION_INVALID"
    assert locked == []
