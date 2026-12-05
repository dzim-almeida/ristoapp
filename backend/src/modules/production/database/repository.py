"""Queries and writes of the production module. Every function filters by company_id and
none of them commits: the transaction belongs to the use case."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Text, case, cast, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.inventory.public import normalize_name
from src.modules.production.database.model import (
    CancelKind,
    OrderStatus,
    ProductionOrder,
    ProductionOrderCounter,
    ProductionOrderItem,
    ProductionOrderShelfLife,
)
from src.modules.production.constants import LOW_YIELD_PERCENT
from src.modules.production.schemas.orders import OrdersQuery, YieldFilter


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID, year: int) -> int:
    """Upsert with RETURNING, as the recipes counter: a rolled-back opening gives the number back."""
    stmt = (
        insert(ProductionOrderCounter)
        .values(company_id=company_id, year=year, last_number=1)
        .on_conflict_do_update(
            index_elements=[ProductionOrderCounter.company_id, ProductionOrderCounter.year],
            set_={"last_number": ProductionOrderCounter.last_number + 1},
        )
        .returning(ProductionOrderCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()


async def add_orders(session: AsyncSession, orders: list[ProductionOrder], items: list[ProductionOrderItem]) -> None:
    session.add_all(orders)
    await session.flush()  # the items point to the orders
    session.add_all(items)
    await session.flush()


async def get_order(
    session: AsyncSession, *, company_id: uuid.UUID, order_id: uuid.UUID, for_update: bool = False
) -> ProductionOrder | None:
    stmt = (
        select(ProductionOrder)
        .where(ProductionOrder.id == order_id, ProductionOrder.company_id == company_id)
        .execution_options(populate_existing=True)
    )
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt)


async def get_order_items(
    session: AsyncSession, *, company_id: uuid.UUID, order_id: uuid.UUID
) -> list[ProductionOrderItem]:
    """Items of an order in recipe order."""
    stmt = (
        select(ProductionOrderItem)
        .where(ProductionOrderItem.company_id == company_id, ProductionOrderItem.order_id == order_id)
        .order_by(ProductionOrderItem.position)
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))


# --- reads (Production 03) --------------------------------------------------------------------


def escape_like(value: str) -> str:
    """Make % and _ literal in an ILIKE pattern, as the inventory does (its helper is not in
    its contract)."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _code_text():
    """"OP-2026-084" in SQL, as format_code. lpad cuts longer text (1000 would become "100"),
    hence the case."""
    number = cast(ProductionOrder.code_number, Text)
    padded = case((ProductionOrder.code_number < 1000, func.lpad(number, 3, "0")), else_=number)
    return func.concat("OP-", cast(ProductionOrder.code_year, Text), "-", padded)


def yield_condition(band: YieldFilter):
    """The yield of a completed order, shared by the list filter and the dashboard counts (Production 22).
    Low is strictly below LOW_YIELD_PERCENT: -20.00 is not low (decision 14)."""
    variance = ProductionOrder.yield_variance_percent
    return variance < LOW_YIELD_PERCENT if band is YieldFilter.LOW else variance < 0


async def yield_counts(
    session: AsyncSession, *, company_id: uuid.UUID, start: datetime, end: datetime
) -> tuple[int, int, int]:
    """(completed, below planned, low) among the orders completed in [start, end), in one query."""
    stmt = select(
        func.count(),
        func.count().filter(yield_condition(YieldFilter.BELOW_PLANNED)),
        func.count().filter(yield_condition(YieldFilter.LOW)),
    ).where(
        ProductionOrder.company_id == company_id,
        ProductionOrder.status == OrderStatus.COMPLETED,
        ProductionOrder.closed_at >= start,
        ProductionOrder.closed_at < end,
    )
    total, below, low = (await session.execute(stmt)).one()
    return total, below, low


async def list_orders(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    query: OrdersQuery,
    recipe_ids: list[uuid.UUID] | None = None,
) -> tuple[list[ProductionOrder], int]:
    """Pending first, then the newest (decision 32). recipe_ids: the recipes of the category
    filter, None without it."""
    stmt = select(ProductionOrder).where(ProductionOrder.company_id == company_id)
    if recipe_ids is not None:
        stmt = stmt.where(ProductionOrder.recipe_id.in_(recipe_ids))
    if query.created_from is not None:
        stmt = stmt.where(ProductionOrder.created_at >= query.created_from)
    if query.created_to is not None:
        stmt = stmt.where(ProductionOrder.created_at < query.created_to)
    if query.search:
        stmt = stmt.where(
            or_(
                ProductionOrder.recipe_normalized_name.ilike(
                    f"%{escape_like(normalize_name(query.search))}%", escape="\\"
                ),
                _code_text().ilike(f"%{escape_like(query.search)}%", escape="\\"),
            )
        )
    if query.status is not None:
        stmt = stmt.where(ProductionOrder.status == query.status)
    if query.closed_from is not None:
        stmt = stmt.where(ProductionOrder.closed_at >= query.closed_from)
    if query.closed_to is not None:
        stmt = stmt.where(ProductionOrder.closed_at < query.closed_to)
    if query.yield_filter is not None:
        stmt = stmt.where(ProductionOrder.status == OrderStatus.COMPLETED, yield_condition(query.yield_filter))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = (
        stmt.order_by(
            case((ProductionOrder.status == OrderStatus.PENDING, 0), else_=1),
            ProductionOrder.created_at.desc(),
            ProductionOrder.id.desc(),
        )
        .limit(query.page_size)
        .offset(query.offset)
    )
    return list(await session.scalars(page)), total


