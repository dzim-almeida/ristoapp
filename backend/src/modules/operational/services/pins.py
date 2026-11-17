"""PIN of the cooks: set and change, check, counters and blocks (Operational 02; decisions 14, 16
to 27). The PIN is never logged, returned, nor written in an exception or an event."""

import logging
import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import (
    CompanyRole,
    SecurityContext,
    get_active_member_by_user,
    hash_password,
    verify_password,
    verify_user_password,
)
from src.modules.operational import errors
from src.modules.operational.constants import (
    DEVICE_BLOCK_DURATION,
    DEVICE_PIN_MAX_FAILURES,
    DEVICE_PIN_WINDOW,
    OPERATOR_BLOCK_DURATIONS,
    OPERATOR_MAX_FAILURES,
)
from src.modules.operational.database import repository
from src.modules.operational.database.model import DeviceEventType
from src.modules.operational.schemas import PinSetOut, PinSetRequest, SecurityAlertOut
from src.modules.operational.services import events
from src.modules.operational.services.devices import OperationalDeviceContext, now_utc

logger = logging.getLogger(__name__)

ALERT_WINDOW = timedelta(days=7)  # decision 26


@dataclass(frozen=True, slots=True)
class ValidatedOperator:
    """A cook able to operate now: active member of an active company, role cook, with a PIN."""

    user_id: uuid.UUID
    company_id: uuid.UUID
    name: str
    role: CompanyRole


async def _valid_operator(
    session: AsyncSession, company_id: uuid.UUID, operator_id: uuid.UUID
) -> tuple[ValidatedOperator, str]:
    member = await get_active_member_by_user(session, company_id=company_id, user_id=operator_id)
    if member is None or member.role != CompanyRole.COOK:
        raise errors.operator_not_allowed()
    pin = await repository.get_pin(session, company_id=company_id, user_id=operator_id)
    if pin is None:
        raise errors.pin_not_set()
    operator = ValidatedOperator(user_id=member.user_id, company_id=company_id, name=member.name, role=CompanyRole.COOK)
    return operator, pin.pin_hash


async def get_valid_operator(session: AsyncSession, company_id: uuid.UUID, operator_id: uuid.UUID) -> ValidatedOperator:
    """Read from the database on every call (decision 23): a deactivation or a role change holds
    at once. Refuses without counting a wrong PIN."""
    operator, _ = await _valid_operator(session, company_id, operator_id)
    return operator


async def verify_operator_pin(
    device: OperationalDeviceContext, operator_id: uuid.UUID, pin: str, counter_session: AsyncSession
) -> ValidatedOperator:
    """The PIN of a protected action, before any lock of an order or a lot (decision 14).

    Everything runs in `counter_session`, committed before the answer: the rollback of the
    action never erases a counter (decision 27)."""
    now = now_utc()
    company_id = device.company_id
    locked_until = await repository.get_actions_locked_until(counter_session, company_id=company_id, device_id=device.device_id)
    if locked_until is not None and locked_until > now:
        raise errors.device_blocked(locked_until)
    operator, pin_hash = await _valid_operator(counter_session, company_id, operator_id)
    lockout = await repository.get_lockout(counter_session, company_id=company_id, user_id=operator_id)
    if lockout is not None and lockout.locked_until is not None and lockout.locked_until > now:
        raise errors.operator_blocked(lockout.locked_until)  # no comparison: not an oracle

    ok, _ = await verify_password(pin, pin_hash)
    if ok:
        await repository.reset_lockout(counter_session, company_id=company_id, user_id=operator_id, now=now)
        await counter_session.commit()
        return operator
    failure = await _count_failure(counter_session, device, operator, now)
    await counter_session.commit()
    _log("operational_pin_invalid", device, operator_id)
    raise failure


