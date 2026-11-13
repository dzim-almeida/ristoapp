"""Queries of the operational module. Every query of company data filters by company_id; the
public pairing route has no company, and its code (or the device token) identifies the device."""

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.operational.database.model import (
    OperationalDevice,
    OperationalDeviceEvent,
    OperationalPairingAttempt,
    OperationalPairingCode,
)

# --- devices -------------------------------------------------------------------------------------


async def add_device(session: AsyncSession, device: OperationalDevice) -> OperationalDevice:
    session.add(device)
    await session.flush()
    return device


async def get_device(
    session: AsyncSession, *, company_id: uuid.UUID, device_id: uuid.UUID, for_update: bool = False
) -> OperationalDevice | None:
    stmt = select(OperationalDevice).where(
        OperationalDevice.company_id == company_id, OperationalDevice.id == device_id
    )
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def list_devices(session: AsyncSession, *, company_id: uuid.UUID) -> list[OperationalDevice]:
    stmt = (
        select(OperationalDevice)
        .where(OperationalDevice.company_id == company_id)
        .order_by(func.lower(OperationalDevice.name), OperationalDevice.created_at, OperationalDevice.id)
    )
    return list(await session.scalars(stmt))


async def get_device_by_token_hash(session: AsyncSession, token_hash: str) -> OperationalDevice | None:
    stmt = select(OperationalDevice).where(OperationalDevice.token_hash == token_hash)
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def touch_last_seen(session: AsyncSession, *, device_id: uuid.UUID, now: datetime, before: datetime) -> bool:
    """Write last_seen_at only when it is older than `before` (one write every few minutes)."""
    result = await session.execute(
        update(OperationalDevice)
        .where(
            OperationalDevice.id == device_id,
            (OperationalDevice.last_seen_at.is_(None)) | (OperationalDevice.last_seen_at < before),
        )
        .values(last_seen_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount > 0


# --- pairing codes -------------------------------------------------------------------------------


async def add_pairing_code(session: AsyncSession, code: OperationalPairingCode) -> None:
    session.add(code)
    await session.flush()


async def invalidate_pending_codes(
    session: AsyncSession, *, company_id: uuid.UUID, device_id: uuid.UUID, now: datetime
) -> None:
    await session.execute(
        update(OperationalPairingCode)
        .where(
            OperationalPairingCode.company_id == company_id,
            OperationalPairingCode.device_id == device_id,
            OperationalPairingCode.used_at.is_(None),
            OperationalPairingCode.invalidated_at.is_(None),
        )
        .values(invalidated_at=now, updated_at=func.now())
        .execution_options(synchronize_session=False)
    )


async def get_pairing_code_for_update(session: AsyncSession, code_hash: str) -> OperationalPairingCode | None:
    """Locked: a concurrent pairing with the same code waits and then sees it used."""
    stmt = select(OperationalPairingCode).where(OperationalPairingCode.code_hash == code_hash).with_for_update()
    return await session.scalar(stmt.execution_options(populate_existing=True))


# --- pairing attempts (decision 4) -----------------------------------------------------------------


async def add_pairing_attempt(session: AsyncSession, *, ip: str, failed_at: datetime) -> None:
    session.add(OperationalPairingAttempt(ip=ip, failed_at=failed_at))
    await session.flush()


async def ip_failures(session: AsyncSession, *, ip: str, since: datetime) -> tuple[int, datetime | None]:
    """(failures of the IP since `since`, the latest of them)."""
    stmt = select(func.count(), func.max(OperationalPairingAttempt.failed_at)).where(
        OperationalPairingAttempt.ip == ip, OperationalPairingAttempt.failed_at >= since
    )
    count, latest = (await session.execute(stmt)).one()
    return count, latest


async def nth_latest_failure(session: AsyncSession, *, since: datetime, n: int) -> datetime | None:
    """The n-th most recent failure of every IP since `since` (None when there are fewer)."""
    stmt = (
        select(OperationalPairingAttempt.failed_at)
        .where(OperationalPairingAttempt.failed_at >= since)
        .order_by(OperationalPairingAttempt.failed_at.desc())
        .offset(n - 1)
        .limit(1)
    )
    return await session.scalar(stmt)


# --- events (decision 31): append-only, no update nor delete ----------------------------------------


async def add_event(session: AsyncSession, event: OperationalDeviceEvent) -> None:
    session.add(event)
    await session.flush()
