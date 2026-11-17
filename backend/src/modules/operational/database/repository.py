"""Queries of the operational module. Every query of company data filters by company_id; the
public pairing route has no company, and its code (or the device token) identifies the device."""

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.operational.database.model import (
    DevicePinFailure,
    OperationalDevice,
    OperationalDeviceEvent,
    OperationalPairingAttempt,
    OperationalPairingCode,
    OperatorLockout,
    OperatorPin,
    OperatorSelection,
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


async def list_events(
    session: AsyncSession, *, company_id: uuid.UUID, types: list[str], since: datetime
) -> list[tuple[OperationalDeviceEvent, str | None]]:
    """Events of these types since `since`, newest first, with the current device name."""
    stmt = (
        select(OperationalDeviceEvent, OperationalDevice.name)
        .outerjoin(
            OperationalDevice,
            (OperationalDevice.id == OperationalDeviceEvent.device_id)
            & (OperationalDevice.company_id == OperationalDeviceEvent.company_id),
        )
        .where(
            OperationalDeviceEvent.company_id == company_id,
            OperationalDeviceEvent.type.in_(types),
            OperationalDeviceEvent.created_at >= since,
        )
        .order_by(OperationalDeviceEvent.created_at.desc(), OperationalDeviceEvent.id)
    )
    return [(event, name) for event, name in (await session.execute(stmt)).all()]


# --- PIN (Operational 02) ---------------------------------------------------------------------------


async def get_pin(session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID) -> OperatorPin | None:
    stmt = select(OperatorPin).where(OperatorPin.company_id == company_id, OperatorPin.user_id == user_id)
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def upsert_pin(
    session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID, pin_hash: str, now: datetime
) -> None:
    stmt = insert(OperatorPin).values(company_id=company_id, user_id=user_id, pin_hash=pin_hash, pin_set_at=now)
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[OperatorPin.user_id], set_={"pin_hash": pin_hash, "pin_set_at": now}
        )
    )


async def get_lockout(session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID) -> OperatorLockout | None:
    stmt = select(OperatorLockout).where(OperatorLockout.company_id == company_id, OperatorLockout.user_id == user_id)
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def ensure_lockout(session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID) -> None:
    await session.execute(
        insert(OperatorLockout)
        .values(company_id=company_id, user_id=user_id)
        .on_conflict_do_nothing(index_elements=[OperatorLockout.user_id])
    )


async def count_failure(
    session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID, now: datetime
) -> tuple[int, int] | None:
    """Atomic +1 on the wrong PINs in a row, only while the cook is not blocked: the row stays
    locked until the commit, so concurrent attempts count one after another. (count, level), or
    None when another attempt has just blocked the cook."""
    stmt = (
        update(OperatorLockout)
        .where(
            OperatorLockout.company_id == company_id,
            OperatorLockout.user_id == user_id,
            (OperatorLockout.locked_until.is_(None)) | (OperatorLockout.locked_until <= now),
        )
        .values(failed_count=OperatorLockout.failed_count + 1)
        .returning(OperatorLockout.failed_count, OperatorLockout.lock_level)
        .execution_options(synchronize_session=False)
    )
    row = (await session.execute(stmt)).first()
    return (row[0], row[1]) if row else None


async def block_operator(
    session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID, level: int, until: datetime
) -> None:
    await session.execute(
        update(OperatorLockout)
        .where(OperatorLockout.company_id == company_id, OperatorLockout.user_id == user_id)
        .values(failed_count=0, lock_level=level, locked_until=until)
        .execution_options(synchronize_session=False)
    )


async def reset_lockout(session: AsyncSession, *, company_id: uuid.UUID, user_id: uuid.UUID, now: datetime) -> bool:
    """Zero count and level and lift the block; True when a block was still running."""
    current = await get_lockout(session, company_id=company_id, user_id=user_id)
    if current is None:
        return False
    was_blocked = current.locked_until is not None and current.locked_until > now
    await session.execute(
        update(OperatorLockout)
        .where(OperatorLockout.company_id == company_id, OperatorLockout.user_id == user_id)
        .values(failed_count=0, lock_level=0, locked_until=None)
        .execution_options(synchronize_session=False)
    )
    return was_blocked


async def add_device_failure(session: AsyncSession, *, device_id: uuid.UUID, failed_at: datetime) -> None:
    session.add(DevicePinFailure(device_id=device_id, failed_at=failed_at))
    await session.flush()


async def count_device_failures(session: AsyncSession, *, device_id: uuid.UUID, since: datetime) -> int:
    stmt = select(func.count()).where(DevicePinFailure.device_id == device_id, DevicePinFailure.failed_at >= since)
    return await session.scalar(stmt) or 0


async def get_actions_locked_until(session: AsyncSession, *, company_id: uuid.UUID, device_id: uuid.UUID) -> datetime | None:
    stmt = select(OperationalDevice.actions_locked_until).where(
        OperationalDevice.company_id == company_id, OperationalDevice.id == device_id
    )
    return await session.scalar(stmt)


async def block_device_actions(
    session: AsyncSession, *, company_id: uuid.UUID, device_id: uuid.UUID, now: datetime, until: datetime
) -> bool:
    """Block once: False when the device is already blocked (a concurrent attempt did it)."""
    result = await session.execute(
        update(OperationalDevice)
        .where(
            OperationalDevice.company_id == company_id,
            OperationalDevice.id == device_id,
            (OperationalDevice.actions_locked_until.is_(None)) | (OperationalDevice.actions_locked_until <= now),
        )
        .values(actions_locked_until=until)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount > 0


async def list_pin_holders(session: AsyncSession, *, company_id: uuid.UUID) -> list[uuid.UUID]:
    """Users of the company with a PIN (decision 22)."""
    return list(await session.scalars(select(OperatorPin.user_id).where(OperatorPin.company_id == company_id)))


# --- LIFO selection (Operational 03) ---------------------------------------------------------------


async def selections_of(
    session: AsyncSession, *, company_id: uuid.UUID, device_id: uuid.UUID
) -> dict[uuid.UUID, datetime]:
    stmt = select(OperatorSelection.operator_id, OperatorSelection.selected_at).where(
        OperatorSelection.company_id == company_id, OperatorSelection.device_id == device_id
    )
    return {operator_id: selected_at for operator_id, selected_at in (await session.execute(stmt)).all()}


async def upsert_selection(
    session: AsyncSession, *, company_id: uuid.UUID, device_id: uuid.UUID, operator_id: uuid.UUID, now: datetime
) -> None:
    stmt = insert(OperatorSelection).values(
        company_id=company_id, device_id=device_id, operator_id=operator_id, selected_at=now
    )
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[OperatorSelection.device_id, OperatorSelection.operator_id], set_={"selected_at": now}
        )
    )
