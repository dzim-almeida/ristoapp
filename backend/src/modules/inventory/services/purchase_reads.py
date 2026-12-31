"""What the purchasing module reads of the inventory (Inventory 55, purchasing decisions 4, 7, 10, 11 and 19):
the suppliers linked to each item, the last purchase of each item and the summary of each supplier. And
what the dashboard reads of the purchases (Inventory 67 and 72): the totals by item and supplier, the last
purchase from each supplier before a moment, and the two latest of each item.

Reads only: no lock, no commit. The rules (which supplier to suggest, which price to use) are the
caller's; the inventory only reads. Suppliers are read through the bridge (Inventory 52 §6.7)."""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.database import repository
from src.modules.inventory.services import supplier_bridge
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.count_reads import checked_breaks
from src.modules.inventory.services.replacement import get_item_lineage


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


@dataclass(frozen=True, slots=True)
class PurchaseTotal:
    """The Entradas of an item from one supplier inside one segment between breaks."""

    segment: int  # date of the fact in (breaks[segment - 1], breaks[segment]]; 0 = up to the first break
    item_id: uuid.UUID  # the newest item of the family
    supplier_id: uuid.UUID | None  # None: without a supplier
    received_value: Decimal  # R$, reversals dated in the segment included; may be negative
    priced_value: Decimal  # R$ of the Entradas never reversed
    priced_quantity: Decimal  # their quantity, in the base unit of item_id
    purchases: int  # how many they are (Inventory 72)


@dataclass(frozen=True, slots=True)
class SupplierLastPurchase:
    """The latest Entrada of an item from one supplier, by the date of the fact, never reversed."""

    item_id: uuid.UUID  # the newest item of the family
    supplier_id: uuid.UUID | None  # None: without a supplier
    unit_cost: Decimal  # R$ per base unit of item_id, 8 places
    quantity_base: Decimal
    received_at: datetime  # date of the fact
    entry_number: int  # breaks a tie of dates


