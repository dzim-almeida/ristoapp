"""The pending orders when the unit of an item changes (Production 26): their copy of the recipe passes to the
new item, with the quantity through the exact ratio (D1). Registered in the inventory by main.py."""

import hashlib
import json

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    NewItem,
    ReplacedItem,
    ReplacementChoices,
    ReplacementPlan,
    UnitConversion,
)
from src.modules.production.database import repository


class ProductionReplacement:
    name = "production"

    async def plan(
        self, session: AsyncSession, ctx: SecurityContext, item: ReplacedItem, conversion: UnitConversion
    ) -> ReplacementPlan:
        rows = await repository.pending_items_of(session, company_id=ctx.company_id, item_id=item.id)
        parts = [[str(order.id), str(row.required_base)] for row, order in rows]
        return ReplacementPlan(
            moved={"production_orders": len(rows)},
            fingerprint=hashlib.sha256(json.dumps(parts).encode()).hexdigest(),
        )

    async def apply(
        self,
        session: AsyncSession,
        ctx: SecurityContext,
        item: ReplacedItem,
        new_item: NewItem,
        conversion: UnitConversion,
        choices: ReplacementChoices,
    ) -> None:
        """What the person corrected in a recipe is not for the orders already open: they copied the recipe
        when they opened (production decision 12)."""
        for row, _ in await repository.pending_items_of(
            session, company_id=ctx.company_id, item_id=item.id, for_update=True
        ):
            row.item_id = new_item.id
            row.required_base = conversion.quantity_above_zero(row.required_base)
        await session.flush()


production_replacement = ProductionReplacement()
