"""Resale items (Inventory 24; sales decision 28): the sales module marks an item while pairing a
product, in its own transaction. Never commits."""

import logging
import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import AuditAction
from src.modules.inventory.schemas.items import ItemKind
from src.modules.inventory.services import audit
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.items import audit_item

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class ResaleMark:
    item_id: uuid.UUID
    name: str
    changed: bool  # False when the item was already marked


async def mark_resale(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> ResaleMark:
    """Marks an active raw item as a resale item in the caller's transaction (D3). Idempotent: an
    item already marked is no change and writes no audit. Unmarking is the item edit's job (D2)."""
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
    if item is None:
        raise InventoryContractError("unknown item")
    if item.replaced_by_id is not None:
        raise InventoryContractError("a replaced item cannot be a resale item")  # the caller holds the references
    if item.kind != ItemKind.RAW or not item.is_active:
        raise InventoryContractError("only an active raw item can be a resale item")
    if item.is_resale:
        return ResaleMark(item_id=item.id, name=item.name, changed=False)
    item.is_resale = True
    await session.flush()
    await audit_item(session, ctx, item, AuditAction.UPDATE, audit.diff({"is_resale": False}, {"is_resale": True}))
    logger.info(
        "inventory_item_resale_marked",
        extra={"company_id": str(ctx.company_id), "item_id": str(item.id), "actor_id": str(ctx.user_id)},
    )
    return ResaleMark(item_id=item.id, name=item.name, changed=True)
