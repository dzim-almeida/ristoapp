"""The only way a line enters the stock ledger (Transactions 01). The caller has locked the
item (lock_item, decision 20) or has just inserted it in this transaction."""

import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement


async def append(
    session: AsyncSession, ctx: SecurityContext, movement: StockMovement, *, device_id: uuid.UUID | None = None
) -> StockMovement:
    """Fills company, author, author name, device and balance after, then inserts the line. The
    CHECK balance_after >= 0 is the last defence: the friendly refusal is the use case's.

    device_id: the operational device that wrote the line (Transactions 15; operational decision
    30), as text and without a foreign key between modules. None from the web app."""
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=movement.item_id)
    balance = latest.balance_after if latest else Decimal(0)
    movement.company_id = ctx.company_id
    movement.created_by = ctx.user_id
    movement.actor_name = ctx.name
    movement.device_id = str(device_id) if device_id else None
    movement.balance_after = balance + movement.quantity
    return await repository.add_movement(session, movement)
