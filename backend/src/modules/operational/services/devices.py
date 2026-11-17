"""Devices: registration, pairing code, pairing, revocation (Operational 01; decisions 2 to 7, 54)."""

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.operational import errors, security
from src.modules.operational.constants import (
    LAST_SEEN_INTERVAL,
    PAIRING_CODE_ALPHABET,
    PAIRING_CODE_LENGTH,
    PAIRING_CODE_TTL,
    PAIRING_GLOBAL_MAX_FAILURES,
    PAIRING_IP_MAX_FAILURES,
    PAIRING_WINDOW,
)
from src.modules.operational.database import repository
from src.modules.operational.database.model import (
    DeviceEventType,
    DeviceStatus,
    OperationalDevice,
    OperationalPairingCode,
)
from src.modules.operational.schemas import (
    CurrentDeviceOut,
    DeviceCreatedOut,
    DeviceCreateRequest,
    DeviceOut,
    PairedDeviceOut,
    PairedDeviceRefOut,
    PairingCodeOut,
)
from src.modules.operational.services import events

logger = logging.getLogger(__name__)

DEVICE_NAME_CONSTRAINT = "uq_operational_devices_company_name"


def _constraint_name(exc: IntegrityError) -> str | None:
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def now_utc() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class OperationalDeviceContext:
    """The paired device calling: its company comes from its own row, never from the client."""

    device_id: uuid.UUID
    company_id: uuid.UUID
    device_name: str


def _device_out(device: OperationalDevice) -> DeviceOut:
    return DeviceOut(
        id=device.id,
        name=device.name,
        status=device.status,
        paired_at=device.paired_at,
        last_seen_at=device.last_seen_at,
        revoked_at=device.revoked_at,
    )


def _log(event: str, company_id: uuid.UUID, device_id: uuid.UUID, **extra: object) -> None:
    # Ids only: never the code, the token or a hash
    logger.info(event, extra={"company_id": str(company_id), "device_id": str(device_id), **extra})


async def _issue_code(session: AsyncSession, ctx: SecurityContext, device: OperationalDevice, now: datetime) -> PairingCodeOut:
    code = security.generate_pairing_code()
    expires_at = now + PAIRING_CODE_TTL
    await repository.add_pairing_code(
        session,
        OperationalPairingCode(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            device_id=device.id,
            code_hash=security.hash_pairing_code(code),
            expires_at=expires_at,
        ),
    )
    return PairingCodeOut(code=code, expires_at=expires_at)


async def _locked(session: AsyncSession, ctx: SecurityContext, device_id: uuid.UUID) -> OperationalDevice:
    device = await repository.get_device(session, company_id=ctx.company_id, device_id=device_id, for_update=True)
    if device is None:
        raise errors.device_not_found()
    return device


# --- admin (Operational 01 §4) ---------------------------------------------------------------------


async def create_device(session: AsyncSession, ctx: SecurityContext, payload: DeviceCreateRequest) -> DeviceCreatedOut:
    """A pending device with its first code (decision 54)."""
    now = now_utc()
    try:
        async with session.begin_nested():
            device = await repository.add_device(
                session,
                OperationalDevice(
                    company_id=ctx.company_id,
                    created_by=ctx.user_id,
                    name=payload.name,
                    status=DeviceStatus.PENDING,
                ),
            )
    except IntegrityError as exc:
        if _constraint_name(exc) == DEVICE_NAME_CONSTRAINT:
            raise errors.device_name_taken() from None
        raise
    code = await _issue_code(session, ctx, device, now)
    await events.record(
        session,
        company_id=ctx.company_id,
        device_id=device.id,
        type=DeviceEventType.DEVICE_CREATED,
        actor_user_id=ctx.user_id,
    )
    await session.commit()
    _log("operational_device_created", ctx.company_id, device.id, actor_id=str(ctx.user_id))
    return DeviceCreatedOut(device=_device_out(device), pairing_code=code)


async def list_devices(session: AsyncSession, ctx: SecurityContext) -> list[DeviceOut]:
    return [_device_out(device) for device in await repository.list_devices(session, company_id=ctx.company_id)]


async def issue_pairing_code(session: AsyncSession, ctx: SecurityContext, device_id: uuid.UUID) -> PairingCodeOut:
    """"Gerar novo código" (decision 54): any status. The current device loses access at once,
    the pending codes stop working, and a revoked device is pending again."""
    now = now_utc()
    device = await _locked(session, ctx, device_id)
    await repository.invalidate_pending_codes(session, company_id=ctx.company_id, device_id=device.id, now=now)
    device.token_hash = None
    device.status = DeviceStatus.PENDING
    device.revoked_by = None
    device.revoked_at = None
    try:
        async with session.begin_nested():
            await session.flush()
    except IntegrityError as exc:
        # A revoked device coming back under a name another device took meanwhile
        if _constraint_name(exc) == DEVICE_NAME_CONSTRAINT:
            raise errors.device_name_taken() from None
        raise
    code = await _issue_code(session, ctx, device, now)
    await events.record(
        session,
        company_id=ctx.company_id,
        device_id=device.id,
        type=DeviceEventType.PAIRING_CODE_ISSUED,
        actor_user_id=ctx.user_id,
    )
    await session.commit()
    _log("operational_pairing_code_issued", ctx.company_id, device.id, actor_id=str(ctx.user_id))
    return code


