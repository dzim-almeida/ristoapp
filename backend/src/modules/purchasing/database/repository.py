"""Queries and writes of the purchasing module. Every function filters by company_id and none of
them commits: the transaction belongs to the use case."""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Select, delete, exists, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.purchasing.database.model import (
    Purchase,
    PurchaseCounter,
    PurchaseDelivery,
    PurchaseItem,
    PurchaseReceipt,
)


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Upsert with RETURNING, as the production counter: a rolled-back creation gives the number back."""
    stmt = (
        insert(PurchaseCounter)
        .values(company_id=company_id, last_number=1)
        .on_conflict_do_update(
            index_elements=[PurchaseCounter.company_id],
            set_={"last_number": PurchaseCounter.last_number + 1},
        )
        .returning(PurchaseCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()


async def get_purchase(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID, lock: bool = False
) -> Purchase | None:
    """The purchase of the company. lock=True: FOR NO KEY UPDATE, which serializes the writes on the
    purchase without blocking the INSERT of its lines and receipts (`_shared/2026-12-12`), and reads the
    row again (`populate_existing`: a FOR UPDATE after a read returns the old object, `_shared/2026-11-05`)."""
    stmt = select(Purchase).where(Purchase.id == purchase_id, Purchase.company_id == company_id)
    if lock:
        stmt = stmt.with_for_update(key_share=True).execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def get_purchase_items(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID
) -> list[PurchaseItem]:
    stmt = (
        select(PurchaseItem)
        .where(PurchaseItem.company_id == company_id, PurchaseItem.purchase_id == purchase_id)
        .order_by(PurchaseItem.position)
        .execution_options(populate_existing=True)
    )
    return list((await session.scalars(stmt)).all())


async def add_purchase(session: AsyncSession, purchase: Purchase) -> Purchase:
    """Flushed, so that its id (a server default) exists for the lines to point to."""
    session.add(purchase)
    await session.flush()
    return purchase


async def add_purchase_items(session: AsyncSession, items: Sequence[PurchaseItem]) -> None:
    session.add_all(items)
    await session.flush()


async def replace_purchase_items(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID, items: Sequence[PurchaseItem]
) -> None:
    """Swaps every line of a draft (it has no receipt). Delete, flush, insert: the unique keys on
    (purchase, position) and (purchase, item) would collide inside one flush."""
    await session.execute(
        delete(PurchaseItem).where(PurchaseItem.company_id == company_id, PurchaseItem.purchase_id == purchase_id)
    )
    session.add_all(items)
    await session.flush()


async def delete_purchase(session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID) -> None:
    """The lines go with it, by the cascade of the foreign key."""
    await session.execute(delete(Purchase).where(Purchase.company_id == company_id, Purchase.id == purchase_id))


async def has_active_receipts(session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID) -> bool:
    stmt = select(
        exists().where(
            PurchaseReceipt.company_id == company_id,
            PurchaseReceipt.purchase_id == purchase_id,
            PurchaseReceipt.status == "active",
        )
    )
    return bool(await session.scalar(stmt))


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _list_filter(stmt: Select, *, company_id: uuid.UUID, status: str | None, search_name: str | None, code: int | None):
    stmt = stmt.where(Purchase.company_id == company_id)
    # Without a status: everything but the drafts, which only the filter brings (Q-04)
    stmt = stmt.where(Purchase.status == status) if status else stmt.where(Purchase.status != "draft")
    if search_name:
        match = Purchase.normalized_name.ilike(f"%{_escape_like(search_name)}%", escape="\\")
        stmt = stmt.where(or_(match, Purchase.code_number == code) if code is not None else match)
    return stmt


async def list_purchases(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    status: str | None,
    search_name: str | None,
    code: int | None,
    offset: int,
    limit: int,
) -> tuple[list[Purchase], int]:
    """One page and the total. Drafts by `updated_at` (the forgotten ones go last), the rest by `created_at`."""
    filters = {"company_id": company_id, "status": status, "search_name": search_name, "code": code}
    total = await session.scalar(_list_filter(select(func.count()).select_from(Purchase), **filters))
    order = (Purchase.updated_at.desc(), Purchase.id.desc()) if status == "draft" else (Purchase.created_at.desc(), Purchase.id.desc())
    stmt = _list_filter(select(Purchase), **filters).order_by(*order).offset(offset).limit(limit)
    return list((await session.scalars(stmt)).all()), total or 0


@dataclass(frozen=True, slots=True)
class LineAggregate:
    purchase_id: uuid.UUID
    supplier_id: uuid.UUID | None
    supplier_name: str | None
    lines: int
    received: int
    estimated_total: Decimal


async def line_aggregates(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_ids: Collection[uuid.UUID]
) -> list[LineAggregate]:
    """The lines of the purchases of a page, grouped by supplier: one query for any number of purchases."""
    if not purchase_ids:
        return []
    stmt = (
        select(
            PurchaseItem.purchase_id,
            PurchaseItem.supplier_id,
            PurchaseItem.supplier_name,
            func.count(),
            func.count().filter(PurchaseItem.status == "received"),
            func.coalesce(func.sum(PurchaseItem.estimated_total), 0),
        )
        .where(PurchaseItem.company_id == company_id, PurchaseItem.purchase_id.in_(list(purchase_ids)))
        .group_by(PurchaseItem.purchase_id, PurchaseItem.supplier_id, PurchaseItem.supplier_name)
    )
    return [LineAggregate(*row) for row in (await session.execute(stmt)).all()]


# --- receipts and deliveries (Purchasing 04) -----------------------------------------------------


async def get_purchase_item(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID, purchase_item_id: uuid.UUID, lock: bool = False
) -> PurchaseItem | None:
    """A line of the purchase (a line of another purchase or company is None). lock=True: FOR NO KEY
    UPDATE with a fresh read, under the lock the caller already holds on the purchase."""
    stmt = select(PurchaseItem).where(
        PurchaseItem.id == purchase_item_id, PurchaseItem.purchase_id == purchase_id, PurchaseItem.company_id == company_id
    )
    stmt = stmt.with_for_update(key_share=True).execution_options(populate_existing=True) if lock else stmt
    return await session.scalar(stmt)


async def get_receipts(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID
) -> list[PurchaseReceipt]:
    """Every receipt of the purchase, oldest first (the correction trail)."""
    stmt = (
        select(PurchaseReceipt)
        .where(PurchaseReceipt.company_id == company_id, PurchaseReceipt.purchase_id == purchase_id)
        .order_by(PurchaseReceipt.created_at, PurchaseReceipt.replaces_receipt_id.is_not(None), PurchaseReceipt.id)
        .execution_options(populate_existing=True)
    )
    return list((await session.scalars(stmt)).all())


async def get_deliveries(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_id: uuid.UUID
) -> list[PurchaseDelivery]:
    stmt = (
        select(PurchaseDelivery)
        .where(PurchaseDelivery.company_id == company_id, PurchaseDelivery.purchase_id == purchase_id)
        .order_by(PurchaseDelivery.received_at, PurchaseDelivery.created_at, PurchaseDelivery.id)
        .execution_options(populate_existing=True)
    )
    return list((await session.scalars(stmt)).all())


async def get_active_receipt(
    session: AsyncSession, *, company_id: uuid.UUID, purchase_item_id: uuid.UUID
) -> PurchaseReceipt | None:
    stmt = (
        select(PurchaseReceipt)
        .where(
            PurchaseReceipt.company_id == company_id,
            PurchaseReceipt.purchase_item_id == purchase_item_id,
            PurchaseReceipt.status == "active",
        )
        .execution_options(populate_existing=True)
    )
    return await session.scalar(stmt)


async def add_delivery(session: AsyncSession, delivery: PurchaseDelivery) -> PurchaseDelivery:
    """Flushed: the receipts and the missed lines point to its id (a server default)."""
    session.add(delivery)
    await session.flush()
    return delivery


async def add_receipt(session: AsyncSession, receipt: PurchaseReceipt) -> PurchaseReceipt:
    session.add(receipt)
    await session.flush()
    return receipt
