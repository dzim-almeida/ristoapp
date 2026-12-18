"""Queries and writes of suppliers and vendors (Inventory 52 §6.3). Every function filters by
company_id and none of them commits: the transaction belongs to the use case."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import and_, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.modules.inventory.constants import SUPPLIERS_PER_ITEM_MAX
from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.schemas.items import ItemKind
from src.modules.inventory.database.repository import CATEGORY_LABEL, _with_category_and_group, escape_like
from src.modules.inventory.database.supplier_model import (
    Supplier,
    SupplierItem,
    SupplierPriceHistory,
    SupplierVendor,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.suppliers import SupplierStatusFilter


@dataclass(frozen=True)
class SupplierListRow:
    supplier: Supplier
    primary_vendor: SupplierVendor | None
    vendor_count: int
    item_count: int


async def get_supplier(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, lock: bool = False, share: bool = False
) -> Supplier | None:
    """With the vendors (selectinload). lock: FOR NO KEY UPDATE of the supplier row only (§6.2.7).
    populate_existing: a row read before the lock, or before a commit, must not come back stale."""
    stmt = (
        select(Supplier)
        .where(Supplier.company_id == company_id, Supplier.id == supplier_id)
        .options(selectinload(Supplier.vendors))
        .execution_options(populate_existing=True)
    )
    if lock:
        stmt = stmt.with_for_update(of=Supplier, key_share=True)
    elif share:
        # Reads the situation without blocking other readers (a link read; Inventory 53 §6.2.5)
        stmt = stmt.with_for_update(of=Supplier, read=True)
    return await session.scalar(stmt)


async def find_supplier_by_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> Supplier | None:
    stmt = select(Supplier).where(Supplier.company_id == company_id, Supplier.normalized_name == normalized_name)
    return await session.scalar(stmt)


async def count_items_by_supplier(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Linked items per supplier, active and inactive (Inventory 53)."""
    if not supplier_ids:
        return {}
    stmt = (
        select(SupplierItem.supplier_id, func.count())
        .where(SupplierItem.company_id == company_id, SupplierItem.supplier_id.in_(supplier_ids))
        .group_by(SupplierItem.supplier_id)
    )
    return {supplier_id: count for supplier_id, count in (await session.execute(stmt)).tuples().all()}


async def list_suppliers(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    status: SupplierStatusFilter | None,
    offset: int,
    limit: int,
) -> tuple[list[SupplierListRow], int]:
    """One page plus the total, in a fixed number of queries (never one per row)."""
    stmt = select(Supplier).where(Supplier.company_id == company_id)
    if search:
        pattern = f"%{escape_like(normalize_name(search))}%"
        vendor_matches = exists().where(
            SupplierVendor.supplier_id == Supplier.id,
            SupplierVendor.company_id == company_id,
            SupplierVendor.normalized_name.ilike(pattern, escape="\\"),
        )
        stmt = stmt.where(Supplier.normalized_name.ilike(pattern, escape="\\") | vendor_matches)
    if status is not None:
        stmt = stmt.where(Supplier.is_active.is_(status is SupplierStatusFilter.ACTIVE))

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(Supplier.normalized_name, Supplier.id).limit(limit).offset(offset)
    suppliers = list(await session.scalars(page))
    if not suppliers:
        return [], total

    ids = [supplier.id for supplier in suppliers]
    vendors = await session.scalars(
        select(SupplierVendor).where(SupplierVendor.company_id == company_id, SupplierVendor.supplier_id.in_(ids))
    )
    by_supplier: dict[uuid.UUID, list[SupplierVendor]] = {}
    for vendor in vendors:
        by_supplier.setdefault(vendor.supplier_id, []).append(vendor)
    counts = await count_items_by_supplier(session, company_id=company_id, supplier_ids=ids)
    rows = [
        SupplierListRow(
            supplier=supplier,
            primary_vendor=next((v for v in by_supplier.get(supplier.id, []) if v.is_primary), None),
            vendor_count=len(by_supplier.get(supplier.id, [])),
            item_count=counts.get(supplier.id, 0),
        )
        for supplier in suppliers
    ]
    return rows, total


# Vendors come with get_supplier (selectinload): the single save matches them by id in memory
async def clear_primary(session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID) -> None:
    """UPDATE ... SET is_primary = false for the supplier's primary vendor (the loaded objects follow)."""
    await session.execute(
        update(SupplierVendor)
        .where(
            SupplierVendor.company_id == company_id,
            SupplierVendor.supplier_id == supplier_id,
            SupplierVendor.is_primary.is_(True),
        )
        .values(is_primary=False)
        .execution_options(synchronize_session="fetch")
    )


async def add_supplier(session: AsyncSession, supplier: Supplier) -> Supplier:
    session.add(supplier)
    await session.flush()
    return supplier


async def add_vendor(session: AsyncSession, vendor: SupplierVendor) -> SupplierVendor:
    session.add(vendor)
    await session.flush()
    return vendor


async def delete_vendor(session: AsyncSession, vendor: SupplierVendor) -> None:
    await session.delete(vendor)
    await session.flush()


