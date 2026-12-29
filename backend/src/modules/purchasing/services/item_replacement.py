"""The purchases when the unit of an item changes (Purchasing 20): the lines still to be received and the
purchase lists pass to the new item. What was received or cancelled stays as it was. Registered in the
inventory by main.py."""

import hashlib
import json
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    NewItem,
    ReplacedItem,
    ReplacementChoices,
    ReplacementPlan,
    UnitConversion,
    to_display,
)
from src.modules.purchasing.database import repository


class PurchasingReplacement:
    name = "purchasing"

    async def plan(
        self, session: AsyncSession, ctx: SecurityContext, item: ReplacedItem, conversion: UnitConversion
    ) -> ReplacementPlan:
        lines = await repository.open_lines_of_item(session, company_id=ctx.company_id, item_id=item.id)
        lists = await repository.list_items_of_item(session, company_id=ctx.company_id, item_id=item.id)
        parts = [[str(document.id), document.updated_at.isoformat()] for _, document in [*lines, *lists]]
        return ReplacementPlan(
            moved={"purchases": len(lines), "purchase_lists": len(lists)},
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
        now = datetime.now(UTC)
        for line, purchase in await repository.open_lines_of_item(
            session, company_id=ctx.company_id, item_id=item.id, lock=True
        ):
            line.item_id, line.item_name, line.item_sku = new_item.id, new_item.name, new_item.sku
            line.unit, line.base_unit = new_item.unit, new_item.base_unit
            # The package belongs to the old item: "2 caixas" becomes the quantity it holds (D1)
            line.package_id = line.package_name = line.package_factor = None
            line.quantity_base = conversion.quantity_above_zero(line.quantity_base)
            line.input_unit, line.quantity = new_item.unit, to_display(line.quantity_base, new_item.unit)
            if line.reference_price is not None:
                line.reference_price = conversion.unit_cost(line.reference_price)
            purchase.updated_at = now  # whoever has it open is told that it changed
        for row, purchase_list in await repository.list_items_of_item(
            session, company_id=ctx.company_id, item_id=item.id, lock=True
        ):
            row.item_id = new_item.id
            purchase_list.updated_at = now
        await session.flush()


purchasing_replacement = PurchasingReplacement()
