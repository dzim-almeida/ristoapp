"""The sales when the unit of an item changes (Sales 22): an item sold at the register is sold in units, so
the change waits for the person to undo the link. Undoing it here would leave the next import with a
product that points to nothing (D1).

Reached only through `register_replacement_handler` (main.py): the inventory never imports this module."""

import hashlib
import json
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    InventoryContractError,
    NewItem,
    ReplacedItem,
    ReplacementBlock,
    ReplacementChoices,
    ReplacementPlan,
    UnitConversion,
)
from src.modules.sales.database import repository

_NAMES_SHOWN = 3


def _names(names: list[str]) -> str:
    more = len(names) - _NAMES_SHOWN
    return ", ".join(names[:_NAMES_SHOWN]) + (f" e mais {more}" if more > 0 else "")


class SalesReplacement:
    name = "sales"

    async def plan(
        self, session: AsyncSession, ctx: SecurityContext, item: ReplacedItem, conversion: UnitConversion
    ) -> ReplacementPlan:
        links = await repository.links_of_item(session, company_id=ctx.company_id, item_id=item.id)
        blocks = ()
        if links:
            sold_as = _names([link.product_name for link in links])
            message = f"Este insumo é vendido no caixa como {sold_as}. Desfaça essa ligação em Vendas antes de trocar a unidade."
            blocks = (ReplacementBlock(code="ITEM_LINKED_TO_REGISTER", message=message),)
        parts = [str(link.id) for link in links]
        return ReplacementPlan(blocks=blocks, fingerprint=hashlib.sha256(json.dumps(parts).encode()).hexdigest())

    async def apply(
        self,
        session: AsyncSession,
        ctx: SecurityContext,
        item: ReplacedItem,
        new_item: NewItem,
        conversion: UnitConversion,
        choices: ReplacementChoices,
    ) -> None:
        """Nothing to write. A link here means that someone wrote one without holding the references."""
        if await self._linked(session, ctx, item.id):
            raise InventoryContractError("a product of the register points to the item being replaced")

    async def _linked(self, session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> bool:
        return bool(await repository.links_of_item(session, company_id=ctx.company_id, item_id=item_id))


sales_replacement = SalesReplacement()
