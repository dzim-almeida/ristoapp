"""The cooks a device offers, in its LIFO order (Operational 03; decisions 22 and 44)."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, get_active_member_by_user
from src.modules.operational.database import repository
from src.modules.operational.schemas import OperatorOut
from src.modules.operational.services.devices import OperationalDeviceContext, now_utc


@dataclass(frozen=True, slots=True)
class DeviceReadContext:
    """What a device reads with: the company of its own row and the cook profile (decision 8).
    Satisfies TenantContext; it has no user, so nothing can write with it."""

    company_id: uuid.UUID
    device_id: uuid.UUID
    role: CompanyRole = field(default=CompanyRole.COOK)


def read_context(device: OperationalDeviceContext) -> DeviceReadContext:
    return DeviceReadContext(company_id=device.company_id, device_id=device.device_id)


async def list_operators(session: AsyncSession, device: OperationalDeviceContext) -> list[OperatorOut]:
    """Active cooks of the company with a PIN: the last chosen on this device first, the others
    by name. Each candidate is checked like an action would (decision 23)."""
    operators = []
    for user_id in await repository.list_pin_holders(session, company_id=device.company_id):
        member = await get_active_member_by_user(session, company_id=device.company_id, user_id=user_id)
        if member is not None and member.role == CompanyRole.COOK:
            operators.append(OperatorOut(id=member.user_id, name=member.name))
    selected = await repository.selections_of(session, company_id=device.company_id, device_id=device.device_id)

    def order(operator: OperatorOut) -> tuple[int, float, str, str]:
        at: datetime | None = selected.get(operator.id)
        # Selected first, newest first; then never selected, by name (id breaks ties)
        return (0, -at.timestamp(), "", str(operator.id)) if at else (1, 0.0, operator.name.casefold(), str(operator.id))

    return sorted(operators, key=order)


async def record_selection(session: AsyncSession, device: OperationalDeviceContext, operator_id: uuid.UUID) -> None:
    """Upsert in the caller's transaction (Operational 04 and 05): a failed write changes nothing."""
    await repository.upsert_selection(
        session, company_id=device.company_id, device_id=device.device_id, operator_id=operator_id, now=now_utc()
    )
