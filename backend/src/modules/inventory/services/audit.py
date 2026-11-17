"""Audit log of the inventory module (plan §8, decision 2): who changed what and when.

`record` never commits: the entry joins the transaction of the change itself, so both
happen together or neither does.
"""

import uuid
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import AuditAction, AuditEntityType, InventoryAuditLog

Changes = dict[str, dict[str, object]]


def diff(before: Mapping[str, object], after: Mapping[str, object]) -> Changes:
    """{"field": {"from": old, "to": new}} for the fields that changed."""
    return {
        key: {"from": before.get(key), "to": after.get(key)}
        for key in sorted(before.keys() | after.keys())
        if before.get(key) != after.get(key)
    }


async def record(
    session: AsyncSession,
    ctx: SecurityContext,
    *,
    entity_type: AuditEntityType,
    entity_id: uuid.UUID,
    item_id: uuid.UUID | None,
    entity_name: str,
    action: AuditAction,
    changes: Changes | None,
    device_id: uuid.UUID | None = None,
) -> None:
    """device_id: the operational device behind the change (Transactions 15), None from the app."""
    await repository.add_audit_log(
        session,
        InventoryAuditLog(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            actor_name=ctx.name,
            entity_type=entity_type,
            entity_id=entity_id,
            item_id=item_id,
            entity_name=entity_name,
            action=action,
            changes=changes,
            device_id=str(device_id) if device_id else None,
        ),
    )