async def count_summary(
    session: AsyncSession, *, company_id: uuid.UUID, day_from: datetime, day_to: datetime
) -> tuple[int, int, int]:
    """(pending now, completed in the period, cancelled in the period) in one query (D2)."""
    closed_in_period = (ProductionOrder.closed_at >= day_from) & (ProductionOrder.closed_at < day_to)
    stmt = select(
        func.count().filter(ProductionOrder.status == OrderStatus.PENDING),
        func.count().filter(closed_in_period & (ProductionOrder.status == OrderStatus.COMPLETED)),
        func.count().filter(closed_in_period & (ProductionOrder.status == OrderStatus.CANCELLED)),
    ).where(ProductionOrder.company_id == company_id)
    pending, completed, cancelled = (await session.execute(stmt)).one()
    return pending, completed, cancelled


# --- shelf lives and lots (Production 07) -----------------------------------------------------


async def add_shelf_lives(session: AsyncSession, rows: list[ProductionOrderShelfLife]) -> None:
    session.add_all(rows)
    await session.flush()


async def shelf_lives_of(
    session: AsyncSession, *, company_id: uuid.UUID, order_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ProductionOrderShelfLife]]:
    if not order_ids:
        return {}
    stmt = (
        select(ProductionOrderShelfLife)
        .where(ProductionOrderShelfLife.company_id == company_id, ProductionOrderShelfLife.order_id.in_(order_ids))
        .order_by(ProductionOrderShelfLife.order_id, ProductionOrderShelfLife.position)
    )
    rows: dict[uuid.UUID, list[ProductionOrderShelfLife]] = {}
    for row in await session.scalars(stmt):
        rows.setdefault(row.order_id, []).append(row)
    return rows


async def items_of_orders(
    session: AsyncSession, *, company_id: uuid.UUID, order_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ProductionOrderItem]]:
    if not order_ids:
        return {}
    stmt = (
        select(ProductionOrderItem)
        .where(ProductionOrderItem.company_id == company_id, ProductionOrderItem.order_id.in_(order_ids))
        .order_by(ProductionOrderItem.order_id, ProductionOrderItem.position)
    )
    rows: dict[uuid.UUID, list[ProductionOrderItem]] = {}
    for row in await session.scalars(stmt):
        rows.setdefault(row.order_id, []).append(row)
    return rows


async def mode_used_by_orders(session: AsyncSession, *, company_id: uuid.UUID, mode_id: uuid.UUID) -> bool:
    copied = select(ProductionOrderShelfLife.id).where(
        ProductionOrderShelfLife.company_id == company_id, ProductionOrderShelfLife.conservation_mode_id == mode_id
    )
    chosen = select(ProductionOrder.id).where(
        ProductionOrder.company_id == company_id, ProductionOrder.conservation_mode_id == mode_id
    )
    return bool(await session.scalar(select(copied.exists() | chosen.exists())))


# --- what the stock count reads (Production 20) -----------------------------------------------


async def completed_requirements(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID], end: datetime
) -> list[tuple[uuid.UUID, datetime, Decimal]]:
    """(item, completion, required quantity) of the orders completed up to `end`."""
    stmt = (
        select(ProductionOrderItem.item_id, ProductionOrder.closed_at, ProductionOrderItem.required_base)
        .join(ProductionOrder, ProductionOrder.id == ProductionOrderItem.order_id)
        .where(
            ProductionOrderItem.company_id == company_id,
            ProductionOrder.company_id == company_id,
            ProductionOrder.status == OrderStatus.COMPLETED,
            ProductionOrder.closed_at <= end,
            ProductionOrderItem.item_id.in_(item_ids),
        )
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def _closed_orders(
    session: AsyncSession, *conditions, company_id: uuid.UUID, start: datetime | None, end: datetime
) -> list[ProductionOrder]:
    stmt = select(ProductionOrder).where(
        ProductionOrder.company_id == company_id, ProductionOrder.closed_at <= end, *conditions
    )
    if start is not None:
        stmt = stmt.where(ProductionOrder.closed_at > start)
    return list(await session.scalars(stmt.order_by(ProductionOrder.closed_at, ProductionOrder.id)))


async def completed_orders(
    session: AsyncSession, *, company_id: uuid.UUID, start: datetime | None, end: datetime
) -> list[ProductionOrder]:
    return await _closed_orders(
        session, ProductionOrder.status == OrderStatus.COMPLETED, company_id=company_id, start=start, end=end
    )


async def cancelled_with_loss(
    session: AsyncSession, *, company_id: uuid.UUID, start: datetime | None, end: datetime
) -> list[ProductionOrder]:
    return await _closed_orders(
        session, ProductionOrder.cancel_kind == CancelKind.LOSS, company_id=company_id, start=start, end=end
    )


async def orders_open_at(session: AsyncSession, *, company_id: uuid.UUID, moment: datetime) -> list[ProductionOrder]:
    stmt = (
        select(ProductionOrder)
        .where(
            ProductionOrder.company_id == company_id,
            ProductionOrder.created_at <= moment,
            or_(ProductionOrder.closed_at.is_(None), ProductionOrder.closed_at > moment),
        )
        .order_by(ProductionOrder.created_at, ProductionOrder.id)
    )
    return list(await session.scalars(stmt))
