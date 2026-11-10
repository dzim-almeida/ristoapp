"""Shelf lives copied by the production orders (Production 07; production decisions 55 and 57)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.production.database import repository
from src.modules.production.database.model import ProductionOrder, ProductionOrderShelfLife
from src.modules.recipes.public import ProductionShelfLife


def copies(order: ProductionOrder, shelf_lives: list[ProductionShelfLife], *, at_completion: bool) -> list[ProductionOrderShelfLife]:
    return [
        ProductionOrderShelfLife(
            company_id=order.company_id,
            order_id=order.id,
            position=position,
            conservation_mode_id=line.conservation_mode_id,
            conservation_mode_name=line.name,
            temperature_range=line.temperature_range,
            shelf_life_hours=line.hours,
            copied_at_completion=at_completion,
        )
        for position, line in enumerate(shelf_lives)
    ]


async def conservation_mode_usage(
    session: AsyncSession, ctx: SecurityContext, mode_id: uuid.UUID, proposed_max_hours: int | None
) -> inventory_public.ConservationModeUsage:
    """Orders that copied or chose the mode keep it: it cannot be deleted (decision 93 A). They
    are not recipes: no count, and a lower ceiling does not concern them (decision 55)."""
    used = await repository.mode_used_by_orders(session, company_id=ctx.company_id, mode_id=mode_id)
    return inventory_public.ConservationModeUsage(in_use=used)
