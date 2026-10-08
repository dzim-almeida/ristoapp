"""Queries and writes of the inventory module. Every function filters by company_id
and none of them commits: the transaction belongs to the use case."""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import and_, case, exists, func, literal, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from src.core.schemas import PaginationParams
from src.modules.inventory.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    InventoryAuditLog,
    InventoryCategory,
    InventoryItem,
    InventoryItemPackage,
    MovementType,
    StockMovement,
)
from src.modules.inventory.normalization import normalize_name


@dataclass(frozen=True, slots=True)
class StockSnapshot:
    """Ledger figures of one item, in the base unit."""

    balance: Decimal
    average_cost: Decimal | None
    last_purchase_cost: Decimal | None


def escape_like(value: str) -> str:
    """Make % and _ literal in an ILIKE pattern (escape character: backslash)."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# --- categories -------------------------------------------------------------------------------


async def count_categories(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Active and inactive categories of the company."""
    stmt = select(func.count()).select_from(InventoryCategory).where(InventoryCategory.company_id == company_id)
    return await session.scalar(stmt) or 0


async def get_category(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    category_id: uuid.UUID,
    for_update: bool = False,
    for_share: bool = False,
) -> InventoryCategory | None:
    stmt = select(InventoryCategory).where(
        InventoryCategory.id == category_id, InventoryCategory.company_id == company_id
    )
    if for_update:
        stmt = stmt.with_for_update()
    elif for_share:
        stmt = stmt.with_for_update(read=True)  # FOR SHARE
    return await session.scalar(stmt)


async def find_category_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> InventoryCategory | None:
    stmt = select(InventoryCategory).where(
        InventoryCategory.company_id == company_id,
        InventoryCategory.normalized_name == normalized_name,
    )
    return await session.scalar(stmt)


async def list_categories(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    is_active: bool | None,
    params: PaginationParams,
) -> tuple[list[InventoryCategory], int]:
    stmt = select(InventoryCategory).where(InventoryCategory.company_id == company_id)
    if search:
        pattern = f"%{escape_like(normalize_name(search))}%"
        stmt = stmt.where(InventoryCategory.normalized_name.ilike(pattern, escape="\\"))
    if is_active is not None:
        stmt = stmt.where(InventoryCategory.is_active.is_(is_active))

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(
        case((InventoryCategory.is_active, 0), else_=1),  # active first
        InventoryCategory.normalized_name,
        InventoryCategory.id,
    )
    result = await session.scalars(page.limit(params.page_size).offset(params.offset))
    return list(result), total


async def list_active_categories(session: AsyncSession, *, company_id: uuid.UUID) -> list[InventoryCategory]:
    stmt = (
        select(InventoryCategory)
        .where(InventoryCategory.company_id == company_id, InventoryCategory.is_active.is_(True))
        .order_by(InventoryCategory.normalized_name, InventoryCategory.id)
    )
    return list(await session.scalars(stmt))


async def add_category(session: AsyncSession, category: InventoryCategory) -> InventoryCategory:
    session.add(category)
    await session.flush()
    return category


async def insert_categories_skipping_existing(
    session: AsyncSession, *, company_id: uuid.UUID, created_by: uuid.UUID, names: list[str]
) -> list[InventoryCategory]:
    """Safe under concurrency: a name inserted meanwhile is simply not returned."""
    if not names:
        return []
    stmt = (
        insert(InventoryCategory)
        .values(
            [
                {
                    "company_id": company_id,
                    "created_by": created_by,
                    "name": name,
                    "normalized_name": normalize_name(name),
                }
                for name in names
            ]
        )
        .on_conflict_do_nothing(constraint=CATEGORY_UNIQUE_NAME_CONSTRAINT)
        .returning(InventoryCategory)
    )
    result = await session.scalars(stmt, execution_options={"populate_existing": True})
    return list(result)


async def delete_category(session: AsyncSession, category: InventoryCategory) -> None:
    await session.delete(category)
    await session.flush()


