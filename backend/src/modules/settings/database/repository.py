import uuid
from collections.abc import Collection, Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.settings.database.model import (
    CompanyChange,
    Notification,
    NotificationPreference,
    NotificationSweep,
    ParameterVersion,
    UserPreference,
)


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


# --- notifications (Settings 03): every read filters by user and company ---------------------


async def users_with_kind_off(
    session: AsyncSession, user_ids: Collection[uuid.UUID], kinds: Collection[str]
) -> set[tuple[uuid.UUID, str]]:
    """(user, kind) pairs turned off among the given users and kinds."""
    stmt = select(NotificationPreference.user_id, NotificationPreference.kind).where(
        NotificationPreference.user_id.in_(list(user_ids)),
        NotificationPreference.kind.in_(list(kinds)),
        NotificationPreference.enabled.is_(False),
    )
    return {(user_id, kind) for user_id, kind in (await session.execute(stmt)).tuples()}


async def insert_notifications(session: AsyncSession, rows: Sequence[dict]) -> int:
    """One statement for every pair; a lot already notified to a user is skipped (D4)."""
    stmt = insert(Notification).values(list(rows)).on_conflict_do_nothing().returning(Notification.id)
    # rowcount of a multi-row INSERT is not reliable with psycopg: count what came back
    return len((await session.execute(stmt)).all())


async def claim_sweep(session: AsyncSession, company_id: uuid.UUID, now: datetime, every: timedelta) -> bool:
    """True when this request runs the sweep of the company (D5): the row is created, or moved
    forward only when the last sweep is older than `every`. The row lock of the upsert makes a
    simultaneous request wait and then find the fresh time, so only one of them sweeps."""
    stmt = insert(NotificationSweep).values(company_id=company_id, swept_at=now)
    stmt = stmt.on_conflict_do_update(
        index_elements=[NotificationSweep.company_id],
        set_={"swept_at": now},
        where=NotificationSweep.swept_at < now - every,
    ).returning(NotificationSweep.company_id)
    return (await session.execute(stmt)).first() is not None


async def delete_notifications_before(session: AsyncSession, company_id: uuid.UUID, moment: datetime) -> None:
    await session.execute(
        delete(Notification).where(Notification.company_id == company_id, Notification.created_at < moment)
    )


def _own(user_id: uuid.UUID, company_id: uuid.UUID) -> tuple:
    return (Notification.user_id == user_id, Notification.company_id == company_id)


async def list_notifications(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    company_id: uuid.UUID,
    read: bool | None,
    offset: int,
    limit: int,
) -> tuple[list[Notification], int]:
    """A page of the user's notices, newest first; read=None lists all of them."""
    stmt: Select = select(Notification).where(*_own(user_id, company_id))
    if read is not None:
        stmt = stmt.where(Notification.read_at.is_not(None) if read else Notification.read_at.is_(None))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    page = stmt.order_by(Notification.created_at.desc(), Notification.id.desc()).offset(offset).limit(limit)
    return list(await session.scalars(page)), total


async def count_notifications(session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID) -> tuple[int, int]:
    """(total, unread) of the user."""
    stmt = select(func.count(), func.count().filter(Notification.read_at.is_(None))).where(
        *_own(user_id, company_id)
    )
    total, unread = (await session.execute(stmt)).one()
    return total, unread


async def mark_read(
    session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID, notification_id: uuid.UUID | None, now: datetime
) -> int:
    """Marks the unread notices of the user (one, or all when notification_id is None)."""
    stmt = update(Notification).where(*_own(user_id, company_id), Notification.read_at.is_(None))
    if notification_id is not None:
        stmt = stmt.where(Notification.id == notification_id)
    return (await session.execute(stmt.values(read_at=now))).rowcount


async def get_notification(
    session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID, notification_id: uuid.UUID
) -> Notification | None:
    stmt = (
        select(Notification)
        .where(*_own(user_id, company_id), Notification.id == notification_id)
        .execution_options(populate_existing=True)
    )
    return await session.scalar(stmt)


async def get_preferences(session: AsyncSession, user_id: uuid.UUID) -> dict[str, bool]:
    stmt = select(NotificationPreference.kind, NotificationPreference.enabled).where(
        NotificationPreference.user_id == user_id
    )
    return dict((await session.execute(stmt)).tuples().all())


async def upsert_preference(session: AsyncSession, user_id: uuid.UUID, kind: str, enabled: bool) -> None:
    stmt = insert(NotificationPreference).values(user_id=user_id, kind=kind, enabled=enabled)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_settings_notification_preferences_user_kind",
        set_={"enabled": stmt.excluded.enabled, "updated_at": func.now()},
    )
    await session.execute(stmt)
