"""Queries and writes of the purchasing module. Every function filters by company_id and none of
them commits: the transaction belongs to the use case."""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Select, delete, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.purchasing.database.model import (
    Purchase,
    PurchaseCounter,
    PurchaseDelivery,
    PurchaseItem,
    PurchaseItemStatus,
    PurchaseList,
    PurchaseListItem,
    PurchaseReceipt,
    PurchaseStatus,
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


def _list_filter(
    stmt: Select,
    *,
    company_id: uuid.UUID,
    status: str | None,
    search_name: str | None,
    code: int | None,
    start: datetime | None = None,
    end: datetime | None = None,
    supplier_id: uuid.UUID | None = None,
):
    stmt = stmt.where(Purchase.company_id == company_id)
    # Without a status: everything but the drafts, which only the filter brings (Q-04)
    stmt = stmt.where(Purchase.status == status) if status else stmt.where(Purchase.status != "draft")
    # The period is the date of the purchase ("Feito em"); a draft has none, so it goes by creation (Purchasing 12 D3)
    moment = Purchase.created_at if status == "draft" else Purchase.placed_at
    if start is not None:
        stmt = stmt.where(moment >= start)
    if end is not None:
        stmt = stmt.where(moment < end)
    if supplier_id is not None:
        stmt = stmt.where(
            exists().where(
                PurchaseItem.company_id == Purchase.company_id,
                PurchaseItem.purchase_id == Purchase.id,
                PurchaseItem.supplier_id == supplier_id,
            )
        )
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
    start: datetime | None = None,
    end: datetime | None = None,
    supplier_id: uuid.UUID | None = None,
) -> tuple[list[Purchase], int]:
    """One page and the total. Drafts by `updated_at` (the forgotten ones go last), the rest by `created_at`."""
    filters = {
        "company_id": company_id, "status": status, "search_name": search_name, "code": code,
        "start": start, "end": end, "supplier_id": supplier_id,
    }  # fmt: skip
    total = await session.scalar(_list_filter(select(func.count()).select_from(Purchase), **filters))
    order = (Purchase.updated_at.desc(), Purchase.id.desc()) if status == "draft" else (Purchase.created_at.desc(), Purchase.id.desc())
    stmt = _list_filter(select(Purchase), **filters).order_by(*order).offset(offset).limit(limit)
    return list((await session.scalars(stmt)).all()), total or 0


@dataclass(frozen=True, slots=True)
class SummaryCounts:
    placed_count: int
    awaiting_receipt_count: int
    draft_count: int
    purchased_total: Decimal


async def summary_counts(
    session: AsyncSession, *, company_id: uuid.UUID, month_start: datetime, month_end: datetime
) -> SummaryCounts:
    """The four cards in one SELECT; the value is a scalar subquery over the active receipts (Purchasing 12 §6.4)."""
    purchased = (
        select(func.coalesce(func.sum(PurchaseReceipt.total_value), 0))
        .where(
            PurchaseReceipt.company_id == company_id,
            PurchaseReceipt.status == "active",
            PurchaseReceipt.received_at >= month_start,
            PurchaseReceipt.received_at < month_end,
        )
        .scalar_subquery()
    )
    stmt = select(
        func.count().filter(
            Purchase.status.in_(("placed", "completed")), Purchase.placed_at >= month_start, Purchase.placed_at < month_end
        ),
        func.count().filter(Purchase.status == "placed"),
        func.count().filter(Purchase.status == "draft"),
        purchased,
    ).where(Purchase.company_id == company_id, Purchase.status.in_(("draft", "placed", "completed")))
    placed, awaiting, drafts, total = (await session.execute(stmt)).one()
    return SummaryCounts(placed, awaiting, drafts, total)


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


# --- purchase lists (Purchasing 10 §6.8) -----------------------------------------------------------


