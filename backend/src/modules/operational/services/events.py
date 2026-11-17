"""Append-only history of the devices (decision 31). `record` never commits: the event joins the
transaction of the change it describes."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.operational.database import repository
from src.modules.operational.database.model import OperationalDeviceEvent


async def record(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    device_id: uuid.UUID | None,
    type: str,
    actor_user_id: uuid.UUID | None = None,
    operator_id: uuid.UUID | None = None,
    details: dict | None = None,
) -> None:
    """`details` never carries a secret: no code, token, hash nor PIN."""
    await repository.add_event(
        session,
        OperationalDeviceEvent(
            company_id=company_id,
            device_id=device_id,
            type=type,
            actor_user_id=actor_user_id,
            operator_id=operator_id,
            details=details,
        ),
    )
