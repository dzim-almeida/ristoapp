"""Manual average cost adjustment (Inventory 60; ADR-004). A ledger line with quantity zero whose value is
the difference of the stock value, so the ledger keeps summing to the stock value (ADR-001)."""

import logging
import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import UNIT_COST_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import MovementType, StockMovement
from src.modules.inventory.schemas.items import BaseUnit, CostAdjustmentRequest, ItemCookOut, ItemOut, Unit
from src.modules.inventory.services import ledger
from src.modules.inventory.services.items import get_item_out, lock_item, refuse_semi_prepared
from src.modules.inventory.units import factor_to_base, is_compatible
from src.modules.inventory.valuation import round_half_up, stock_value

logger = logging.getLogger(__name__)


async def adjust_cost(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, payload: CostAdjustmentRequest
) -> ItemOut | ItemCookOut:
    """The new cost holds from here on: the next purchase weighs from it, past outgoing lines keep
    theirs (decision 6). Without stock the line is worth zero and only sets the cost (decision 7)."""
    item = await lock_item(session, ctx, item_id)  # 404 ITEM_NOT_FOUND; before any read (decision 20)
    refuse_semi_prepared(item)  # its cost comes from the production (decision 8)
    if not item.is_active:
        raise errors.item_inactive()
    unit = payload.unit or Unit(item.unit)
    if not is_compatible(unit, BaseUnit(item.base_unit)):
        raise errors.unit_not_allowed("unit")
    factor = factor_to_base(unit)
    new = round_half_up(payload.unit_cost / factor, UNIT_COST_PLACES)
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    balance = latest.balance_after if latest else Decimal(0)
    average = latest.average_cost_after if latest else None
    if new != average:
        movement = StockMovement(
            item_id=item.id,
            movement_type=MovementType.COST_ADJUSTMENT,
            input_quantity=Decimal(0),
            input_unit=unit,
            applied_factor=factor,
            quantity=Decimal(0),
            total_value=stock_value(balance, new) - stock_value(balance, average),
            unit_cost=new,
            average_cost_after=new,
            reason=payload.reason,
        )
        await ledger.append(session, ctx, movement)
        await session.commit()
        # No values in R$ nor the typed reason in the log
        logger.info(
            "inventory_item_cost_adjusted",
            extra={
                "company_id": str(ctx.company_id),
                "item_id": str(item.id),
                "movement_id": str(movement.id),
                "actor_id": str(ctx.user_id),
            },
        )
    else:
        await session.commit()  # releases the lock; nothing was written
    return await get_item_out(session, ctx, item.id)  # writers only: always an ItemOut
