"""The only door through which the rest of the inventory (items, movements, ledger) uses suppliers
(Inventory 52 §6.7, purchasing decision 7).

A test in tests/test_architecture.py keeps every other file of the module away from the supplier files."""

import uuid
from collections.abc import Collection, Sequence
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.conversion import UnitConversion
from src.modules.inventory.database import supplier_repository
from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.inventory.database.supplier_repository import ItemLinkRow
from src.modules.inventory.database.supplier_model import Supplier, SupplierItem, SupplierPriceSource
from src.modules.inventory.schemas.items import NewItemSupplierRequest

__all__ = [
    "check_entry_supplier",
    "converted_price",
    "copy_item_links",
    "ItemLinkRow",
    "record_entry_price",
    "item_supplier_links",
    "revert_entry_price",
    "lock_new_item_suppliers",
    "stage_new_item_links",
    "LockedSuppliers",
    "supplier_names",
    "supplier_summaries",
    "suppliers_of_item",
]


async def check_entry_supplier(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, supplier_id: uuid.UUID
) -> SupplierItem:
    """The supplier of an Entrada (I-03): of the company (404 SUPPLIER_NOT_FOUND, field supplier_id), active
    (409 SUPPLIER_INACTIVE) and linked to the item (422 SUPPLIER_NOT_LINKED). Locks the supplier FOR SHARE
    (an inactivation waits for the Entrada) and the link FOR NO KEY UPDATE with populate_existing. The
    caller locked the item (order item -> supplier -> link, Inventory 53 §6.2.5)."""
    supplier = await supplier_repository.get_supplier(
        session, company_id=ctx.company_id, supplier_id=supplier_id, share=True
    )
    if supplier is None:
        raise errors.supplier_not_found_for_entry()
    if not supplier.is_active:
        raise errors.supplier_inactive("supplier_id")
    link = await supplier_repository.get_link(
        session, company_id=ctx.company_id, supplier_id=supplier_id, item_id=item_id, lock=True
    )
    if link is None:
        raise errors.supplier_not_linked()
    return link


async def record_entry_price(
    session: AsyncSession, ctx: SecurityContext, link: SupplierItem, movement: StockMovement
) -> None:
    """I-04: the price of the link becomes movement.unit_cost (source entry, movement id), with history.
    The same value writes nothing (supplier_items.apply_price)."""
    from src.modules.inventory.services import supplier_items

    if movement.unit_cost is not None:
        supplier_items.apply_price(
            session,
            ctx,
            link,
            movement.unit_cost,
            source=SupplierPriceSource.ENTRY,
            movement_id=movement.id,
            take_ownership=True,
        )


async def revert_entry_price(
    session: AsyncSession, ctx: SecurityContext, original: StockMovement, reversal: StockMovement
) -> None:
    """Q2, recommendation A: when the current price of the link came from `original` (price_movement_id),
    it goes back to the price before it in the history of the pair (None if there was none), source
    reversal, movement id of the reversal. Unlinked pair, or a price set later: nothing changes. The caller
    locked the item."""
    from src.modules.inventory.services import supplier_items

    if original.supplier_id is None:
        return
    link = await supplier_repository.get_link(
        session, company_id=ctx.company_id, supplier_id=original.supplier_id, item_id=original.item_id, lock=True
    )
    if link is None or link.price_movement_id != original.id:
        return
    previous = await supplier_repository.price_before(
        session,
        company_id=ctx.company_id,
        supplier_id=original.supplier_id,
        item_id=original.item_id,
        movement_id=original.id,
    )
    supplier_items.apply_price(
        session, ctx, link, previous, source=SupplierPriceSource.REVERSAL, movement_id=reversal.id
    )


async def supplier_names(
    session: AsyncSession, ctx: SecurityContext, supplier_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, str]:
    return await supplier_repository.supplier_names(
        session, company_id=ctx.company_id, supplier_ids=list(supplier_ids)
    )


async def item_supplier_links(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> list[supplier_repository.ItemLinkRow]:
    """Inventory 55: the links of the items, one query, reads only."""
    return await supplier_repository.links_of_items(session, company_id=ctx.company_id, item_ids=item_ids)


async def suppliers_of_item(session: AsyncSession, ctx: TenantContext, item_id: uuid.UUID) -> list[ItemLinkRow]:
    """Inventory 63: who supplies the item, by name, with the price per base unit. Reads only."""
    rows = await supplier_repository.links_of_items(session, company_id=ctx.company_id, item_ids=[item_id])
    return [row for row in rows if row.supplier_id is not None]


def converted_price(price: Decimal | None, conversion: UnitConversion) -> Decimal | None:
    """The price per new base unit, as copy_item_links writes it."""
    from src.modules.inventory.services import supplier_items

    return supplier_items.converted_price(price, conversion) if price is not None else None


async def copy_item_links(
    session: AsyncSession,
    ctx: SecurityContext,
    old_item_id: uuid.UUID,
    new_item_id: uuid.UUID,
    conversion: UnitConversion,
) -> None:
    """Inventory 62: the suppliers of an item whose unit changed, linked to the new one with the price per
    new unit. The old links stay. No commit."""
    # Imported here: services/items.py imports this file, and supplier_items imports services/items.py
    from src.modules.inventory.services import supplier_items

    await supplier_items.copy_links_to_new_item(session, ctx, old_item_id, new_item_id, conversion)


async def supplier_summaries(
    session: AsyncSession, ctx: TenantContext, supplier_ids: Collection[uuid.UUID]
) -> list[supplier_repository.SupplierSummaryRow]:
    """Inventory 55: name, situation and primary vendor of the suppliers, one query, reads only."""
    return await supplier_repository.summaries_of_suppliers(
        session, company_id=ctx.company_id, supplier_ids=supplier_ids
    )


# What lock_new_item_suppliers hands to stage_new_item_links: opaque to the callers
LockedSuppliers = dict[uuid.UUID, Supplier]


async def lock_new_item_suppliers(
    session: AsyncSession, ctx: SecurityContext, suppliers: Sequence[NewItemSupplierRequest]
) -> LockedSuppliers:
    """Inventory 58: before the item is written, the suppliers of its registration are locked and checked."""
    from src.modules.inventory.services import supplier_items  # as copy_item_links: avoids the import cycle

    return await supplier_items.lock_suppliers_of_new_item(session, ctx, suppliers)


async def stage_new_item_links(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    suppliers: Sequence[NewItemSupplierRequest],
    locked: LockedSuppliers,
) -> None:
    """Inventory 58: the links of the item being registered, in its transaction. The caller commits."""
    from src.modules.inventory.services import supplier_items

    await supplier_items.stage_links_of_new_item(session, ctx, item, suppliers, locked)