# --- links, prices and history (Inventory 53 §6.3) ---------------------------------------------


@dataclass(frozen=True)
class SupplierItemRow:
    link: SupplierItem
    item: InventoryItem
    category_name: str  # the group's when the item has no category


@dataclass(frozen=True)
class ItemSupplierRow:
    link: SupplierItem
    supplier: Supplier
    primary_vendor_name: str | None


@dataclass(frozen=True)
class ItemOptionRow:
    item: InventoryItem
    category_name: str
    is_linked: bool
    link_count: int


async def get_link(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, item_id: uuid.UUID, lock: bool = False
) -> SupplierItem | None:
    """lock: FOR NO KEY UPDATE with populate_existing, after the item and the supplier (§6.2.5)."""
    stmt = select(SupplierItem).where(
        SupplierItem.company_id == company_id, SupplierItem.supplier_id == supplier_id, SupplierItem.item_id == item_id
    )
    if lock:
        stmt = stmt.with_for_update(of=SupplierItem, key_share=True).execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def count_item_links(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> int:
    stmt = select(func.count()).select_from(SupplierItem).where(
        SupplierItem.company_id == company_id, SupplierItem.item_id == item_id
    )
    return await session.scalar(stmt) or 0


async def priced_links_of_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[SupplierItem]:
    """Links of an item that have a price, locked FOR NO KEY UPDATE (the caller locked the item)."""
    stmt = (
        select(SupplierItem)
        .where(
            SupplierItem.company_id == company_id, SupplierItem.item_id == item_id, SupplierItem.price.is_not(None)
        )
        .order_by(SupplierItem.supplier_id)
        .with_for_update(of=SupplierItem, key_share=True)
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))


async def list_supplier_items(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, offset: int, limit: int
) -> tuple[list[SupplierItemRow], int]:
    """Links of one supplier with the item and its category label, in a fixed number of queries."""
    base = (
        select(SupplierItem)
        .where(SupplierItem.company_id == company_id, SupplierItem.supplier_id == supplier_id)
        .subquery()
    )
    total = await session.scalar(select(func.count()).select_from(base)) or 0
    stmt = (
        _with_category_and_group(
            select(SupplierItem, InventoryItem, CATEGORY_LABEL).join(
                InventoryItem, and_(InventoryItem.id == SupplierItem.item_id, InventoryItem.company_id == company_id)
            ),
            company_id,
        )
        .where(SupplierItem.company_id == company_id, SupplierItem.supplier_id == supplier_id)
        .order_by(InventoryItem.normalized_name, InventoryItem.id)
        .limit(limit)
        .offset(offset)
    )
    rows = (await session.execute(stmt)).tuples().all()
    return [SupplierItemRow(*row) for row in rows], total


async def get_supplier_item_row(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, item_id: uuid.UUID
) -> SupplierItemRow | None:
    stmt = (
        _with_category_and_group(
            select(SupplierItem, InventoryItem, CATEGORY_LABEL).join(
                InventoryItem, and_(InventoryItem.id == SupplierItem.item_id, InventoryItem.company_id == company_id)
            ),
            company_id,
        )
        .where(
            SupplierItem.company_id == company_id,
            SupplierItem.supplier_id == supplier_id,
            SupplierItem.item_id == item_id,
        )
        .execution_options(populate_existing=True)
    )
    row = (await session.execute(stmt)).tuples().first()
    return SupplierItemRow(*row) if row else None