async def get_purchase_list(
    session: AsyncSession, *, company_id: uuid.UUID, list_id: uuid.UUID, lock: bool = False, exclusive: bool = False
) -> PurchaseList | None:
    """The list of the company. lock=True: FOR NO KEY UPDATE, which serializes the writes on the list and
    does not conflict with the FOR KEY SHARE of a purchase being created from it (Purchasing 11); exclusive=True:
    FOR UPDATE, which does (the deletion waits for that purchase and then sees it). Both read the row again
    (`populate_existing`, `_shared/2026-11-05`)."""
    stmt = select(PurchaseList).where(PurchaseList.id == list_id, PurchaseList.company_id == company_id)
    if lock or exclusive:
        stmt = stmt.with_for_update(key_share=lock and not exclusive).execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def get_purchase_list_for_share(
    session: AsyncSession, *, company_id: uuid.UUID, list_id: uuid.UUID
) -> PurchaseList | None:
    """The list of the company with FOR KEY SHARE: it conflicts with the FOR UPDATE of the deletion, not with
    the edits (FOR NO KEY UPDATE), and keeps the list alive until the purchase that points to it is written.
    Both start from the list, so there is no deadlock (`_shared/2026-12-12`)."""
    stmt = (
        select(PurchaseList)
        .where(PurchaseList.id == list_id, PurchaseList.company_id == company_id)
        .with_for_update(read=True, key_share=True)
    )
    return await session.scalar(stmt)


async def get_purchase_list_items(
    session: AsyncSession, *, company_id: uuid.UUID, list_ids: Collection[uuid.UUID]
) -> list[PurchaseListItem]:
    """The items of the given lists, by list and position: one query for any number of lists."""
    if not list_ids:
        return []
    stmt = (
        select(PurchaseListItem)
        .where(PurchaseListItem.company_id == company_id, PurchaseListItem.list_id.in_(list(list_ids)))
        .order_by(PurchaseListItem.list_id, PurchaseListItem.position)
        .execution_options(populate_existing=True)
    )
    return list((await session.scalars(stmt)).all())


