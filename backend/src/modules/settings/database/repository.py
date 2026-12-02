import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.settings.database.model import CompanyChange, ParameterVersion, UserPreference


# --- preferences -----------------------------------------------------------------------------


async def get_theme(session: AsyncSession, user_id: uuid.UUID) -> str | None:
    return await session.scalar(select(UserPreference.theme).where(UserPreference.user_id == user_id))


async def upsert_theme(session: AsyncSession, user_id: uuid.UUID, theme: str) -> None:
    stmt = insert(UserPreference).values(user_id=user_id, theme=theme)
    stmt = stmt.on_conflict_do_update(
        index_elements=[UserPreference.user_id],
        set_={"theme": stmt.excluded.theme, "updated_at": func.now()},
    )
    await session.execute(stmt)


# --- parameter versions (every query filters by company_id) ----------------------------------


async def get_version_at(
    session: AsyncSession, company_id: uuid.UUID, at: datetime | None = None
) -> ParameterVersion | None:
    """The version in force at a moment (now when None): the newest effective_from <= moment.

    The application clock, not now(): inside a transaction now() is frozen at its start.
    """
    moment = datetime.now(UTC) if at is None else at
    stmt = (
        select(ParameterVersion)
        .where(ParameterVersion.company_id == company_id, ParameterVersion.effective_from <= moment)
        .order_by(ParameterVersion.effective_from.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


async def add_version(session: AsyncSession, version: ParameterVersion) -> ParameterVersion:
    session.add(version)
    await session.flush()
    return version


async def list_versions(
    session: AsyncSession, company_id: uuid.UUID, *, offset: int, limit: int
) -> tuple[list[ParameterVersion], int]:
    """A page of versions, newest first, plus the total."""
    where = ParameterVersion.company_id == company_id
    total = await session.scalar(select(func.count()).select_from(ParameterVersion).where(where))
    stmt = (
        select(ParameterVersion)
        .where(where)
        .order_by(ParameterVersion.effective_from.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(await session.scalars(stmt)), total


async def get_version_before(
    session: AsyncSession, company_id: uuid.UUID, version: ParameterVersion
) -> ParameterVersion | None:
    stmt = (
        select(ParameterVersion)
        .where(
            ParameterVersion.company_id == company_id,
            ParameterVersion.effective_from < version.effective_from,
        )
        .order_by(ParameterVersion.effective_from.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


# --- company changes (Settings 02) -----------------------------------------------------------


async def add_company_change(session: AsyncSession, change: CompanyChange) -> CompanyChange:
    session.add(change)
    await session.flush()
    return change


async def list_company_changes(
    session: AsyncSession, company_id: uuid.UUID, *, offset: int, limit: int
) -> tuple[list[CompanyChange], int]:
    """A page of changes, newest first, plus the total."""
    where = CompanyChange.company_id == company_id
    total = await session.scalar(select(func.count()).select_from(CompanyChange).where(where))
    stmt = (
        select(CompanyChange)
        .where(where)
        .order_by(CompanyChange.changed_at.desc(), CompanyChange.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(await session.scalars(stmt)), total