async def _count_failure(
    session: AsyncSession, device: OperationalDeviceContext, operator: ValidatedOperator, now
) -> Exception:
    """Count the wrong PIN for the cook and the device and return the error to answer."""
    company_id = device.company_id
    await repository.ensure_lockout(session, company_id=company_id, user_id=operator.user_id)
    counted = await repository.count_failure(session, company_id=company_id, user_id=operator.user_id, now=now)
    await repository.add_device_failure(session, device_id=device.device_id, failed_at=now)
    await events.record(
        session, company_id=company_id, device_id=device.device_id, type=DeviceEventType.PIN_INVALID, operator_id=operator.user_id
    )
    failure: Exception
    if counted is None:
        # Another attempt blocked the cook in the meantime: no count above the limit
        lockout = await repository.get_lockout(session, company_id=company_id, user_id=operator.user_id)
        failure = errors.operator_blocked(lockout.locked_until)
    else:
        count, level = counted
        if count >= OPERATOR_MAX_FAILURES:
            new_level = min(level + 1, len(OPERATOR_BLOCK_DURATIONS))
            until = now + OPERATOR_BLOCK_DURATIONS[new_level - 1]
            await repository.block_operator(session, company_id=company_id, user_id=operator.user_id, level=new_level, until=until)
            await _alert(session, device, DeviceEventType.OPERATOR_BLOCKED, until, operator)
            failure = errors.operator_blocked(until)
        else:
            failure = errors.invalid_pin(OPERATOR_MAX_FAILURES - count)

    # Every cook's error counts for the device too: the attack tries several names (decision 25)
    failures = await repository.count_device_failures(session, device_id=device.device_id, since=now - DEVICE_PIN_WINDOW)
    if failures >= DEVICE_PIN_MAX_FAILURES:
        until = now + DEVICE_BLOCK_DURATION
        if await repository.block_device_actions(session, company_id=company_id, device_id=device.device_id, now=now, until=until):
            await _alert(session, device, DeviceEventType.DEVICE_BLOCKED, until, None)
            failure = errors.device_blocked(until)
    return failure


async def _alert(
    session: AsyncSession, device: OperationalDeviceContext, type: str, until, operator: ValidatedOperator | None
) -> None:
    details = {"locked_until": until.isoformat()}
    if operator is not None:
        details["operator_name"] = operator.name  # the name at the time, for the admin panel
    await events.record(
        session,
        company_id=device.company_id,
        device_id=device.device_id,
        type=type,
        operator_id=operator.user_id if operator else None,
        details=details,
    )
    _log(f"operational_{type}", device, operator.user_id if operator else None)


def _log(event: str, device: OperationalDeviceContext, operator_id: uuid.UUID | None) -> None:
    logger.info(
        event,
        extra={
            "company_id": str(device.company_id),
            "device_id": str(device.device_id),
            "operator_id": str(operator_id) if operator_id else None,
        },
    )


# --- "Meu PIN" (decisions 19 to 21) -----------------------------------------------------------------


async def set_pin(session: AsyncSession, ctx: SecurityContext, payload: PinSetRequest) -> PinSetOut:
    """Set or replace the PIN with the account password; lifts a running block."""
    if ctx.role != CompanyRole.COOK:
        raise errors.pin_only_for_cooks()
    # verify_user_password refuses an account still on a temporary password (decision 20)
    if not await verify_user_password(session, user_id=ctx.user_id, company_id=ctx.company_id, password=payload.password):
        raise errors.invalid_password()
    pin_hash = await hash_password(payload.pin)
    now = now_utc()
    await repository.upsert_pin(session, company_id=ctx.company_id, user_id=ctx.user_id, pin_hash=pin_hash, now=now)
    unlocked = await repository.reset_lockout(session, company_id=ctx.company_id, user_id=ctx.user_id, now=now)
    await events.record(
        session,
        company_id=ctx.company_id,
        device_id=None,
        type=DeviceEventType.PIN_CHANGED,
        actor_user_id=ctx.user_id,
        operator_id=ctx.user_id,
        details={"unlocked": unlocked},
    )
    await session.commit()
    logger.info("operational_pin_changed", extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id)})
    return PinSetOut(pin_set_at=now, unlocked=unlocked)


# --- alerts (decision 26) ---------------------------------------------------------------------------


async def list_alerts(session: AsyncSession, ctx: SecurityContext) -> list[SecurityAlertOut]:
    rows = await repository.list_events(
        session,
        company_id=ctx.company_id,
        types=[DeviceEventType.DEVICE_BLOCKED, DeviceEventType.OPERATOR_BLOCKED],
        since=now_utc() - ALERT_WINDOW,
    )
    return [
        SecurityAlertOut(
            type=event.type,
            device_name=device_name or "",
            operator_name=(event.details or {}).get("operator_name"),
            locked_until=(event.details or {})["locked_until"],
            created_at=event.created_at,
        )
        for event, device_name in rows
    ]
