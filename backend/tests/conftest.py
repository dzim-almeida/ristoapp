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

import psycopg
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

TEST_DB = os.environ.get("TEST_DB", "neon").lower()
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
        "CORS_ORIGINS": "http://localhost:5173",
        "REFRESH_COOKIE_NAME": "refresh_token",
        "REFRESH_COOKIE_PATH": "/api/v1/auth",
        "REFRESH_COOKIE_SECURE": "false",
        "REFRESH_COOKIE_SAMESITE": "lax",
        "REFRESH_COOKIE_DOMAIN": "",
    }
)


@pytest.fixture(scope="session")
def anyio_backend():
    # psycopg async does not work on the Windows default ProactorEventLoop
    if sys.platform == "win32":
        return ("asyncio", {"loop_factory": asyncio.SelectorEventLoop})
    return "asyncio"


def _ensure_local_database(url: str) -> None:
    """Create the local test database when it does not exist yet."""
    target = make_url(url)
    admin_dsn = target.set(drivername="postgresql", database="postgres").render_as_string(
        hide_password=False
    )
    with psycopg.connect(admin_dsn, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (target.database,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{target.database}"')


@pytest.fixture(scope="session")
def test_database_url() -> Iterator[str]:
    if TEST_DB == "local":
        _ensure_local_database(LOCAL_TEST_DATABASE_URL)
        yield LOCAL_TEST_DATABASE_URL
        return

    if TEST_DB != "neon":
        raise ValueError(f"Unknown TEST_DB mode: {TEST_DB!r} (use 'neon' or 'local').")

    from test_db_manager import TestDatabaseManager, TestSettings

    manager = TestDatabaseManager(TestSettings())
    try:
        yield manager.provide_test_branch()
    finally:
        manager.teardown_test_branch()


@pytest.fixture(scope="session")
async def db_engine(test_database_url: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(
        test_database_url, connect_args={"prepare_threshold": None, "connect_timeout": 10}
    )
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Session bound to an outer transaction that is rolled back after the test.

    Commits made by the code under test only release a savepoint, so nothing
    persists between tests.
    """
    async with db_engine.connect() as conn:
        transaction = await conn.begin()
        session = AsyncSession(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            yield session
        finally:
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