async def count_purchase_lists(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    stmt = select(func.count()).select_from(PurchaseList).where(PurchaseList.company_id == company_id)
    return await session.scalar(stmt) or 0


async def add_purchase_list(session: AsyncSession, purchase_list: PurchaseList) -> PurchaseList:
    """Flushed, so that its id (a server default) exists for the items to point to."""
    session.add(purchase_list)
    await session.flush()
    return purchase_list


async def add_purchase_list_items(session: AsyncSession, items: Sequence[PurchaseListItem]) -> None:
    session.add_all(items)
    await session.flush()


async def replace_purchase_list_items(
    session: AsyncSession, *, company_id: uuid.UUID, list_id: uuid.UUID, items: Sequence[PurchaseListItem]
) -> None:
    """Swaps every item of the list. Delete, flush, insert: the unique keys on (list, position) and
    (list, item) would collide inside one flush."""
    await session.execute(
        delete(PurchaseListItem).where(PurchaseListItem.company_id == company_id, PurchaseListItem.list_id == list_id)
    )
    session.add_all(items)
    await session.flush()


async def detach_list_purchases(session: AsyncSession, *, company_id: uuid.UUID, list_id: uuid.UUID) -> None:
    """Clears the origin of the purchases made from the list; the copy of the name stays (D8)."""
    await session.execute(
        update(Purchase)
        .where(Purchase.company_id == company_id, Purchase.source_list_id == list_id)
        .values(source_list_id=None)
        .execution_options(synchronize_session=False)
    )


async def delete_purchase_list(session: AsyncSession, *, company_id: uuid.UUID, list_id: uuid.UUID) -> None:
    """The items go with it, by the cascade of the foreign key."""
    await session.execute(delete(PurchaseList).where(PurchaseList.company_id == company_id, PurchaseList.id == list_id))


def _purchase_list_filter(stmt: Select, *, company_id: uuid.UUID, status: str | None, search_name: str | None):
    stmt = stmt.where(PurchaseList.company_id == company_id)
    if status:
        stmt = stmt.where(PurchaseList.status == status)
    if search_name:
        stmt = stmt.where(PurchaseList.normalized_name.ilike(f"%{_escape_like(search_name)}%", escape="\\"))
    return stmt


async def list_purchase_lists(
    session: AsyncSession, *, company_id: uuid.UUID, status: str | None, search_name: str | None, offset: int, limit: int
) -> tuple[list[PurchaseList], int]:
    """One page, by normalized name, and the total."""
    filters = {"company_id": company_id, "status": status, "search_name": search_name}
    total = await session.scalar(_purchase_list_filter(select(func.count()).select_from(PurchaseList), **filters))
    stmt = (
        _purchase_list_filter(select(PurchaseList), **filters)
        .order_by(PurchaseList.normalized_name, PurchaseList.id)
        .offset(offset)
        .limit(limit)
    )
    return list((await session.scalars(stmt)).all()), total or 0


async def list_item_counts(
    session: AsyncSession, *, company_id: uuid.UUID, list_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Number of items of each list, in one query."""
    if not list_ids:
        return {}
    stmt = (
        select(PurchaseListItem.list_id, func.count())
        .where(PurchaseListItem.company_id == company_id, PurchaseListItem.list_id.in_(list(list_ids)))
        .group_by(PurchaseListItem.list_id)
    )
    return {list_id: count for list_id, count in (await session.execute(stmt)).all()}


@dataclass(frozen=True, slots=True)
class LastOrderRow:
    list_id: uuid.UUID
    purchase_id: uuid.UUID
    code_number: int
    status: str
    receiving: bool
    placed_at: datetime | None


async def last_orders(
    session: AsyncSession, *, company_id: uuid.UUID, list_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, LastOrderRow]:
    """The latest purchase made from each list (Purchasing 10 Revision 2): no draft, by `placed_at`. One
    query for any number of lists, served by `ix_purchases_company_source_list`."""
    if not list_ids:
        return {}
    received = exists().where(
        PurchaseItem.company_id == Purchase.company_id,
        PurchaseItem.purchase_id == Purchase.id,
        PurchaseItem.status == "received",
    )
    stmt = (
        select(
            Purchase.source_list_id, Purchase.id, Purchase.code_number, Purchase.status,
            (Purchase.status == "placed") & received, Purchase.placed_at,
        )
        .where(
            Purchase.company_id == company_id, Purchase.source_list_id.in_(list(list_ids)), Purchase.status != "draft"
        )
        .distinct(Purchase.source_list_id)
        .order_by(Purchase.source_list_id, Purchase.placed_at.desc().nulls_last(), Purchase.id.desc())
    )  # fmt: skip
    return {row[0]: LastOrderRow(*row) for row in (await session.execute(stmt)).all()}


# --- change of the unit of an item (Purchasing 20) --------------------------------------------------


async def open_lines_of_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, lock: bool = False
) -> list[tuple[PurchaseItem, Purchase]]:
    """The lines still to be received, of drafts and placed purchases, by purchase. lock=True: FOR NO KEY
    UPDATE on the purchases, in the order of the id, as get_purchase."""
    stmt = (
        select(PurchaseItem, Purchase)
        .join(Purchase, Purchase.id == PurchaseItem.purchase_id)
        .where(
            PurchaseItem.company_id == company_id,
            PurchaseItem.item_id == item_id,
            PurchaseItem.status == PurchaseItemStatus.PENDING.value,
            Purchase.status.in_((PurchaseStatus.DRAFT.value, PurchaseStatus.PLACED.value)),
        )
        .order_by(Purchase.id)
        .execution_options(populate_existing=True)
    )
    if lock:
        stmt = stmt.with_for_update(of=Purchase, key_share=True)
    return [(line, purchase) for line, purchase in (await session.execute(stmt)).all()]


async def list_items_of_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, lock: bool = False
) -> list[tuple[PurchaseListItem, PurchaseList]]:
    """The purchase lists that have the item, inactive ones too, by list; lock as open_lines_of_item."""
    stmt = (
        select(PurchaseListItem, PurchaseList)
        .join(PurchaseList, PurchaseList.id == PurchaseListItem.list_id)
        .where(PurchaseListItem.company_id == company_id, PurchaseListItem.item_id == item_id)
        .order_by(PurchaseList.id)
        .execution_options(populate_existing=True)
    )
    if lock:
        stmt = stmt.with_for_update(of=PurchaseList, key_share=True)
    return [(line, purchase_list) for line, purchase_list in (await session.execute(stmt)).all()]