async def list_item_suppliers(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[ItemSupplierRow]:
    """Links of one item with the supplier and its primary vendor name; active suppliers first."""
    primary_name = (
        select(SupplierVendor.name)
        .where(
            SupplierVendor.supplier_id == Supplier.id,
            SupplierVendor.company_id == company_id,
            SupplierVendor.is_primary.is_(True),
        )
        .correlate(Supplier)
        .scalar_subquery()
    )
    stmt = (
        select(SupplierItem, Supplier, primary_name)
        .join(Supplier, and_(Supplier.id == SupplierItem.supplier_id, Supplier.company_id == company_id))
        .where(SupplierItem.company_id == company_id, SupplierItem.item_id == item_id)
        .order_by(Supplier.is_active.desc(), Supplier.normalized_name, Supplier.id)
        .execution_options(populate_existing=True)
    )
    return [ItemSupplierRow(*row) for row in (await session.execute(stmt)).tuples().all()]


async def list_item_options(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, normalized_search: str, sku_search: str
) -> list[ItemOptionRow]:
    """Raw active items whose name or SKU contains the search; the first 20 by name (Revision 1)."""
    linked_here = (
        exists().where(SupplierItem.item_id == InventoryItem.id, SupplierItem.supplier_id == supplier_id)
    )
    links = (
        select(func.count())
        .select_from(SupplierItem)
        .where(SupplierItem.item_id == InventoryItem.id, SupplierItem.company_id == company_id)
        .correlate(InventoryItem)
        .scalar_subquery()
    )
    name_pattern = f"%{escape_like(normalized_search)}%"
    sku_pattern = f"%{escape_like(sku_search)}%"
    stmt = (
        _with_category_and_group(select(InventoryItem, CATEGORY_LABEL, linked_here, links), company_id)
        .where(
            InventoryItem.company_id == company_id,
            InventoryItem.kind == ItemKind.RAW,
            InventoryItem.is_active.is_(True),
            InventoryItem.normalized_name.ilike(name_pattern, escape="\\")
            | InventoryItem.normalized_sku.ilike(sku_pattern, escape="\\"),
        )
        .order_by(InventoryItem.normalized_name, InventoryItem.id)
        .limit(SUPPLIERS_PER_ITEM_MAX)  # the same ceiling of 20 (api-contract §4.7)
    )
    return [ItemOptionRow(*row) for row in (await session.execute(stmt)).tuples().all()]


async def add_link(session: AsyncSession, link: SupplierItem) -> SupplierItem:
    session.add(link)
    await session.flush()
    return link


async def delete_link(session: AsyncSession, link: SupplierItem) -> None:
    await session.delete(link)
    await session.flush()


def add_price_history(session: AsyncSession, row: SupplierPriceHistory) -> SupplierPriceHistory:
    session.add(row)
    return row


# --- Entrada support (Inventory 54 §6.6) -------------------------------------------------------


async def price_before(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, item_id: uuid.UUID, movement_id: uuid.UUID
) -> Decimal | None:
    """The price of the pair right before the history row written by the Entrada `movement_id`
    (None if there was none, or if it was cleared)."""
    pair = (
        SupplierPriceHistory.company_id == company_id,
        SupplierPriceHistory.supplier_id == supplier_id,
        SupplierPriceHistory.item_id == item_id,
    )
    own = await session.scalar(
        select(SupplierPriceHistory).where(*pair, SupplierPriceHistory.movement_id == movement_id).limit(1)
    )
    if own is None:
        return None
    previous = await session.scalar(
        select(SupplierPriceHistory)
        .where(
            *pair,
            (SupplierPriceHistory.created_at < own.created_at)
            | ((SupplierPriceHistory.created_at == own.created_at) & (SupplierPriceHistory.id < own.id)),
        )
        .order_by(SupplierPriceHistory.created_at.desc(), SupplierPriceHistory.id.desc())
        .limit(1)
    )
    return previous.price if previous is not None else None


async def supplier_names(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    if not supplier_ids:
        return {}
    stmt = select(Supplier.id, Supplier.name).where(Supplier.company_id == company_id, Supplier.id.in_(supplier_ids))
    return {supplier_id: name for supplier_id, name in (await session.execute(stmt)).tuples().all()}


@dataclass(frozen=True, slots=True)
class ItemLinkRow:
    item_id: uuid.UUID
    supplier_id: uuid.UUID | None  # None: the item of the company has no link
    supplier_name: str | None
    supplier_is_active: bool | None
    price: Decimal | None
    price_updated_at: datetime | None


async def links_of_items(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> list[ItemLinkRow]:
    """One row per link of the items of the company (Inventory 55 §6.1), plus one without supplier for
    an item that has none, so the caller tells "no link" from "not of the company". By supplier name."""
    if not item_ids:
        return []
    stmt = (
        select(
            InventoryItem.id,
            Supplier.id,
            Supplier.name,
            Supplier.is_active,
            SupplierItem.price,
            SupplierItem.price_updated_at,
        )
        .select_from(InventoryItem)
        .outerjoin(
            SupplierItem,
            and_(SupplierItem.item_id == InventoryItem.id, SupplierItem.company_id == company_id),
        )
        .outerjoin(Supplier, and_(Supplier.id == SupplierItem.supplier_id, Supplier.company_id == company_id))
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(list(item_ids)))
        .order_by(InventoryItem.id, Supplier.normalized_name, Supplier.id)
    )
    return [ItemLinkRow(*row) for row in (await session.execute(stmt)).tuples().all()]


@dataclass(frozen=True, slots=True)
class SupplierSummaryRow:
    supplier_id: uuid.UUID
    name: str
    is_active: bool
    primary_vendor_name: str | None
    primary_vendor_phone: str | None


async def summaries_of_suppliers(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_ids: Collection[uuid.UUID]
) -> list[SupplierSummaryRow]:
    """Name, situation and primary vendor of the suppliers of the company, in one query (Inventory 55)."""
    if not supplier_ids:
        return []
    stmt = (
        select(Supplier.id, Supplier.name, Supplier.is_active, SupplierVendor.name, SupplierVendor.phone)
        .outerjoin(
            SupplierVendor,
            and_(
                SupplierVendor.supplier_id == Supplier.id,
                SupplierVendor.company_id == company_id,
                SupplierVendor.is_primary.is_(True),
            ),
        )
        .where(Supplier.company_id == company_id, Supplier.id.in_(list(supplier_ids)))
    )
    return [SupplierSummaryRow(*row) for row in (await session.execute(stmt)).tuples().all()]
