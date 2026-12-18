"""The only door through which the rest of the inventory (items, movements, ledger) uses suppliers
(Inventory 52 §6.7, purchasing decision 7). Inventory 54 adds the functions of the Entrada.

A test in tests/test_architecture.py keeps every other file of the module away from the supplier files."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext

__all__ = ["clear_item_prices"]


async def clear_item_prices(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> None:
    """The base unit of the item changed (Inventory 04): a price per gram means nothing per milliliter.
    Every link with a price goes to None, source base_unit_change, with history. The caller locked the
    item and commits."""
    # Imported here: services/items.py imports this file, and supplier_items imports services/items.py
    from src.modules.inventory.services import supplier_items

    await supplier_items.clear_prices_of_item(session, ctx, item_id)