async def count_items_by_category(
    session: AsyncSession, *, company_id: uuid.UUID, category_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Active and inactive items per category; categories without items are absent."""
    if not category_ids:
        return {}
    stmt = (
        select(InventoryItem.category_id, func.count())
        .where(InventoryItem.company_id == company_id, InventoryItem.category_id.in_(category_ids))
        .group_by(InventoryItem.category_id)
    )
    return {category_id: count for category_id, count in (await session.execute(stmt)).all()}


# --- items ------------------------------------------------------------------------------------


async def get_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, for_update: bool = False
) -> InventoryItem | None:
    stmt = (
        select(InventoryItem)
        .where(InventoryItem.id == item_id, InventoryItem.company_id == company_id)
        .options(selectinload(InventoryItem.category), selectinload(InventoryItem.packages))
        .execution_options(populate_existing=True)
    )
    if for_update:
        stmt = stmt.with_for_update(of=InventoryItem)
    return await session.scalar(stmt)


async def find_item_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> InventoryItem | None:
    stmt = select(InventoryItem).where(
        InventoryItem.company_id == company_id, InventoryItem.normalized_name == normalized_name
    )
    return await session.scalar(stmt)


async def find_item_by_normalized_sku(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_sku: str
) -> InventoryItem | None:
    stmt = select(InventoryItem).where(
        InventoryItem.company_id == company_id, InventoryItem.normalized_sku == normalized_sku
    )
    return await session.scalar(stmt)


async def add_item(session: AsyncSession, item: InventoryItem) -> InventoryItem:
    session.add(item)
    await session.flush()
    return item


async def add_package(session: AsyncSession, package: InventoryItemPackage) -> InventoryItemPackage:
    session.add(package)
    await session.flush()
    return package


async def add_movement(session: AsyncSession, movement: StockMovement) -> StockMovement:
    session.add(movement)
    await session.flush()
    return movement


_COST_ENTRIES = (MovementType.INITIAL_BALANCE, MovementType.PURCHASE)


async def get_stock_snapshots(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, StockSnapshot]:
    """Balance, moving average and last purchase cost of each item, from the ledger.
    Items without movements get a zero balance and no cost."""
    if not item_ids:
        return {}
    in_company = and_(StockMovement.company_id == company_id, StockMovement.item_id.in_(item_ids))

    balances = (
        select(StockMovement.item_id, func.sum(StockMovement.quantity))
        .where(in_company)
        .group_by(StockMovement.item_id)
    )
    # Latest line of each item: entry_number gives the ledger order
    averages = (
        select(StockMovement.item_id, StockMovement.average_cost_after)
        .where(in_company)
        .distinct(StockMovement.item_id)
        .order_by(StockMovement.item_id, StockMovement.entry_number.desc())
    )
    reversal = aliased(StockMovement)
    last_purchases = (
        select(StockMovement.item_id, StockMovement.unit_cost)
        .where(
            in_company,
            StockMovement.movement_type.in_(_COST_ENTRIES),
            ~exists().where(reversal.reversal_of_id == StockMovement.id),
        )
        .distinct(StockMovement.item_id)
        .order_by(StockMovement.item_id, StockMovement.entry_number.desc())
    )

    balance_by_item = dict((await session.execute(balances)).tuples().all())
    average_by_item = dict((await session.execute(averages)).tuples().all())
    last_by_item = dict((await session.execute(last_purchases)).tuples().all())
    return {
        item_id: StockSnapshot(
            balance=balance_by_item.get(item_id, Decimal(0)),
            average_cost=average_by_item.get(item_id),
            last_purchase_cost=last_by_item.get(item_id),
        )
        for item_id in item_ids
    }


async def packages_in_use(
    session: AsyncSession, *, company_id: uuid.UUID, package_ids: list[uuid.UUID]
) -> set[uuid.UUID]:
    """Packages quoted by some ledger line."""
    if not package_ids:
        return set()
    stmt = (
        select(StockMovement.package_id)
        .where(StockMovement.company_id == company_id, StockMovement.package_id.in_(package_ids))
        .distinct()
    )
    return {package_id for package_id in (await session.scalars(stmt)).all() if package_id is not None}


async def find_similar_items(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    normalized_name: str,
    exclude_item_id: uuid.UUID | None,
    similarity_min: float,
    word_similarity_min: float,
    limit: int,
) -> list[tuple[InventoryItem, bool]]:
    """Items with a similar normalized name (pg_trgm), active and inactive, exact first.
    Returns (item, is_exact)."""
    query = literal(normalized_name)
    column = InventoryItem.normalized_name
    is_exact = column == query
    similarity = func.similarity(column, query)
    word_query_in_name = func.word_similarity(query, column)
    word_name_in_query = func.word_similarity(column, query)
    stmt = (
        select(InventoryItem, is_exact)
        .where(
            InventoryItem.company_id == company_id,
            or_(
                is_exact,
                similarity >= similarity_min,
                word_query_in_name >= word_similarity_min,
                word_name_in_query >= word_similarity_min,
            ),
        )
        .order_by(
            is_exact.desc(),
            func.greatest(similarity, word_query_in_name, word_name_in_query).desc(),
            column,
            InventoryItem.id,
        )
        .limit(limit)
    )
    if exclude_item_id is not None:
        stmt = stmt.where(InventoryItem.id != exclude_item_id)
    return [(item, exact) for item, exact in (await session.execute(stmt)).tuples().all()]


# --- audit log --------------------------------------------------------------------------------


async def add_audit_log(session: AsyncSession, entry: InventoryAuditLog) -> None:
    session.add(entry)
    await session.flush()