@dataclass(frozen=True, slots=True)
class RecentPurchase:
    """An Entrada never reversed of an item, from any supplier (Inventory 72)."""

    item_id: uuid.UUID  # the newest item of the family
    unit_cost: Decimal  # R$ per base unit of item_id, 8 places
    quantity_base: Decimal
    received_at: datetime  # date of the fact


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
    with a supplier. Items never bought, and other companies' ids, are absent. Two queries, and three
    more when an item never bought may have replaced another one."""
    found = await _own_last_purchases(session, ctx, item_ids)
    missing = [item_id for item_id in item_ids if item_id not in found]
    if not missing or not (lineage := await get_item_lineage(session, ctx)):
        return found
    # An item never bought takes the last purchase of the one it replaced (Inventory 62 §6.7)
    ancestors = {item_id: lineage.older(item_id) for item_id in missing}
    older = await _own_last_purchases(session, ctx, {each for ids in ancestors.values() for each in ids})
    for item_id, ids in ancestors.items():
        source = next((older[each] for each in ids if each in older), None)
        if source is None:
            continue
        conversion = lineage.conversion(source.item_id, item_id)
        assert conversion is not None  # two items of one chain
        found[item_id] = replace(
            source,
            item_id=item_id,
            unit_cost=conversion.unit_cost(source.unit_cost),
            quantity_base=conversion.quantity_above_zero(source.quantity_base),
        )
    return found


async def _own_last_purchases(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, LastPurchase]:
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


async def get_purchase_totals(
    session: AsyncSession, ctx: TenantContext, *, breaks: Sequence[datetime]
) -> list[PurchaseTotal]:
    """What was bought of each item from each supplier, by segment, with the segments of
    get_cycle_ledger_totals (Inventory 67 §6.1): received_value adds up to its purchase type. Manual
    Entradas and the ones of a Pedido. Two queries, whatever the items; no lock."""
    rows = await repository.purchase_totals(session, company_id=ctx.company_id, breaks=checked_breaks(breaks))
    lineage = await get_item_lineage(session, ctx)
    totals: dict[tuple[int, uuid.UUID, uuid.UUID | None], PurchaseTotal] = {}
    for row in rows:
        newest = lineage.newest(row.item_id)
        conversion = lineage.conversion(row.item_id, newest)
        quantity = row.priced_quantity
        if conversion is not None and quantity > 0:  # summed in the old unit, converted once
            quantity = conversion.quantity_above_zero(quantity)
        key = (row.segment, newest, row.supplier_id)
        before = totals.get(key)
        totals[key] = PurchaseTotal(
            segment=row.segment,
            item_id=newest,
            supplier_id=row.supplier_id,
            received_value=row.received_value + (before.received_value if before else 0),
            priced_value=row.priced_value + (before.priced_value if before else 0),
            priced_quantity=quantity + (before.priced_quantity if before else 0),
            purchases=row.purchases + (before.purchases if before else 0),
        )
    return list(totals.values())


async def get_supplier_last_purchases(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID], *, until: datetime
) -> list[SupplierLastPurchase]:
    """The latest Entrada of each item from each supplier, and the one without a supplier, with the date of
    the fact up to `until` (Inventory 67 §6.2). Unlike get_last_purchases, the date decides, not the order
    of the ledger. An item that changed its unit comes as the newest of its family, whichever was asked.
    Items never bought, and other companies' ids, are absent. Two queries; no lock."""
    if until.tzinfo is None:
        raise InventoryContractError("the moment of the last purchases needs a time zone")
    if not item_ids:
        return []
    lineage = await get_item_lineage(session, ctx)
    family = {member for item_id in item_ids for member in lineage.family(item_id)}
    rows = await repository.supplier_last_purchases(session, company_id=ctx.company_id, item_ids=family, until=until)
    latest: dict[tuple[uuid.UUID, uuid.UUID | None], repository.SupplierLastPurchaseRow] = {}
    for row in sorted(rows, key=lambda row: (row.received_at, row.entry_number)):
        latest[lineage.newest(row.item_id), row.supplier_id] = row  # by date: the latest stays
    found = []
    for (item_id, supplier_id), row in latest.items():
        conversion = lineage.conversion(row.item_id, item_id)
        found.append(
            SupplierLastPurchase(
                item_id=item_id,
                supplier_id=supplier_id,
                unit_cost=conversion.unit_cost(row.unit_cost) if conversion else row.unit_cost,
                quantity_base=conversion.quantity_above_zero(row.quantity) if conversion else row.quantity,
                received_at=row.received_at,
                entry_number=row.entry_number,
            )
        )
    return found


async def get_recent_purchases(
    session: AsyncSession, ctx: TenantContext
) -> dict[uuid.UUID, tuple[RecentPurchase, ...]]:
    """The two latest Entradas never reversed of each item ever bought, the latest first, by the date of the
    fact (Inventory 72): the price of now and the one before it. An item that changed its unit comes as the
    newest of its family. Two queries, whatever the items; no lock."""
    rows = await repository.recent_purchases(session, company_id=ctx.company_id, per_item=2)
    lineage = await get_item_lineage(session, ctx)
    found: dict[uuid.UUID, list[RecentPurchase]] = {}
    for row in sorted(rows, key=lambda row: (row.received_at, row.entry_number), reverse=True):
        newest = lineage.newest(row.item_id)
        purchases = found.setdefault(newest, [])
        if len(purchases) == 2:
            continue
        conversion = lineage.conversion(row.item_id, newest)
        purchases.append(
            RecentPurchase(
                item_id=newest,
                unit_cost=conversion.unit_cost(row.unit_cost) if conversion else row.unit_cost,
                quantity_base=conversion.quantity_above_zero(row.quantity) if conversion else row.quantity,
                received_at=row.received_at,
            )
        )
    return {item_id: tuple(purchases) for item_id, purchases in found.items()}
