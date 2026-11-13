"""Writes of the device: the cook behind each one (Operational 04 and 05; decisions 15, 30, 44, 50).

The functions here run before the business function of the other module, in the same session:
the LIFO selection and the event are flushed in the transaction that the business function
commits. When it refuses, the request ends without a commit and nothing of them is kept.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.operational.database.model import DeviceEventType
from src.modules.operational.services import events, operators, pins
from src.modules.operational.services.devices import OperationalDeviceContext
from src.modules.operational.services.pins import ValidatedOperator


@dataclass(frozen=True, slots=True)
class DeviceActionContext:
    """The author of a device write and the device that writes it."""

    security: SecurityContext  # the cook, built from the database (decision 23), never from a JWT
    device_id: uuid.UUID


def _as_author(device: OperationalDeviceContext, operator: ValidatedOperator) -> DeviceActionContext:
    security = SecurityContext(
        user_id=operator.user_id, company_id=device.company_id, role=CompanyRole.COOK, name=operator.name
    )
    return DeviceActionContext(security=security, device_id=device.device_id)


def _text(details: dict) -> dict:
    """JSON-ready details: ids as text, empty values out."""
    return {
        key: [str(v) for v in value] if isinstance(value, list) else str(value) if isinstance(value, uuid.UUID) else value
        for key, value in details.items()
        if value is not None
    }


async def _register(
    session: AsyncSession,
    device: OperationalDeviceContext,
    operator: ValidatedOperator,
    type: str,
    action: str,
    details: dict,
) -> DeviceActionContext:
    await operators.record_selection(session, device, operator.user_id)
    await events.record(
        session,
        company_id=device.company_id,
        device_id=device.device_id,
        type=type,
        operator_id=operator.user_id,
        details=_text({"action": action, **details}),
    )
    return _as_author(device, operator)


async def declared(
    session: AsyncSession, device: OperationalDeviceContext, operator_id: uuid.UUID, action: str, **details
) -> DeviceActionContext:
    """A write without PIN (decision 50): the declared cook must be an active cook of the
    company with a PIN. A PIN block does not stop it (decision 25)."""
    operator = await pins.get_valid_operator(session, device.company_id, operator_id)
    return await _register(session, device, operator, DeviceEventType.DECLARED_ACTION, action, details)


async def protected(
    session: AsyncSession, device: OperationalDeviceContext, operator: ValidatedOperator, action: str, **details
) -> DeviceActionContext:
    """A write after a right PIN (Operational 05). The cook is checked again in the transaction
    of the write: a deactivation between the PIN and the write does not pass (decision 14)."""
    current = await pins.get_valid_operator(session, device.company_id, operator.user_id)
    return await _register(session, device, current, DeviceEventType.PROTECTED_ACTION, action, details)
