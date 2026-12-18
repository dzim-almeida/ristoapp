"""Queries and writes of suppliers and vendors (Inventory 52 §6.3). Every function filters by
company_id and none of them commits: the transaction belongs to the use case."""

import uuid
from dataclasses import dataclass

from sqlalchemy import exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.modules.inventory.database.repository import escape_like
from src.modules.inventory.database.supplier_model import Supplier, SupplierVendor
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.suppliers import SupplierStatusFilter


@dataclass(frozen=True)
class SupplierListRow:
    supplier: Supplier
    primary_vendor: SupplierVendor | None
    vendor_count: int
    item_count: int


async def get_supplier(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_id: uuid.UUID, lock: bool = False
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
    return await session.scalar(stmt)


async def find_supplier_by_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> Supplier | None:
    stmt = select(Supplier).where(Supplier.company_id == company_id, Supplier.normalized_name == normalized_name)
    return await session.scalar(stmt)


async def count_items_by_supplier(
    session: AsyncSession, *, company_id: uuid.UUID, supplier_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Linked items per supplier. Empty until Inventory 53 creates supplier_items."""
    return {}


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
