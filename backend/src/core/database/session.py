# Async database engine, session factory and the get_db dependency.
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    # prepare_threshold=None: Neon's pooler (PgBouncer, transaction mode) breaks
    # psycopg's automatic prepared statements. connect_timeout: fail fast when
    # the database is down instead of hanging /health.
    connect_args={"prepare_threshold": None, "connect_timeout": 5},
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession]:
    async with AsyncSessionLocal() as session:
        yield session
