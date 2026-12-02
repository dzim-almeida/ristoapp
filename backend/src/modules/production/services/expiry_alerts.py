"""Alerts of labels that expire before the lot made with them (count decision 140; Production 20)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import LotRefOut
from src.modules.production import errors
from src.modules.production.schemas.orders import ExpiryAlertOut


async def list_alerts(session: AsyncSession, ctx: SecurityContext) -> list[ExpiryAlertOut]:
    return [
        ExpiryAlertOut(
            use_id=alert.use_id,
            label_item_name=alert.item_name,
            label_lot_code=alert.label_lot_code,
            label_expires_at=alert.label_expires_at,
            lot=LotRefOut(id=alert.lot_id, code=alert.lot_code, item_name=alert.lot_item_name, expires_at=alert.lot_expires_at),
            actor_name=alert.actor_name,
            created_at=alert.created_at,
        )
        for alert in await inventory_public.list_expiry_alerts(session, ctx)
    ]


async def mark_seen(session: AsyncSession, ctx: SecurityContext, use_id: uuid.UUID) -> None:
    if not await inventory_public.acknowledge_expiry_alert(session, ctx, use_id):
        raise errors.expiry_alert_not_found()
    await session.commit()
