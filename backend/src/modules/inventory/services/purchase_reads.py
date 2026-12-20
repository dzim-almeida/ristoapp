"""What the purchasing module reads of the inventory (Inventory 55, purchasing decisions 4, 7, 10, 11 and 19):
the suppliers linked to each item, the last purchase of each item and the summary of each supplier.

Reads only: no lock, no commit. The rules (which supplier to suggest, which price to use) are the
purchasing's; the inventory only reads. Suppliers are read through the bridge (Inventory 52 §6.7)."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.database import repository
from src.modules.inventory.services import supplier_bridge


@dataclass(frozen=True, slots=True)
class ItemSupplierLink:
    """A supplier linked to an item (Inventory 53), as the purchase reads it."""

    item_id: uuid.UUID
    supplier_id: uuid.UUID
    supplier_name: str
    supplier_is_active: bool
    price: Decimal | None  # R$ per base unit, 8 places; None without a price
    price_updated_at: datetime | None


@dataclass(frozen=True, slots=True)
class LastPurchase:
    """The latest Entrada of an item that was not reversed, by ledger order (Inventory 54 D3)."""

    item_id: uuid.UUID
    unit_cost: Decimal  # R$ per base unit, 8 places, of the latest Entrada
    received_at: datetime  # its date of the fact
    quantity_base: Decimal  # its quantity, in base units (positive on an Entrada; Revision 3)
    supplier_id: uuid.UUID | None  # supplier of the latest Entrada that had one (may be an older line)


@dataclass(frozen=True, slots=True)
class SupplierSummary:
    """What a Pedido shows under the supplier name."""

    supplier_id: uuid.UUID
    name: str
    is_active: bool
    primary_vendor_name: str | None  # None without vendors
    primary_vendor_phone: str | None  # digits only, as VendorOut (Inventory 52)


async def get_item_supplier_links(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[ItemSupplierLink]]:
    """Links of each item (at most 20, Inventory 53 D10), by supplier name. Items of the company without
    links map to []; ids of other companies are absent. One query. Reads only."""
    result: dict[uuid.UUID, list[ItemSupplierLink]] = {}
    for row in await supplier_bridge.item_supplier_links(session, ctx, item_ids):
        links = result.setdefault(row.item_id, [])
        if row.supplier_id is not None:
            links.append(
                ItemSupplierLink(
                    item_id=row.item_id,
                    supplier_id=row.supplier_id,
                    supplier_name=row.supplier_name,
                    supplier_is_active=row.supplier_is_active,
                    price=row.price,
                    price_updated_at=row.price_updated_at,
                )
            )
    return result


async def get_last_purchases(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, LastPurchase]:
    """For each item with an Entrada not reversed: the latest one and the supplier of the latest one
    with a supplier. Items never bought, and other companies' ids, are absent. At most two queries."""
    rows = await repository.last_purchases(session, company_id=ctx.company_id, item_ids=item_ids)
    return {
        row.item_id: LastPurchase(
            item_id=row.item_id,
            unit_cost=row.unit_cost,
            received_at=row.received_at,
            quantity_base=row.quantity,
            supplier_id=row.supplier_id,
        )
        for row in rows
    }


async def get_supplier_summaries(
    session: AsyncSession, ctx: TenantContext, supplier_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, SupplierSummary]:
    """Name, situation and primary vendor of each supplier. Ids of other companies are absent. One query
    (suppliers joined to the primary vendor by the partial unique index of Inventory 52). Reads only."""
    return {
        row.supplier_id: SupplierSummary(
            supplier_id=row.supplier_id,
            name=row.name,
            is_active=row.is_active,
            primary_vendor_name=row.primary_vendor_name,
            primary_vendor_phone=row.primary_vendor_phone,
        )
        for row in await supplier_bridge.supplier_summaries(session, ctx, supplier_ids)
    }