async def revoke_device(session: AsyncSession, ctx: SecurityContext, device_id: uuid.UUID) -> DeviceOut:
    """Immediate (decision 6). The token hash stays, so the old device hears DEVICE_REVOKED."""
    now = now_utc()
    device = await _locked(session, ctx, device_id)
    if device.status == DeviceStatus.REVOKED:
        raise errors.device_already_revoked()
    await repository.invalidate_pending_codes(session, company_id=ctx.company_id, device_id=device.id, now=now)
    device.status = DeviceStatus.REVOKED
    device.revoked_by = ctx.user_id
    device.revoked_at = now
    await events.record(
        session,
        company_id=ctx.company_id,
        device_id=device.id,
        type=DeviceEventType.DEVICE_REVOKED,
        actor_user_id=ctx.user_id,
    )
    await session.commit()
    _log("operational_device_revoked", ctx.company_id, device.id, actor_id=str(ctx.user_id))
    return _device_out(device)


# --- pairing (public) -------------------------------------------------------------------------------


async def _check_pairing_limits(session: AsyncSession, ip: str, now: datetime) -> None:
    since = now - PAIRING_WINDOW
    count, latest = await repository.ip_failures(session, ip=ip, since=since)
    if count >= PAIRING_IP_MAX_FAILURES and latest is not None:
        raise errors.pairing_blocked(latest + PAIRING_WINDOW)
    # Global ceiling against a scan from many IPs: blocked until the window drops below it
    oldest_in_ceiling = await repository.nth_latest_failure(session, since=since, n=PAIRING_GLOBAL_MAX_FAILURES)
    if oldest_in_ceiling is not None:
        raise errors.pairing_blocked(oldest_in_ceiling + PAIRING_WINDOW)


def _well_formed(code: str) -> bool:
    return len(code) == PAIRING_CODE_LENGTH and all(char in PAIRING_CODE_ALPHABET for char in code)


async def pair(
    session: AsyncSession, counter_session: AsyncSession, *, ip: str, raw_code: str
) -> tuple[PairedDeviceOut, str]:
    """Exchange a code for the device token (returned once, for the cookie only).

    A wrong code is written in `counter_session` and committed before the error, so the
    rollback of the request never erases it (Operational 01 §6, step 4)."""
    now = now_utc()
    await _check_pairing_limits(session, ip, now)
    code = security.normalize_pairing_code(raw_code)
    found = await repository.get_pairing_code_for_update(session, security.hash_pairing_code(code)) if _well_formed(code) else None
    if found is None or found.used_at is not None or found.invalidated_at is not None or found.expires_at <= now:
        await repository.add_pairing_attempt(counter_session, ip=ip, failed_at=now)
        await counter_session.commit()
        logger.info("operational_pairing_failed")
        raise errors.invalid_pairing_code()

    device = await repository.get_device(session, company_id=found.company_id, device_id=found.device_id, for_update=True)
    assert device is not None  # a code holds its device (FK)
    token = security.generate_device_token()
    found.used_at = now
    device.token_hash = security.hash_device_token(token)
    device.status = DeviceStatus.ACTIVE
    device.paired_by = found.created_by
    device.paired_at = now
    device.last_seen_at = now
    await events.record(session, company_id=device.company_id, device_id=device.id, type=DeviceEventType.DEVICE_PAIRED)
    await session.commit()
    _log("operational_device_paired", device.company_id, device.id)
    return PairedDeviceOut(device=PairedDeviceRefOut(id=device.id, name=device.name)), token


# --- the device itself --------------------------------------------------------------------------------


async def authenticate_device(session: AsyncSession, token: str | None) -> tuple[OperationalDeviceContext, bool]:
    """(the device, whether last_seen_at was renewed). Read on every request, without cache, so a
    revocation holds on the next request (decision 6)."""
    if not token:
        raise errors.device_not_paired()
    device = await repository.get_device_by_token_hash(session, security.hash_device_token(token))
    if device is None:
        raise errors.device_not_paired()
    if device.status == DeviceStatus.REVOKED:
        raise errors.device_revoked()
    now = now_utc()
    touched = await repository.touch_last_seen(session, device_id=device.id, now=now, before=now - LAST_SEEN_INTERVAL)
    if touched:
        await session.commit()
    return OperationalDeviceContext(device_id=device.id, company_id=device.company_id, device_name=device.name), touched


async def get_current_device(session: AsyncSession, device: OperationalDeviceContext) -> CurrentDeviceOut:
    row = await repository.get_device(session, company_id=device.company_id, device_id=device.device_id)
    assert row is not None  # just authenticated
    return CurrentDeviceOut(id=row.id, name=row.name, status=row.status)
