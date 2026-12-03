"""Reading a label inside an order (Production 20 §6.3; count decision 91)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import LabelUseOut, LabelUseRequest
from src.modules.production.services.closing import lock_pending, reference_of


async def read_label(
    session: AsyncSession,
    ctx: SecurityContext,
    order_id: uuid.UUID,
    payload: LabelUseRequest,
    *,
    device_id: uuid.UUID | None = None,
    commit: bool = True,
) -> LabelUseOut:
    """The label leaves now, with the reference of the order. Any semi-prepared item: the kitchen may
    replace what the recipe says. The order is locked: a closing waits, or this is refused."""
    order = await lock_pending(session, ctx, order_id)
    out = await inventory_public.use_label(session, ctx, payload, reference=reference_of(order), device_id=device_id)
    if commit:  # the batch of the device commits once (Operational 09)
        await session.commit()
    return out
