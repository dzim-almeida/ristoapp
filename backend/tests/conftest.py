# pytest configuration: test settings, test database and shared fixtures.
#
# TEST_DB picks the database used by the suite:
#   - "neon" (default): an ephemeral Neon branch per test session (needs .env.test)
#   - "local": the `ristoapp_test` database in the Docker Compose Postgres
#     (override the URL with TEST_DATABASE_URL, e.g. when DB_PORT is not 5432)
import asyncio
import os
import sys
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

if TYPE_CHECKING:
    from src.core.email import EmailMessage

TEST_DB = os.environ.get("TEST_DB", "neon").lower()
ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"
LOCAL_TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://ristoapp:ristoapp_dev_password@localhost:5432/ristoapp_test",
)

# Every setting read by the app is pinned here, before any `src` import, so a
# developer's backend/.env never leaks into the tests (e.g. a migrations URL
# pointing to a real database).
os.environ.update(
    {
        "ENVIRONMENT": "test",
        "DATABASE_URL": LOCAL_TEST_DATABASE_URL,
        "DATABASE_URL_MIGRATIONS": "",
        "SECRET_KEY": "test-only-secret-key-0123456789-abcdefghij",
        "JWT_ALGORITHM": "HS256",
        "ACCESS_TOKEN_EXPIRE_MINUTES": "15",
        "REFRESH_TOKEN_EXPIRE_DAYS": "7",
        "REFRESH_TOKEN_REMEMBER_DAYS": "30",
        "SESSION_ABSOLUTE_DAYS": "90",
        "CORS_ORIGINS": "http://localhost:5173",
        "REFRESH_COOKIE_NAME": "refresh_token",
        "REFRESH_COOKIE_PATH": "/api/v1/auth",
        "REFRESH_COOKIE_SECURE": "false",
        "REFRESH_COOKIE_SAMESITE": "lax",
        "REFRESH_COOKIE_DOMAIN": "",
        "EMAIL_BACKEND": "memory",
        "EMAIL_FROM": "RistoApp <nao-responda@ristoapp.invalid>",
        # Empty reads as "not set" (CORE-04): no reply-to and no logo in the tests
        "EMAIL_REPLY_TO": "",
        "EMAIL_LOGO_URL": "",
    }
)
# A key from the developer's .env never reaches the tests; an empty string would become SecretStr("")
os.environ.pop("RESEND_API_KEY", None)


@pytest.fixture(scope="session")
def anyio_backend():
    # psycopg async does not work on the Windows default ProactorEventLoop
    if sys.platform == "win32":
        return ("asyncio", {"loop_factory": asyncio.SelectorEventLoop})
    return "asyncio"


def _admin_dsn(url: str, database: str | None = None) -> str:
    """Plain psycopg DSN for the same server (optionally another database)."""
    target = make_url(url).set(drivername="postgresql")
    if database:
        target = target.set(database=database)
    return target.render_as_string(hide_password=False)


def _ensure_local_database(url: str) -> None:
    """Create the local test database when it does not exist yet."""
    name = make_url(url).database
    with psycopg.connect(_admin_dsn(url, "postgres"), autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{name}"')


def _reset_ephemeral_schema(url: str) -> None:
    """Recreate `public` in the ephemeral Neon branch created by this session.

    A schema-only branch inherits the parent's tables but not the row in
    alembic_version, so `upgrade head` would try to create them again.
    Never call this with any other URL: the parent branch must stay untouched.
    """
    with psycopg.connect(_admin_dsn(url), autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


def _migrate(url: str) -> None:
    """Build the test schema with `alembic upgrade head`, which also validates the migrations."""
    from src.core.config import get_settings

    os.environ["DATABASE_URL"] = url
    os.environ["DATABASE_URL_MIGRATIONS"] = url
    get_settings.cache_clear()
    command.upgrade(Config(str(ALEMBIC_INI)), "head")


@pytest.fixture(scope="session")
def test_database_url() -> Iterator[str]:
    if TEST_DB == "local":
        _ensure_local_database(LOCAL_TEST_DATABASE_URL)
        _migrate(LOCAL_TEST_DATABASE_URL)
        yield LOCAL_TEST_DATABASE_URL
        return

    if TEST_DB != "neon":
        raise ValueError(f"Unknown TEST_DB mode: {TEST_DB!r} (use 'neon' or 'local').")

    from test_db_manager import TestDatabaseManager, TestSettings

    manager = TestDatabaseManager(TestSettings())
    try:
        branch_url = manager.provide_test_branch()
        _reset_ephemeral_schema(branch_url)
        _migrate(branch_url)
        yield branch_url
    finally:
        manager.teardown_test_branch()


@pytest.fixture(scope="session")
async def db_engine(test_database_url: str) -> AsyncIterator[AsyncEngine]:
    from src.modules.auth import throttle

    engine = create_async_engine(
        test_database_url, connect_args={"prepare_threshold": None, "connect_timeout": 10}
    )
    # The attempt counter opens sessions of its own (Auth 25): never on the app's factory
    app_factory = throttle._session_factory
    throttle._session_factory = async_sessionmaker(engine, expire_on_commit=False)
    yield engine
    throttle._session_factory = app_factory
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Session bound to an outer transaction that is rolled back after the test.

    Commits made by the code under test only release a savepoint, so nothing
    persists between tests.
    """
    from src.modules.auth import throttle

    async with db_engine.connect() as conn:
        transaction = await conn.begin()
        join = {"bind": conn, "join_transaction_mode": "create_savepoint", "expire_on_commit": False}
        session = AsyncSession(**join)
        # Same connection for the attempt counter (Auth 25): its commits are rolled back too
        committed_factory = throttle._session_factory
        throttle._session_factory = async_sessionmaker(**join)
        try:
            yield session
        finally:
            throttle._session_factory = committed_factory
            await session.close()
            await transaction.rollback()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """HTTP client for the app, with get_db bound to the rolled-back test session."""
    from src.core.database.session import get_db
    from src.main import app

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def email_outbox() -> Iterator[list["EmailMessage"]]:
    """Messages sent during the test (memory sender), empty at the start."""
    from src.core.email import get_email_sender
    from src.core.email.backends import MemoryEmailSender

    sender = get_email_sender()
    assert isinstance(sender, MemoryEmailSender)
    sender.outbox.clear()
    yield sender.outbox
    sender.outbox.clear()
