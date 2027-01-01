"""Queries and writes of the inventory module. Every function filters by company_id
and none of them commits: the transaction belongs to the use case."""

import re
import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import Lateral, Row, Select, Text, and_, case, cast, delete, exists, func, literal, or_, select, true, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from src.core.schemas import PaginationParams
from src.modules.inventory.conversion import ItemLineage, ReplacementLink, UnitConversion
from src.modules.inventory.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    CONSERVATION_MODE_UNIQUE_NAME_CONSTRAINT,
    GROUP_CATEGORY_UNIQUE_CONSTRAINT,
    ConservationMode,
    InventoryAuditLog,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    StockLabelReturn,
    StockLabelUse,
    StockLotLabelPrint,
    InventoryCategory,
    InventoryGroup,
    InventoryGroupCategory,
    InventoryItem,
    InventoryItemPackage,
    InventoryItemReplacement,
    MovementType,
    PortionStatus,
    StockDeclaredLoss,
    StockMovement,
    StockOrigin,
)
from src.modules.inventory.constants import CRITICAL_RATIO, EXPIRING_SOON_HOURS
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import (
    BaseUnit,
    ItemSort,
    ItemStatusFilter,
    ListItemsQuery,
    StockLevelFilter,
)
from src.modules.inventory.schemas.movements import ListMovementsQuery
from src.modules.inventory.valuation import ReplayLine


@dataclass(frozen=True, slots=True)
class StockSnapshot:
    """Ledger figures of one item, in the base unit."""

    balance: Decimal
    average_cost: Decimal | None
    last_purchase_cost: Decimal | None


@dataclass(frozen=True, slots=True)
class LedgerLine:
    """The last line of an item: balance and average cost after it, base unit."""

    balance_after: Decimal
    average_cost_after: Decimal | None
    entry_number: int


@dataclass(frozen=True, slots=True)
class LedgerRow:
    """A ledger line with its item and the item's category name (the group's when it has none,
    Inventory 47 D5)."""

    movement: StockMovement
    item: InventoryItem
    category_name: str


@dataclass(frozen=True, slots=True)
class ItemRow:
    """An item of the list page with its category (optional), group and ledger balance (base unit)."""

    item: InventoryItem
    category: InventoryCategory | None
    group: InventoryGroup
    balance: Decimal


@dataclass(frozen=True, slots=True)
class ItemState:
    """What the summary needs of an item (min_stock and max_stock in the base unit)."""

    id: uuid.UUID
    is_active: bool
    min_stock: Decimal | None
    max_stock: Decimal | None


# Name of the item's category, or of its group when it has none (groups decision 8, Inventory 47 D5)
CATEGORY_LABEL = func.coalesce(InventoryCategory.name, InventoryGroup.name)
# Same order key for the counts: the item without a category sorts by its group's name (Inventory 47 D7)
CATEGORY_LABEL_KEY = func.coalesce(InventoryCategory.normalized_name, InventoryGroup.normalized_name)


def _with_category_and_group(stmt, company_id: uuid.UUID):
    """Outer join with the optional category, inner join with the required group."""
    return stmt.outerjoin(
        InventoryCategory,
        and_(InventoryCategory.id == InventoryItem.category_id, InventoryCategory.company_id == company_id),
    ).join(InventoryGroup, and_(InventoryGroup.id == InventoryItem.group_id, InventoryGroup.company_id == company_id))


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


# --- item groups (Inventory 46) --------------------------------------------------------------


async def lock_company_groups(session: AsyncSession, *, company_id: uuid.UUID) -> None:
    """Serializes the group creations of a company until the commit (D10): two creations can't
    both pass the limit or the name check."""
    await session.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(f"inventory_groups:{company_id}", 0))))


async def count_groups(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Every group of the company, the system one included."""
    stmt = select(func.count()).select_from(InventoryGroup).where(InventoryGroup.company_id == company_id)
    return await session.scalar(stmt) or 0


async def group_color_positions(session: AsyncSession, *, company_id: uuid.UUID) -> list[int]:
    """The places of the palette the groups of the company have (Inventory 66); the system one has none."""
    stmt = select(InventoryGroup.color_position).where(
        InventoryGroup.company_id == company_id, InventoryGroup.color_position.is_not(None)
    )
    return list(await session.scalars(stmt))


async def get_group(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID, for_update: bool = False
) -> InventoryGroup | None:
    stmt = select(InventoryGroup).where(InventoryGroup.id == group_id, InventoryGroup.company_id == company_id)
    if for_update:
        # FOR NO KEY UPDATE: serializes the writes of the group among themselves without blocking
        # the FOR KEY SHARE of an item's foreign key check, which would deadlock with the item
        # write holding its link FOR SHARE (Inventory 47 · case 17)
        stmt = stmt.with_for_update(key_share=True)
    return await session.scalar(stmt)


async def find_group_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> InventoryGroup | None:
    stmt = select(InventoryGroup).where(
        InventoryGroup.company_id == company_id, InventoryGroup.normalized_name == normalized_name
    )
    return await session.scalar(stmt)


async def list_groups(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    counts_in_cmv: bool | None = None,
    params: PaginationParams,
) -> tuple[list[InventoryGroup], int]:
    stmt = select(InventoryGroup).where(InventoryGroup.company_id == company_id)
    if counts_in_cmv is not None:
        stmt = stmt.where(InventoryGroup.counts_in_cmv.is_(counts_in_cmv))
    if search:
        pattern = f"%{escape_like(normalize_name(search))}%"
        stmt = stmt.where(InventoryGroup.normalized_name.ilike(pattern, escape="\\"))
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(InventoryGroup.normalized_name, InventoryGroup.id)
    result = await session.scalars(page.limit(params.page_size).offset(params.offset))
    return list(result), total


async def list_group_options(session: AsyncSession, *, company_id: uuid.UUID) -> list[InventoryGroup]:
    stmt = (
        select(InventoryGroup)
        .where(InventoryGroup.company_id == company_id)
        .order_by(InventoryGroup.normalized_name, InventoryGroup.id)
    )
    return list(await session.scalars(stmt))


async def add_group(session: AsyncSession, group: InventoryGroup) -> InventoryGroup:
    session.add(group)
    await session.flush()
    return group


async def delete_group(session: AsyncSession, group: InventoryGroup) -> None:
    await session.delete(group)
    await session.flush()


async def get_system_group(session: AsyncSession, *, company_id: uuid.UUID) -> InventoryGroup | None:
    stmt = select(InventoryGroup).where(InventoryGroup.company_id == company_id, InventoryGroup.is_system.is_(True))
    return await session.scalar(stmt)


async def insert_system_group(
    session: AsyncSession, *, company_id: uuid.UUID, created_by: uuid.UUID, name: str
) -> InventoryGroup | None:
    """None when a concurrent transaction created it first (the partial unique index decides)."""
    stmt = (
        insert(InventoryGroup)
        .values(
            company_id=company_id, created_by=created_by, name=name, normalized_name=normalize_name(name), is_system=True
        )
        .on_conflict_do_nothing(index_elements=["company_id"], index_where=InventoryGroup.is_system)
        .returning(InventoryGroup)
    )
    return await session.scalar(stmt, execution_options={"populate_existing": True})


async def insert_group_category_skipping_existing(
    session: AsyncSession, *, company_id: uuid.UUID, created_by: uuid.UUID, group_id: uuid.UUID, category_id: uuid.UUID
) -> bool:
    """True when the link was inserted; False when it already existed."""
    stmt = (
        insert(InventoryGroupCategory)
        .values(company_id=company_id, created_by=created_by, group_id=group_id, category_id=category_id)
        .on_conflict_do_nothing(constraint=GROUP_CATEGORY_UNIQUE_CONSTRAINT)
        .returning(InventoryGroupCategory.id)
    )
    return await session.scalar(stmt) is not None


async def count_items_by_group(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Active and inactive items per group; groups without items are absent."""
    if not group_ids:
        return {}
    stmt = (
        select(InventoryItem.group_id, func.count())
        .where(InventoryItem.company_id == company_id, InventoryItem.group_id.in_(group_ids))
        .group_by(InventoryItem.group_id)
    )
    return {group_id: count for group_id, count in (await session.execute(stmt)).all()}


async def count_categories_by_group(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    """Linked categories per group, active and inactive; groups without links are absent."""
    if not group_ids:
        return {}
    stmt = (
        select(InventoryGroupCategory.group_id, func.count())
        .where(InventoryGroupCategory.company_id == company_id, InventoryGroupCategory.group_id.in_(group_ids))
        .group_by(InventoryGroupCategory.group_id)
    )
    return {group_id: count for group_id, count in (await session.execute(stmt)).all()}


async def list_group_categories(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID
) -> list[tuple[InventoryCategory, int]]:
    """Linked categories with the items of THIS group in each; active first, then by name."""
    items = (
        select(InventoryItem.category_id, func.count().label("item_count"))
        .where(InventoryItem.company_id == company_id, InventoryItem.group_id == group_id)
        .group_by(InventoryItem.category_id)
        .subquery()
    )
    stmt = (
        select(InventoryCategory, func.coalesce(items.c.item_count, 0))
        .join(InventoryGroupCategory, InventoryGroupCategory.category_id == InventoryCategory.id)
        .outerjoin(items, items.c.category_id == InventoryCategory.id)
        .where(
            InventoryGroupCategory.company_id == company_id,
            InventoryGroupCategory.group_id == group_id,
            InventoryCategory.company_id == company_id,
        )
        .order_by(case((InventoryCategory.is_active, 0), else_=1), InventoryCategory.normalized_name, InventoryCategory.id)
    )
    return [(category, count) for category, count in (await session.execute(stmt)).all()]


async def count_group_categories(session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID) -> int:
    stmt = select(func.count()).select_from(InventoryGroupCategory).where(
        InventoryGroupCategory.company_id == company_id, InventoryGroupCategory.group_id == group_id
    )
    return await session.scalar(stmt) or 0


async def is_category_linked(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID, category_id: uuid.UUID
) -> bool:
    stmt = select(
        exists().where(
            InventoryGroupCategory.company_id == company_id,
            InventoryGroupCategory.group_id == group_id,
            InventoryGroupCategory.category_id == category_id,
        )
    )
    return bool(await session.scalar(stmt))


async def add_group_category(session: AsyncSession, link: InventoryGroupCategory) -> InventoryGroupCategory:
    session.add(link)
    await session.flush()
    return link


async def delete_group_category(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID, category_id: uuid.UUID
) -> bool:
    """False when there was no link."""
    stmt = (
        delete(InventoryGroupCategory)
        .where(
            InventoryGroupCategory.company_id == company_id,
            InventoryGroupCategory.group_id == group_id,
            InventoryGroupCategory.category_id == category_id,
        )
        .returning(InventoryGroupCategory.id)
    )
    return (await session.execute(stmt)).first() is not None


async def count_items_in_group_category(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID, category_id: uuid.UUID
) -> int:
    stmt = select(func.count()).select_from(InventoryItem).where(
        InventoryItem.company_id == company_id,
        InventoryItem.group_id == group_id,
        InventoryItem.category_id == category_id,
    )
    return await session.scalar(stmt) or 0


async def category_names_of_group(session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID) -> list[str]:
    """Names in normalized order, for the snapshot of a deletion."""
    stmt = (
        select(InventoryCategory.name)
        .join(InventoryGroupCategory, InventoryGroupCategory.category_id == InventoryCategory.id)
        .where(InventoryGroupCategory.company_id == company_id, InventoryGroupCategory.group_id == group_id)
        .order_by(InventoryCategory.normalized_name, InventoryCategory.id)
    )
    return list(await session.scalars(stmt))


# --- items ------------------------------------------------------------------------------------


async def get_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, for_update: bool = False
) -> InventoryItem | None:
    stmt = (
        select(InventoryItem)
        .where(InventoryItem.id == item_id, InventoryItem.company_id == company_id)
        .options(
            selectinload(InventoryItem.category),
            selectinload(InventoryItem.group),
            selectinload(InventoryItem.packages),
        )
        .execution_options(populate_existing=True)
    )
    if for_update:
        stmt = stmt.with_for_update(of=InventoryItem)
    return await session.scalar(stmt)


async def get_items_by_ids(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID], with_category: bool = False
) -> list[InventoryItem]:
    """Items of the company among the ids; unknown ids and other companies' are left out. With
    `with_category`, the category and the group come in more queries for the whole batch."""
    stmt = (
        select(InventoryItem)
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
        .execution_options(populate_existing=True)
    )
    if with_category:
        stmt = stmt.options(selectinload(InventoryItem.category), selectinload(InventoryItem.group))
    return list(await session.scalars(stmt))


async def lock_items_by_ids(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> list[InventoryItem]:
    """FOR UPDATE on several items in one query, ordered by id: two callers locking overlapping sets
    in opposite orders never wait for each other (Inventory 53 §6.2.5). Unknown ids and other
    companies' are left out."""
    stmt = (
        select(InventoryItem)
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
        .order_by(InventoryItem.id)
        .with_for_update(of=InventoryItem)
        .execution_options(populate_existing=True)
    )
    return list(await session.scalars(stmt))


async def search_item_ids(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_search: str, limit: int
) -> list[uuid.UUID]:
    """Ids of items whose normalized name contains the search, as list_items matches names."""
    pattern = f"%{escape_like(normalized_search)}%"
    stmt = (
        select(InventoryItem.id)
        .where(InventoryItem.company_id == company_id, InventoryItem.normalized_name.ilike(pattern, escape="\\"))
        .order_by(InventoryItem.normalized_name)
        .limit(limit)
    )
    return list(await session.scalars(stmt))


async def list_item_catalog(session: AsyncSession, *, company_id: uuid.UUID) -> Sequence[Row]:
    """Every item of the company, only the columns of ItemCatalogEntry (Inventory 68)."""
    stmt = (
        select(
            InventoryItem.id,
            InventoryItem.name,
            InventoryItem.normalized_name,
            InventoryItem.kind,
            InventoryItem.unit,
            InventoryItem.base_unit,
            InventoryItem.correction_factor,
            InventoryItem.is_active,
        )
        .where(InventoryItem.company_id == company_id)
        .order_by(InventoryItem.normalized_name, InventoryItem.id)
    )
    return (await session.execute(stmt)).all()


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


async def latest_line(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> LedgerLine | None:
    """The last line of the item in ledger order (entry_number), or None."""
    stmt = (
        select(StockMovement.balance_after, StockMovement.average_cost_after, StockMovement.entry_number)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == item_id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
    )
    row = (await session.execute(stmt)).first()
    return LedgerLine(*row) if row else None


def _latest_of_each_item(company_id: uuid.UUID) -> Lateral:
    """LATERAL over (item_id, entry_number): one line read per item, whatever the ledger size
    (Transactions decision 7, D3)."""
    return (
        select(StockMovement.balance_after, StockMovement.average_cost_after)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == InventoryItem.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .lateral("latest")
    )


def _last_entry_costs(company_id: uuid.UUID, item_ids: Collection[uuid.UUID]) -> Select:
    """(item, unit cost) of the latest entry with cost that was not reversed."""
    reversal = aliased(StockMovement)
    return (
        select(StockMovement.item_id, StockMovement.unit_cost)
        .where(
            StockMovement.company_id == company_id,
            StockMovement.item_id.in_(list(item_ids)),
            StockMovement.movement_type.in_(_COST_ENTRIES),
            ~exists().where(reversal.reversal_of_id == StockMovement.id),
        )
        .distinct(StockMovement.item_id)
        .order_by(StockMovement.item_id, StockMovement.entry_number.desc())
    )


async def replacement_links(session: AsyncSession, *, company_id: uuid.UUID) -> list[ReplacementLink]:
    """Every change of unit of the company (Inventory 62), in one query."""
    stmt = select(InventoryItemReplacement).where(InventoryItemReplacement.company_id == company_id)
    return [
        ReplacementLink(
            old_item_id=row.old_item_id,
            new_item_id=row.new_item_id,
            conversion=UnitConversion(
                old_base=BaseUnit(row.old_base_unit),
                new_base=BaseUnit(row.new_base_unit),
                old_quantity=row.old_quantity,
                new_quantity=row.new_quantity,
            ),
        )
        for row in await session.scalars(stmt)
    ]


async def get_replacement_of(session: AsyncSession, *, company_id: uuid.UUID, new_item_id: uuid.UUID) -> InventoryItem | None:
    """The item this one replaced, with its packages (Inventory 62 §4), or None."""
    stmt = (
        select(InventoryItem)
        .join(InventoryItemReplacement, InventoryItemReplacement.old_item_id == InventoryItem.id)
        .where(InventoryItemReplacement.company_id == company_id, InventoryItemReplacement.new_item_id == new_item_id)
        .options(selectinload(InventoryItem.packages))
    )
    return await session.scalar(stmt)


async def replacement_of(
    session: AsyncSession, *, company_id: uuid.UUID, old_item_id: uuid.UUID
) -> InventoryItemReplacement | None:
    """The change of unit that took the item away, if any (Inventory 63)."""
    stmt = select(InventoryItemReplacement).where(
        InventoryItemReplacement.company_id == company_id, InventoryItemReplacement.old_item_id == old_item_id
    )
    return await session.scalar(stmt)


async def add_replacement(session: AsyncSession, replacement: InventoryItemReplacement) -> None:
    session.add(replacement)
    await session.flush()


async def get_stock_snapshots(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, StockSnapshot]:
    """Balance and moving average of each item from its last line (balance_after), and the
    last purchase cost. Items without movements get a zero balance and no cost."""
    if not item_ids:
        return {}
    latest = _latest_of_each_item(company_id)
    lasts = (
        select(InventoryItem.id, latest.c.balance_after, latest.c.average_cost_after)
        .outerjoin(latest, true())
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
    )
    last_purchases = _last_entry_costs(company_id, item_ids)

    rows = (await session.execute(lasts)).tuples()
    latest_by_item = {item_id: (balance, average) for item_id, balance, average in rows}
    last_by_item = dict((await session.execute(last_purchases)).tuples().all())
    # An item that never had an entry with cost takes the last one of the item it replaced (Inventory 62 §6.7)
    without = [item_id for item_id in item_ids if last_by_item.get(item_id) is None]
    lineage = ItemLineage(await replacement_links(session, company_id=company_id)) if without else ItemLineage()
    ancestors = {item_id: older for item_id in without if (older := lineage.older(item_id))}
    if ancestors:
        older_ids = {older_id for older in ancestors.values() for older_id in older}
        older_costs = dict((await session.execute(_last_entry_costs(company_id, older_ids))).tuples().all())
        for item_id, older in ancestors.items():
            source = next((each for each in older if older_costs.get(each) is not None), None)
            if source is not None:
                last_by_item[item_id] = lineage.conversion(source, item_id).unit_cost(older_costs[source])
    snapshots = {}
    for item_id in item_ids:
        balance, average = latest_by_item.get(item_id, (None, None))
        snapshots[item_id] = StockSnapshot(
            balance=balance if balance is not None else Decimal(0),
            average_cost=average,
            last_purchase_cost=last_by_item.get(item_id),
        )
    return snapshots



# --- reads for the stock count module (Inventory 27) -----------------------------------------


async def get_latest_markers(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, Decimal, Decimal | None]]:
    """(entry_number, balance_after, average_cost_after) of each item, read in ONE statement. The
    entry number is the one of the last line that is not a cost adjustment: adjusting the cost never
    makes a count recount (Inventory 60 §6.4). Balance and average come from the last line of all,
    so the average is the adjusted one. Items of the company without lines map to (0, 0, None); ids
    of other companies are absent."""
    if not item_ids:
        return {}
    latest = (
        select(StockMovement.balance_after, StockMovement.average_cost_after)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == InventoryItem.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .lateral("latest_marker")
    )
    entry = (
        select(StockMovement.entry_number)
        .where(
            StockMovement.company_id == company_id,
            StockMovement.item_id == InventoryItem.id,
            StockMovement.movement_type != MovementType.COST_ADJUSTMENT,
        )
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .lateral("latest_entry")
    )
    stmt = (
        select(InventoryItem.id, entry.c.entry_number, latest.c.balance_after, latest.c.average_cost_after)
        .select_from(InventoryItem)
        .outerjoin(latest, true())
        .outerjoin(entry, true())
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
    )
    return {
        item_id: (number or 0, balance if balance is not None else Decimal(0), cost)
        for item_id, number, balance, cost in (await session.execute(stmt)).all()
    }


async def get_packages_of_items(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> list[InventoryItemPackage]:
    """Packages of the items, active or not, by item then name."""
    stmt = (
        select(InventoryItemPackage)
        .where(InventoryItemPackage.company_id == company_id, InventoryItemPackage.item_id.in_(item_ids))
        .order_by(InventoryItemPackage.item_id, InventoryItemPackage.normalized_name)
    )
    return list(await session.scalars(stmt))


async def list_active_item_ids(
    session: AsyncSession, *, company_id: uuid.UUID, category_ids: list[uuid.UUID] | None, limit: int
) -> list[uuid.UUID]:
    """Active items of the company, optionally in the categories, by category name (the group's
    for an item without one), item name and id. The joins are always made: the order depends on them."""
    stmt = (
        _with_category_and_group(select(InventoryItem.id), company_id)
        .where(InventoryItem.company_id == company_id, InventoryItem.is_active.is_(True))
        .order_by(CATEGORY_LABEL_KEY, InventoryItem.normalized_name, InventoryItem.id)
        .limit(limit)
    )
    if category_ids is not None:
        stmt = stmt.where(InventoryItem.category_id.in_(category_ids))
    return list(await session.scalars(stmt))


async def list_countable_item_ids(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    limit: int,
    cmv_only: bool = False,
    group_ids: Collection[uuid.UUID] | None = None,
) -> list[uuid.UUID]:
    """Active items, and the inactive ones with a balance, by category name, item name and id.
    With `cmv_only`, only the items of the groups that count in the CMV (Inventory 50 §6.3); with
    `group_ids`, only the items of those groups, CMV or not (Inventory 65)."""
    balance = (
        select(StockMovement.balance_after)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == InventoryItem.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .correlate(InventoryItem)
        .scalar_subquery()
    )
    stmt = (
        _with_category_and_group(select(InventoryItem.id), company_id)
        .where(InventoryItem.company_id == company_id, or_(InventoryItem.is_active, balance > 0))
        .order_by(CATEGORY_LABEL_KEY, InventoryItem.normalized_name, InventoryItem.id)
        .limit(limit)
    )
    if cmv_only:  # the group is already joined by _with_category_and_group, scoped to the company
        stmt = stmt.where(InventoryGroup.counts_in_cmv.is_(True))
    if group_ids is not None:  # the group is already joined by _with_category_and_group, scoped to the company
        stmt = stmt.where(InventoryItem.group_id.in_(list(group_ids)))
    return list(await session.scalars(stmt))


# What ItemGroupRef holds besides the id
_GROUP_REF = (InventoryGroup.name, InventoryGroup.color_position, InventoryGroup.counts_in_cmv, InventoryGroup.is_system)


async def get_group_refs(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[str, int | None, bool, bool]]:
    """{group: (name, color position, counts in the CMV, system group)} of the company's groups among the given ids; another company's
    or unknown ids are absent."""
    if not group_ids:
        return {}
    stmt = select(InventoryGroup.id, *_GROUP_REF).where(
        InventoryGroup.company_id == company_id, InventoryGroup.id.in_(group_ids)
    )
    return {group_id: tuple(ref) for group_id, *ref in (await session.execute(stmt)).all()}


async def get_item_group_refs(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[uuid.UUID, str, int | None, bool, bool]]:
    """{item: (group id, group name, color position, counts in the CMV, system group)} of the company's items; the ones of another
    company are absent."""
    if not item_ids:
        return {}
    stmt = (
        select(InventoryItem.id, InventoryGroup.id, *_GROUP_REF)
        .join(InventoryGroup, and_(InventoryGroup.id == InventoryItem.group_id, InventoryGroup.company_id == company_id))
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
    )
    return {item_id: tuple(ref) for item_id, *ref in (await session.execute(stmt)).all()}


async def has_cmv_group(session: AsyncSession, *, company_id: uuid.UUID) -> bool:
    """Whether some group of the company counts in the CMV."""
    stmt = select(
        exists().where(InventoryGroup.company_id == company_id, InventoryGroup.counts_in_cmv.is_(True))
    )
    return bool(await session.scalar(stmt))


async def get_ledger_rows(
    session: AsyncSession, *, company_id: uuid.UUID, movement_ids: list[uuid.UUID]
) -> list[LedgerRow]:
    """Lines of the company by id, with item and category name, in ledger order."""
    if not movement_ids:
        return []
    stmt = (
        _with_category_and_group(
            select(StockMovement, InventoryItem, CATEGORY_LABEL).join(
                InventoryItem, and_(InventoryItem.id == StockMovement.item_id, InventoryItem.company_id == company_id)
            ),
            company_id,
        )
        .where(StockMovement.company_id == company_id, StockMovement.id.in_(movement_ids))
        .order_by(StockMovement.entry_number)
    )
    return [LedgerRow(*row) for row in (await session.execute(stmt)).tuples().all()]


async def get_movement(
    session: AsyncSession, *, company_id: uuid.UUID, movement_id: uuid.UUID
) -> StockMovement | None:
    stmt = select(StockMovement).where(StockMovement.id == movement_id, StockMovement.company_id == company_id)
    return await session.scalar(stmt)


async def is_reversed(session: AsyncSession, *, company_id: uuid.UUID, movement_id: uuid.UUID) -> bool:
    stmt = select(
        exists().where(StockMovement.company_id == company_id, StockMovement.reversal_of_id == movement_id)
    )
    return bool(await session.scalar(stmt))


async def last_cost_adjustment_after(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, entry_number: int
) -> datetime | None:
    """The date of the last cost a person set on the item after the line `entry_number`, or None
    (Transactions 25 §6.1). The compensations do not count."""
    stmt = (
        select(StockMovement.effective_at)
        .where(
            StockMovement.company_id == company_id,
            StockMovement.item_id == item_id,
            StockMovement.entry_number > entry_number,
            StockMovement.movement_type == MovementType.COST_ADJUSTMENT,
            StockMovement.compensates_id.is_(None),
        )
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


async def ledger_for_replay(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[ReplayLine]:
    """Every line of the item in ledger order, with "already reversed" (Transactions 04 §6.3). Without
    the compensations: nobody typed their cost, so they do not set the average (Transactions 25 §6.4)."""
    reversal = aliased(StockMovement)
    stmt = (
        select(
            StockMovement.id,
            StockMovement.movement_type,
            StockMovement.quantity,
            StockMovement.total_value,
            StockMovement.reversal_of_id,
            exists().where(reversal.reversal_of_id == StockMovement.id),
            StockMovement.unit_cost,  # the cost a cost adjustment sets (Inventory 60 §6.3)
        )
        .where(
            StockMovement.company_id == company_id,
            StockMovement.item_id == item_id,
            StockMovement.compensates_id.is_(None),
        )
        .order_by(StockMovement.entry_number)
    )
    return [ReplayLine(*row) for row in (await session.execute(stmt)).tuples().all()]


# A code term: 4 to 8 hex characters, with an optional "MV-" (decision 29)
CODE_TERM = re.compile(r"^(?:mv-)?([0-9a-f]{4,8})$", re.IGNORECASE)


async def list_ledger(
    session: AsyncSession, *, company_id: uuid.UUID, query: ListMovementsQuery
) -> tuple[list[LedgerRow], int]:
    """Lines of the company with item and category, newest first by the date shown (effective_at),
    then by the ledger order (F13, 2026-12-04). Balance and average still follow the ledger order
    (decision 130), and the period still filters by posting (Inventory 29)."""
    stmt = _with_category_and_group(
        select(StockMovement, InventoryItem, CATEGORY_LABEL).join(
            InventoryItem, and_(InventoryItem.id == StockMovement.item_id, InventoryItem.company_id == company_id)
        ),
        company_id,
    ).where(StockMovement.company_id == company_id)
    if query.search:
        conditions = [
            InventoryItem.normalized_name.ilike(f"%{escape_like(normalize_name(query.search))}%", escape="\\"),
            InventoryItem.normalized_sku.ilike(f"%{escape_like(query.search.casefold())}%", escape="\\"),
            StockMovement.actor_name.ilike(f"%{escape_like(query.search)}%", escape="\\"),
            # Code of the production order (Transactions 11)
            StockMovement.reference_code.ilike(f"%{escape_like(query.search)}%", escape="\\"),
        ]
        if match := CODE_TERM.match(query.search):
            # No index: this branch sits in an OR with contains-searches (Transactions 03 D7)
            prefix = match.group(1).lower()
            conditions.append(func.substr(cast(StockMovement.id, Text), 1, 8).like(f"{prefix}%"))
        stmt = stmt.where(or_(*conditions))
    if query.movement_type is not None:
        stmt = stmt.where(StockMovement.movement_type == query.movement_type)
    if query.origin is not None:
        stmt = stmt.where(StockMovement.origin == query.origin)
    if query.category_id is not None:
        stmt = stmt.where(InventoryItem.category_id == query.category_id)
    if query.item_id is not None:
        stmt = stmt.where(StockMovement.item_id == query.item_id)
    if query.item_kind is not None:
        stmt = stmt.where(InventoryItem.kind == query.item_kind)
    if query.created_from is not None:
        stmt = stmt.where(StockMovement.created_at >= query.created_from)
    if query.created_to is not None:
        stmt = stmt.where(StockMovement.created_at < query.created_to)

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = (
        stmt.order_by(StockMovement.effective_at.desc(), StockMovement.entry_number.desc())
        .limit(query.page_size)
        .offset(query.offset)
    )
    return [LedgerRow(*row) for row in (await session.execute(page)).tuples().all()], total


_CARD_TYPES = (
    MovementType.PURCHASE,
    MovementType.PRODUCTION_USE,
    MovementType.SALE_CONSUMPTION,
    MovementType.WASTE,
    MovementType.COUNT_CONSUMPTION,
    MovementType.COUNT_SURPLUS,
    MovementType.LABEL_USE,
    MovementType.LABEL_RETURN,
)


async def summary_totals(
    session: AsyncSession, *, company_id: uuid.UUID, created_from: datetime, created_to: datetime
) -> tuple[dict[str, Decimal], int]:
    """({type: sum of total_value}, reversals count) in the period. A reversal counts on its own
    date, in the type of the original (decision 27); base unit change reversals are not counted.
    A document reversal (a count, a posting) writes one line per line it undoes: it counts once (F18)."""
    original = aliased(StockMovement)
    effective_type = func.coalesce(original.movement_type, StockMovement.movement_type)
    in_period = and_(
        StockMovement.company_id == company_id,
        StockMovement.created_at >= created_from,
        StockMovement.created_at < created_to,
    )
    sums = (
        select(effective_type, func.coalesce(func.sum(StockMovement.total_value), 0))
        .outerjoin(original, original.id == StockMovement.reversal_of_id)
        .where(in_period, effective_type.in_(_CARD_TYPES))
        .group_by(effective_type)
    )
    reversal_lines = (
        select(StockMovement.id, StockMovement.origin, StockMovement.reference_id)
        .join(original, original.id == StockMovement.reversal_of_id)
        .where(
            in_period,
            StockMovement.movement_type == MovementType.REVERSAL,
            original.movement_type != MovementType.INITIAL_BALANCE,
        )
        .subquery()
    )
    # A line reversed by hand is its own reversal; the lines of a document share its reference
    reversal_key = case(
        # A purchasing line is reversed by item (purchasing decision 17), like a manual one (Inventory 54 D8)
        (
            or_(reversal_lines.c.origin.is_(None), reversal_lines.c.origin == StockOrigin.PURCHASING),
            cast(reversal_lines.c.id, Text),
        ),
        else_=reversal_lines.c.origin + ":" + cast(reversal_lines.c.reference_id, Text),
    )
    reversals = select(func.count(func.distinct(reversal_key))).select_from(reversal_lines)
    totals = dict((await session.execute(sums)).tuples().all())
    return totals, await session.scalar(reversals) or 0


# --- validated counts (Inventory 28) ------------------------------------------------------------


_COUNT_TYPES = (MovementType.COUNT_CONSUMPTION, MovementType.COUNT_SURPLUS, MovementType.WASTE)  # WASTE: a discarded label (171)


async def count_lines_of(
    session: AsyncSession, *, company_id: uuid.UUID, reference_id: uuid.UUID
) -> list[tuple[StockMovement, StockLotAllocation | None]]:
    """The lines a count wrote, with their single allocation (none on a raw item), in ledger order.
    Uses ix_stock_movements_company_reference."""
    stmt = (
        select(StockMovement, StockLotAllocation)
        .outerjoin(
            StockLotAllocation,
            and_(StockLotAllocation.movement_id == StockMovement.id, StockLotAllocation.company_id == company_id),
        )
        .where(
            StockMovement.company_id == company_id,
            StockMovement.reference_id == reference_id,
            StockMovement.origin == StockOrigin.STOCK_COUNT,
            StockMovement.movement_type.in_(_COUNT_TYPES),
        )
        .order_by(StockMovement.entry_number)
    )
    return [(movement, allocation) for movement, allocation in (await session.execute(stmt)).all()]


async def later_count_items(
    session: AsyncSession, *, company_id: uuid.UUID, after: dict[uuid.UUID, int], exclude_reference_id: uuid.UUID
) -> list[uuid.UUID]:
    """Items with a count line of another reference, written after the given entry and not reversed."""
    if not after:
        return []
    reversal = aliased(StockMovement)
    later = or_(
        *(and_(StockMovement.item_id == item_id, StockMovement.entry_number > entry) for item_id, entry in after.items())
    )
    stmt = (
        select(StockMovement.item_id)
        .where(
            StockMovement.company_id == company_id,
            StockMovement.movement_type.in_(_COUNT_TYPES),
            StockMovement.reference_id != exclude_reference_id,
            ~exists().where(reversal.reversal_of_id == StockMovement.id),
            later,
        )
        .distinct()
    )
    return sorted(await session.scalars(stmt))


async def lines_after(
    session: AsyncSession, *, company_id: uuid.UUID, markers: dict[uuid.UUID, int]
) -> list[tuple[StockMovement, bool]]:
    """(line, already reversed) of each item written after its marker, in ledger order. Cost
    adjustments are left out: they move no quantity (Inventory 60 §6.4); so are the changes of unit, which
    only carry the same stock to another item (Inventory 62)."""
    if not markers:
        return []
    reversal = aliased(StockMovement)
    newer = or_(
        *(and_(StockMovement.item_id == item_id, StockMovement.entry_number > entry) for item_id, entry in markers.items())
    )
    stmt = (
        select(StockMovement, exists().where(reversal.reversal_of_id == StockMovement.id))
        .where(
            StockMovement.company_id == company_id,
            newer,
            StockMovement.movement_type.not_in((MovementType.COST_ADJUSTMENT, MovementType.UNIT_CHANGE)),
        )
        .order_by(StockMovement.entry_number)
    )
    return [(movement, reversed_) for movement, reversed_ in (await session.execute(stmt)).all()]


async def ledger_totals(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    entries: dict[uuid.UUID, tuple[int, int]] | None = None,
) -> list[tuple[uuid.UUID, str, bool, Decimal, Decimal]]:
    """(item, type, is a reversal, quantity, value) summed. A reversal takes the type of its
    original. Filter by entry range per item ((after, until])."""
    original = aliased(StockMovement)
    kind = func.coalesce(original.movement_type, StockMovement.movement_type)
    is_reversal = StockMovement.reversal_of_id.is_not(None)
    stmt = (
        select(
            StockMovement.item_id,
            kind,
            is_reversal,
            func.sum(StockMovement.quantity),
            func.coalesce(func.sum(StockMovement.total_value), 0),
        )
        .outerjoin(original, original.id == StockMovement.reversal_of_id)
        .where(StockMovement.company_id == company_id)
        .group_by(StockMovement.item_id, kind, is_reversal)
    )
    if entries is not None:
        if not entries:
            return []
        stmt = stmt.where(
            or_(
                *(
                    and_(StockMovement.item_id == item_id, StockMovement.entry_number > after, StockMovement.entry_number <= until)
                    for item_id, (after, until) in entries.items()
                )
            )
        )
    return [tuple(row) for row in (await session.execute(stmt)).all()]


def _segment_of(breaks: list[datetime]):
    """How many breaks come before the line: a line at a break closes its segment."""
    return case(
        *((StockMovement.effective_at <= moment, index) for index, moment in enumerate(breaks)),
        else_=len(breaks),
    )


async def cycle_ledger_totals(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    breaks: list[datetime],
    item_ids: list[uuid.UUID] | None,
    entries_until: dict[uuid.UUID, int],
) -> list[tuple[int, uuid.UUID, str, Decimal]]:
    """(segment, item, type, value) summed, for every line up to the last break, purchases and
    initial balances included. A reversal takes the type of its original. The segment is how many
    breaks come before the line (a line at a break closes its segment). Items in entries_until
    only count the lines with entry_number up to their limit."""
    original = aliased(StockMovement)
    kind = func.coalesce(original.movement_type, StockMovement.movement_type)
    segment = _segment_of(breaks)
    stmt = (
        select(segment, StockMovement.item_id, kind, func.coalesce(func.sum(StockMovement.total_value), 0))
        .outerjoin(original, original.id == StockMovement.reversal_of_id)
        .where(StockMovement.company_id == company_id, StockMovement.effective_at <= breaks[-1])
        .group_by(segment, StockMovement.item_id, kind)
    )
    if item_ids is not None:
        stmt = stmt.where(StockMovement.item_id.in_(item_ids))
    if entries_until:
        limited = [
            and_(StockMovement.item_id == item_id, StockMovement.entry_number <= until)
            for item_id, until in entries_until.items()
        ]
        stmt = stmt.where(or_(*limited, StockMovement.item_id.not_in(list(entries_until))))
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def loss_totals(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    breaks: list[datetime],
    expired_reason: str,
    count_labels: Mapping[str, str],
    expired: str,
    unknown: str,
) -> list[tuple[int, uuid.UUID, str, Decimal]]:
    """(segment, item, cause, R$ lost) of the `waste` lines and their reversals up to the last break
    (Inventory 71 §6). The cause is read on the original line: the declared one, the fixed reason of an
    expired lot, or the label a count writes before the text. One query: a line has one declared loss at most."""
    original = aliased(StockMovement)
    is_reversal = original.id.is_not(None)
    reason = case((is_reversal, original.reason), else_=StockMovement.reason)
    origin = case((is_reversal, original.origin), else_=StockMovement.origin)
    label = func.split_part(reason, ": ", 1)
    cause = case(
        (StockDeclaredLoss.cause.is_not(None), StockDeclaredLoss.cause),
        (reason == expired_reason, expired),
        *((and_(origin == StockOrigin.STOCK_COUNT, label == text), code) for text, code in count_labels.items()),
        else_=unknown,
    )
    segment = _segment_of(breaks)
    stmt = (
        select(segment, StockMovement.item_id, cause, func.coalesce(-func.sum(StockMovement.total_value), 0))
        .outerjoin(original, original.id == StockMovement.reversal_of_id)
        .outerjoin(StockDeclaredLoss, StockDeclaredLoss.movement_id == func.coalesce(original.id, StockMovement.id))
        .where(
            StockMovement.company_id == company_id,
            StockMovement.effective_at <= breaks[-1],
            func.coalesce(original.movement_type, StockMovement.movement_type) == MovementType.WASTE,
        )
        .group_by(segment, StockMovement.item_id, cause)
    )
    return list((await session.execute(stmt)).tuples())


async def dated_reversals(
    session: AsyncSession, *, company_id: uuid.UUID, original_after: datetime, original_until: datetime
) -> list[tuple[StockMovement, StockMovement]]:
    """(reversal, original) of the reversals dated after their original, whose original has its date
    of the fact in (original_after, original_until] (count decision 148). One query, by the
    original's date."""
    original = aliased(StockMovement)
    stmt = (
        select(StockMovement, original)
        .join(original, original.id == StockMovement.reversal_of_id)
        .where(
            StockMovement.company_id == company_id,
            original.company_id == company_id,
            original.effective_at > original_after,
            original.effective_at <= original_until,
            StockMovement.effective_at > original.effective_at,
        )
        .order_by(original.effective_at, StockMovement.entry_number)
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def set_last_counted(
    session: AsyncSession, *, company_id: uuid.UUID, values: dict[uuid.UUID, datetime | None]
) -> None:
    """Counting is not editing the item: updated_at stays (Inventory 28 §6.3)."""
    for item_id, counted_at in values.items():
        await session.execute(
            update(InventoryItem)
            .where(InventoryItem.company_id == company_id, InventoryItem.id == item_id)
            .values(last_counted_at=counted_at, updated_at=InventoryItem.updated_at)
            .execution_options(synchronize_session="fetch")
        )


async def portions_by_ids(
    session: AsyncSession, *, company_id: uuid.UUID, portion_ids: list[uuid.UUID]
) -> list[StockLotPortion]:
    if not portion_ids:
        return []
    stmt = select(StockLotPortion).where(
        StockLotPortion.company_id == company_id, StockLotPortion.id.in_(portion_ids)
    )
    return list(await session.scalars(stmt))


async def reversal_links(
    session: AsyncSession, *, company_id: uuid.UUID, movement_ids: list[uuid.UUID]
) -> dict[uuid.UUID, uuid.UUID]:
    """{original id: id of the line that reverses it}, for the originals given (at most one each)."""
    if not movement_ids:
        return {}
    stmt = select(StockMovement.reversal_of_id, StockMovement.id).where(
        StockMovement.company_id == company_id, StockMovement.reversal_of_id.in_(movement_ids)
    )
    return dict((await session.execute(stmt)).tuples().all())


async def movement_types_by_id(
    session: AsyncSession, *, company_id: uuid.UUID, movement_ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    if not movement_ids:
        return {}
    stmt = select(StockMovement.id, StockMovement.movement_type).where(
        StockMovement.company_id == company_id, StockMovement.id.in_(movement_ids)
    )
    return dict((await session.execute(stmt)).tuples().all())


async def package_names(
    session: AsyncSession, *, company_id: uuid.UUID, package_ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    if not package_ids:
        return {}
    stmt = select(InventoryItemPackage.id, InventoryItemPackage.name).where(
        InventoryItemPackage.company_id == company_id, InventoryItemPackage.id.in_(package_ids)
    )
    return dict((await session.execute(stmt)).tuples().all())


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


async def movement_types(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> set[str]:
    """Distinct ledger types of an item: "newly created" when within initial balance and reversal."""
    stmt = (
        select(StockMovement.movement_type)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == item_id)
        .distinct()
    )
    return set((await session.scalars(stmt)).all())


async def list_movements(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> list[StockMovement]:
    """Ledger of one item in ledger order (deletion snapshot)."""
    stmt = (
        select(StockMovement)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == item_id)
        .order_by(StockMovement.entry_number)
    )
    return list(await session.scalars(stmt))


async def get_package(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, package_id: uuid.UUID
) -> InventoryItemPackage | None:
    stmt = select(InventoryItemPackage).where(
        InventoryItemPackage.id == package_id,
        InventoryItemPackage.item_id == item_id,
        InventoryItemPackage.company_id == company_id,
    )
    return await session.scalar(stmt)


async def find_package_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, normalized_name: str
) -> InventoryItemPackage | None:
    stmt = select(InventoryItemPackage).where(
        InventoryItemPackage.company_id == company_id,
        InventoryItemPackage.item_id == item_id,
        InventoryItemPackage.normalized_name == normalized_name,
    )
    return await session.scalar(stmt)


async def count_packages(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(InventoryItemPackage)
        .where(InventoryItemPackage.company_id == company_id, InventoryItemPackage.item_id == item_id)
    )
    return await session.scalar(stmt) or 0


async def delete_package(session: AsyncSession, package: InventoryItemPackage) -> None:
    await session.delete(package)
    await session.flush()


async def delete_item(session: AsyncSession, item: InventoryItem) -> None:
    """Packages and ledger lines go by the database cascade: the ledger guard lets it
    through only because the item is already gone (Inventory 02 §6.4). A plain DELETE,
    so the ORM never touches the loaded packages first."""
    await session.execute(
        delete(InventoryItem).where(InventoryItem.id == item.id, InventoryItem.company_id == item.company_id)
    )
    session.expunge(item)


async def list_item_history(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, params: PaginationParams
) -> tuple[list[InventoryAuditLog], int]:
    """Entries of the item and of its packages, deleted ones included, newest first."""
    stmt = select(InventoryAuditLog).where(
        InventoryAuditLog.company_id == company_id, InventoryAuditLog.item_id == item_id
    )
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(InventoryAuditLog.created_at.desc(), InventoryAuditLog.id.desc())
    result = await session.scalars(page.limit(params.page_size).offset(params.offset))
    return list(result), total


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


# Severity of each stock level in SQL, in the same order as valuation.stock_level
# (decision 11); test_items_list case 22 keeps both in agreement.
_LEVEL_SEVERITY_FILTER = {
    StockLevelFilter.OUT_OF_STOCK: 0,
    StockLevelFilter.CRITICAL: 1,
    StockLevelFilter.LOW: 2,
    StockLevelFilter.IDEAL: 3,
    StockLevelFilter.EXCESS: 4,
    StockLevelFilter.PENDING_LIMITS: 5,
}
_BELOW_MINIMUM_MAX_SEVERITY = 2


async def list_items(
    session: AsyncSession, *, company_id: uuid.UUID, query: ListItemsQuery
) -> tuple[list[ItemRow], int]:
    """Filter, order and paginate in the database, so the level filter pages correctly."""
    latest = _latest_of_each_item(company_id)
    balance = func.coalesce(latest.c.balance_after, 0)
    severity = case(
        (or_(InventoryItem.min_stock.is_(None), InventoryItem.max_stock.is_(None)), 5),
        (balance <= 0, 0),
        (balance <= InventoryItem.min_stock * CRITICAL_RATIO, 1),
        (balance < InventoryItem.min_stock, 2),
        (balance > InventoryItem.max_stock, 4),
        else_=3,
    )

    stmt = (
        _with_category_and_group(select(InventoryItem, InventoryCategory, InventoryGroup, balance), company_id)
        .outerjoin(latest, true())
        .where(InventoryItem.company_id == company_id)
    )
    if query.search:
        name_pattern = f"%{escape_like(normalize_name(query.search))}%"
        sku_pattern = f"%{escape_like(query.search.casefold())}%"
        stmt = stmt.where(
            or_(
                InventoryItem.normalized_name.ilike(name_pattern, escape="\\"),
                InventoryItem.normalized_sku.ilike(sku_pattern, escape="\\"),
            )
        )
    if query.category_id is not None:
        stmt = stmt.where(InventoryItem.category_id == query.category_id)
    if query.group_id:
        stmt = stmt.where(InventoryItem.group_id.in_(query.group_id))
    if query.kind is not None:
        stmt = stmt.where(InventoryItem.kind == query.kind)
    if query.is_resale is not None:
        stmt = stmt.where(InventoryItem.is_resale.is_(query.is_resale))
    if query.base_unit is not None:
        stmt = stmt.where(InventoryItem.base_unit == query.base_unit)
    if query.status is ItemStatusFilter.ACTIVE:
        stmt = stmt.where(InventoryItem.is_active.is_(True))
    elif query.status is ItemStatusFilter.INACTIVE:
        stmt = stmt.where(InventoryItem.is_active.is_(False))
    if query.stock_level is StockLevelFilter.BELOW_MINIMUM:
        # valuation.is_below_minimum: an item without a minimum is never below it (F12)
        stmt = stmt.where(severity <= _BELOW_MINIMUM_MAX_SEVERITY, InventoryItem.min_stock > 0)
    elif query.stock_level is not None:
        stmt = stmt.where(severity == _LEVEL_SEVERITY_FILTER[query.stock_level])

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    active_first = case((InventoryItem.is_active, 0), else_=1)  # whatever the sort, across the pages
    if query.sort is ItemSort.STOCK_LEVEL:
        # Within a level, the lowest balance / minimum first; a zero minimum goes last
        ratio = balance / func.nullif(InventoryItem.min_stock, 0)
        order = (active_first, severity, ratio.asc().nulls_last(), InventoryItem.normalized_name, InventoryItem.id)
    else:
        order = (active_first, InventoryItem.normalized_name, InventoryItem.id)
    page = stmt.order_by(*order).limit(query.page_size).offset(query.offset)
    rows = (await session.execute(page)).tuples().all()
    return [
        ItemRow(item=item, category=category, group=group, balance=Decimal(value))
        for item, category, group, value in rows
    ], total


async def list_item_states(
    session: AsyncSession, *, company_id: uuid.UUID, kind: str | None = None, group_ids: list[uuid.UUID] | None = None
) -> list[ItemState]:
    """Every item of the company (or of one kind, or of some groups), active and inactive, for the summary."""
    stmt = select(
        InventoryItem.id,
        InventoryItem.is_active,
        InventoryItem.min_stock,
        InventoryItem.max_stock,
    ).where(InventoryItem.company_id == company_id)
    if kind is not None:
        stmt = stmt.where(InventoryItem.kind == kind)
    if group_ids:
        stmt = stmt.where(InventoryItem.group_id.in_(group_ids))
    return [ItemState(*row) for row in (await session.execute(stmt)).tuples().all()]


async def count_active_categories(
    session: AsyncSession, *, company_id: uuid.UUID, group_ids: list[uuid.UUID] | None = None
) -> int:
    """Distinct active categories linked to the groups, or to any group of the company (Inventory 47 D6)."""
    links = select(InventoryGroupCategory.category_id).where(InventoryGroupCategory.company_id == company_id)
    if group_ids:
        links = links.where(InventoryGroupCategory.group_id.in_(group_ids))
    stmt = (
        select(func.count())
        .select_from(InventoryCategory)
        .where(
            InventoryCategory.company_id == company_id,
            InventoryCategory.is_active.is_(True),
            InventoryCategory.id.in_(links),
        )
    )
    return await session.scalar(stmt) or 0


async def get_group_category_for_share(
    session: AsyncSession, *, company_id: uuid.UUID, group_id: uuid.UUID, category_id: uuid.UUID
) -> bool:
    """The link, read FOR SHARE: an unlink waits for the item write to commit (Inventory 46 §6.6)."""
    stmt = (
        select(InventoryGroupCategory.id)
        .where(
            InventoryGroupCategory.company_id == company_id,
            InventoryGroupCategory.group_id == group_id,
            InventoryGroupCategory.category_id == category_id,
        )
        .with_for_update(read=True)
    )
    return await session.scalar(stmt) is not None


# --- audit log --------------------------------------------------------------------------------


async def add_audit_log(session: AsyncSession, entry: InventoryAuditLog) -> None:
    session.add(entry)
    await session.flush()


# --- conservation modes (Inventory 16) --------------------------------------------------------


async def list_conservation_modes(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    is_active: bool | None,
    params: PaginationParams,
) -> tuple[list[ConservationMode], int]:
    stmt = select(ConservationMode).where(ConservationMode.company_id == company_id)
    if search:
        pattern = f"%{escape_like(normalize_name(search))}%"
        stmt = stmt.where(ConservationMode.normalized_name.ilike(pattern, escape="\\"))
    if is_active is not None:
        stmt = stmt.where(ConservationMode.is_active.is_(is_active))

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(
        case((ConservationMode.is_active, 0), else_=1), ConservationMode.normalized_name, ConservationMode.id
    )
    result = await session.scalars(page.limit(params.page_size).offset(params.offset))
    return list(result), total


async def list_active_conservation_modes(session: AsyncSession, *, company_id: uuid.UUID) -> list[ConservationMode]:
    stmt = (
        select(ConservationMode)
        .where(ConservationMode.company_id == company_id, ConservationMode.is_active.is_(True))
        .order_by(ConservationMode.normalized_name, ConservationMode.id)
    )
    return list(await session.scalars(stmt))


async def list_all_conservation_modes(session: AsyncSession, *, company_id: uuid.UUID) -> list[ConservationMode]:
    """Active or not, by name (Inventory 68)."""
    stmt = (
        select(ConservationMode)
        .where(ConservationMode.company_id == company_id)
        .order_by(ConservationMode.normalized_name, ConservationMode.id)
    )
    return list(await session.scalars(stmt))


async def get_conservation_mode(
    session: AsyncSession, *, company_id: uuid.UUID, mode_id: uuid.UUID, for_update: bool = False
) -> ConservationMode | None:
    stmt = select(ConservationMode).where(ConservationMode.company_id == company_id, ConservationMode.id == mode_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)  # a row read before the lock is refreshed
    return await session.scalar(stmt)


async def get_conservation_modes_by_ids(
    session: AsyncSession, *, company_id: uuid.UUID, mode_ids: list[uuid.UUID]
) -> list[ConservationMode]:
    if not mode_ids:
        return []
    stmt = select(ConservationMode).where(
        ConservationMode.company_id == company_id, ConservationMode.id.in_(mode_ids)
    )
    return list(await session.scalars(stmt))


async def count_active_conservation_modes(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    stmt = select(func.count()).where(
        ConservationMode.company_id == company_id, ConservationMode.is_active.is_(True)
    )
    return await session.scalar(stmt) or 0


async def find_conservation_mode_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> ConservationMode | None:
    stmt = select(ConservationMode).where(
        ConservationMode.company_id == company_id, ConservationMode.normalized_name == normalized_name
    )
    return await session.scalar(stmt)


async def add_conservation_mode(session: AsyncSession, mode: ConservationMode) -> ConservationMode:
    session.add(mode)
    await session.flush()
    return mode


async def insert_conservation_modes_skipping_existing(
    session: AsyncSession, *, company_id: uuid.UUID, created_by: uuid.UUID, rows: list[dict[str, object]]
) -> list[ConservationMode]:
    """Safe under concurrency: a name inserted meanwhile is simply not returned."""
    if not rows:
        return []
    stmt = (
        insert(ConservationMode)
        .values([{"company_id": company_id, "created_by": created_by, **row} for row in rows])
        .on_conflict_do_nothing(constraint=CONSERVATION_MODE_UNIQUE_NAME_CONSTRAINT)
        .returning(ConservationMode)
    )
    result = await session.scalars(stmt, execution_options={"populate_existing": True})
    return list(result)


async def delete_conservation_mode(session: AsyncSession, mode: ConservationMode) -> None:
    await session.delete(mode)
    await session.flush()


# --- lots and allocations (Inventory 17) -------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LotFigures:
    """Lots of one item, base unit: the sum of their balances and the part already expired."""

    lotted: Decimal
    expired: Decimal


@dataclass(frozen=True, slots=True)
class LotRow:
    lot: StockLot
    item: InventoryItem
    category_name: str  # the group's when the item has no category (Inventory 47 D5)


async def get_lot(
    session: AsyncSession, *, company_id: uuid.UUID, lot_id: uuid.UUID, for_update: bool = False
) -> StockLot | None:
    stmt = select(StockLot).where(StockLot.company_id == company_id, StockLot.id == lot_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)  # a row read before the lock is refreshed
    return await session.scalar(stmt)


async def get_lot_by_code(session: AsyncSession, *, company_id: uuid.UUID, code: str) -> StockLot | None:
    stmt = select(StockLot).where(StockLot.company_id == company_id, StockLot.code == code.upper())
    return await session.scalar(stmt)


async def get_lots_by_ids(
    session: AsyncSession, *, company_id: uuid.UUID, lot_ids: list[uuid.UUID]
) -> list[StockLot]:
    if not lot_ids:
        return []
    return list(await session.scalars(select(StockLot).where(StockLot.company_id == company_id, StockLot.id.in_(lot_ids))))


async def get_lot_rows(session: AsyncSession, *, company_id: uuid.UUID, lot_ids: list[uuid.UUID]) -> list[LotRow]:
    if not lot_ids:
        return []
    stmt = _with_category_and_group(
        select(StockLot, InventoryItem, CATEGORY_LABEL).join(
            InventoryItem, and_(InventoryItem.id == StockLot.item_id, InventoryItem.company_id == company_id)
        ),
        company_id,
    ).where(StockLot.company_id == company_id, StockLot.id.in_(lot_ids))
    return [LotRow(lot, item, name) for lot, item, name in (await session.execute(stmt)).tuples()]


async def lots_with_balance(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID, for_update: bool = False
) -> list[StockLot]:
    """The lots of an item with balance in PVPS order (decision 66): expiry, then production,
    then code. Uses ix_stock_lots_pvps; locked when the caller writes."""
    stmt = (
        select(StockLot)
        .where(StockLot.company_id == company_id, StockLot.item_id == item_id, StockLot.balance > 0)
        .order_by(StockLot.expires_at, StockLot.produced_at, StockLot.code)
    )
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)  # a row read before the lock is refreshed
    return list(await session.scalars(stmt))


async def valid_lots_of_items(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID], now: datetime
) -> list[StockLot]:
    """Lots with balance and not expired of several items, in PVPS order."""
    if not item_ids:
        return []
    stmt = (
        select(StockLot)
        .where(
            StockLot.company_id == company_id,
            StockLot.item_id.in_(item_ids),
            StockLot.balance > 0,
            StockLot.expires_at > now,
        )
        .order_by(StockLot.expires_at, StockLot.produced_at, StockLot.code)
    )
    return list(await session.scalars(stmt))


async def lot_figures_by_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID], now: datetime
) -> dict[uuid.UUID, LotFigures]:
    """Sum of the lots and of the expired lots per item; items without lots are absent."""
    if not item_ids:
        return {}
    expired = func.coalesce(func.sum(StockLot.balance).filter(StockLot.expires_at <= now), 0)
    stmt = (
        select(StockLot.item_id, func.sum(StockLot.balance), expired)
        .where(StockLot.company_id == company_id, StockLot.item_id.in_(item_ids), StockLot.balance > 0)
        .group_by(StockLot.item_id)
    )
    return {
        item_id: LotFigures(lotted=Decimal(lotted), expired=Decimal(gone))
        for item_id, lotted, gone in (await session.execute(stmt)).tuples()
    }


def lot_status_filter(status: str, now: datetime):
    """SQL of a lot status, with the same clock as the Python one (Inventory 17 §6.4)."""
    soon = now + timedelta(hours=EXPIRING_SOON_HOURS)
    return {
        "depleted": StockLot.balance == 0,
        "expired": and_(StockLot.balance > 0, StockLot.expires_at <= now),
        "expiring": and_(StockLot.balance > 0, StockLot.expires_at > now, StockLot.expires_at < soon),
        "valid": and_(StockLot.balance > 0, StockLot.expires_at >= soon),
    }[status]


async def list_lots(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    status: str | None,
    exclude_depleted: bool = False,
    category_id: uuid.UUID | None,
    item_id: uuid.UUID | None,
    now: datetime,
    params: PaginationParams,
) -> tuple[list[LotRow], int]:
    stmt = _with_category_and_group(
        select(StockLot, InventoryItem, CATEGORY_LABEL).join(
            InventoryItem, and_(InventoryItem.id == StockLot.item_id, InventoryItem.company_id == company_id)
        ),
        company_id,
    ).where(StockLot.company_id == company_id)
    if search:
        name_pattern = f"%{escape_like(normalize_name(search))}%"
        code_pattern = f"%{escape_like(search.upper())}%"
        stmt = stmt.where(
            or_(
                InventoryItem.normalized_name.ilike(name_pattern, escape="\\"),
                StockLot.code.ilike(code_pattern, escape="\\"),
            )
        )
    if status is not None:
        stmt = stmt.where(lot_status_filter(status, now))
    if exclude_depleted:
        stmt = stmt.where(StockLot.balance > 0)
    if category_id is not None:
        stmt = stmt.where(InventoryItem.category_id == category_id)
    if item_id is not None:
        stmt = stmt.where(StockLot.item_id == item_id)

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(StockLot.expires_at, StockLot.produced_at, StockLot.code).limit(params.page_size).offset(params.offset)
    rows = (await session.execute(page)).tuples().all()
    return [LotRow(lot, item, name) for lot, item, name in rows], total


async def count_lots_by_status(session: AsyncSession, *, company_id: uuid.UUID, now: datetime) -> dict[str, int]:
    soon = now + timedelta(hours=EXPIRING_SOON_HOURS)
    stmt = select(
        func.count().filter(StockLot.expires_at > now),
        func.count().filter(StockLot.expires_at > now, StockLot.expires_at < soon),
        func.count().filter(StockLot.expires_at <= now),
    ).where(StockLot.company_id == company_id, StockLot.balance > 0)
    valid, expiring, expired = (await session.execute(stmt)).one()
    return {"valid": valid, "expiring": expiring, "expired": expired}


async def unlotted_items_count(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Semi-prepared items whose balance is above the sum of their lots (decision 49)."""
    latest = _latest_of_each_item(company_id)
    lotted = (
        select(func.coalesce(func.sum(StockLot.balance), 0))
        .where(StockLot.company_id == company_id, StockLot.item_id == InventoryItem.id, StockLot.balance > 0)
        .scalar_subquery()
    )
    stmt = (
        select(func.count())
        .select_from(InventoryItem)
        .outerjoin(latest, true())
        .where(
            InventoryItem.company_id == company_id,
            InventoryItem.kind == "semi_prepared",
            func.coalesce(latest.c.balance_after, 0) > lotted,
        )
    )
    return await session.scalar(stmt) or 0


async def portions_of(
    session: AsyncSession, *, company_id: uuid.UUID, lot_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[StockLotPortion]]:
    """Portions by lot, by number."""
    if not lot_ids:
        return {}
    stmt = (
        select(StockLotPortion)
        .where(StockLotPortion.company_id == company_id, StockLotPortion.lot_id.in_(lot_ids))
        .order_by(StockLotPortion.lot_id, StockLotPortion.number)
    )
    portions: dict[uuid.UUID, list[StockLotPortion]] = {}
    for portion in await session.scalars(stmt):
        portions.setdefault(portion.lot_id, []).append(portion)
    return portions


async def add_lot(session: AsyncSession, lot: StockLot, portions: list[StockLotPortion]) -> StockLot:
    session.add(lot)
    await session.flush()
    for portion in portions:
        portion.lot_id = lot.id
    session.add_all(portions)
    await session.flush()
    return lot


async def add_allocations(session: AsyncSession, allocations: list[StockLotAllocation]) -> None:
    session.add_all(allocations)
    await session.flush()


async def allocations_of_movements(
    session: AsyncSession, *, company_id: uuid.UUID, movement_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[StockLotAllocation]]:
    """Allocations by ledger line, in the order they were written (one query per page)."""
    if not movement_ids:
        return {}
    stmt = (
        select(StockLotAllocation)
        .where(StockLotAllocation.company_id == company_id, StockLotAllocation.movement_id.in_(movement_ids))
        .order_by(StockLotAllocation.movement_id, StockLotAllocation.created_at, StockLotAllocation.id)
    )
    allocations: dict[uuid.UUID, list[StockLotAllocation]] = {}
    for allocation in await session.scalars(stmt):
        allocations.setdefault(allocation.movement_id, []).append(allocation)
    return allocations


async def label_exits(
    session: AsyncSession, *, company_id: uuid.UUID, portion_ids: list[uuid.UUID]
) -> list[tuple[uuid.UUID, uuid.UUID, str, str | None, str | None, uuid.UUID | None]]:
    """For each used label among `portion_ids`: (label id, id of the line that took it out, its type,
    its origin, its reason, the reading it belongs to). The line is the last allocation that names the
    label; for a label no allocation names (a discard, a whole lot), the last one that leaves its lot.
    One query."""
    if not portion_ids:
        return []
    allocation = aliased(StockLotAllocation)
    named = allocation.portion_id.is_not(None)
    stmt = (
        select(
            StockLotPortion.id,
            StockMovement.id,
            StockMovement.movement_type,
            StockMovement.origin,
            StockMovement.reason,
            StockLabelUse.id,
        )
        .join(
            allocation,
            and_(
                allocation.company_id == company_id,
                allocation.quantity < 0,
                or_(
                    allocation.portion_id == StockLotPortion.id,
                    and_(allocation.portion_id.is_(None), allocation.lot_id == StockLotPortion.lot_id),
                ),
            ),
        )
        .join(StockMovement, StockMovement.id == allocation.movement_id)
        .outerjoin(StockLabelUse, StockLabelUse.movement_id == StockMovement.id)
        .where(
            StockLotPortion.company_id == company_id,
            StockLotPortion.id.in_(portion_ids),
            StockLotPortion.status == "used",
        )
        .distinct(StockLotPortion.id)
        .order_by(StockLotPortion.id, case((named, 1), else_=0).desc(), StockMovement.entry_number.desc())
    )
    return [tuple(row) for row in (await session.execute(stmt)).all()]  # type: ignore[misc]


async def portions_touched_after(
    session: AsyncSession, *, company_id: uuid.UUID, portion_ids: list[uuid.UUID], entry_number: int
) -> set[uuid.UUID]:
    """The labels among `portion_ids` that a ledger line written after `entry_number` took out or put
    back (a loss is undone only while nothing happened to its labels, Inventory 39 §6.5)."""
    if not portion_ids:
        return set()
    stmt = (
        select(StockLotAllocation.portion_id)
        .join(StockMovement, StockMovement.id == StockLotAllocation.movement_id)
        .where(
            StockLotAllocation.company_id == company_id,
            StockLotAllocation.portion_id.in_(portion_ids),
            StockMovement.entry_number > entry_number,
        )
        .distinct()
    )
    return set(await session.scalars(stmt))


async def mode_used_by_lots(session: AsyncSession, *, company_id: uuid.UUID, mode_id: uuid.UUID) -> bool:
    stmt = select(exists().where(StockLot.company_id == company_id, StockLot.conservation_mode_id == mode_id))
    return bool(await session.scalar(stmt))


async def reference_allocations(
    session: AsyncSession, *, company_id: uuid.UUID, reference_ids: list[uuid.UUID]
) -> list[tuple[StockMovement, StockLotAllocation]]:
    """Ledger lines written for the given documents with their allocations, in ledger order."""
    if not reference_ids:
        return []
    stmt = (
        select(StockMovement, StockLotAllocation)
        .join(StockLotAllocation, StockLotAllocation.movement_id == StockMovement.id)
        .where(StockMovement.company_id == company_id, StockMovement.reference_id.in_(reference_ids))
        .order_by(StockMovement.entry_number, StockLotAllocation.created_at, StockLotAllocation.id)
    )
    return list((await session.execute(stmt)).tuples())


async def portions_for_update(
    session: AsyncSession, *, company_id: uuid.UUID, lot_id: uuid.UUID
) -> list[StockLotPortion]:
    stmt = (
        select(StockLotPortion)
        .where(StockLotPortion.company_id == company_id, StockLotPortion.lot_id == lot_id)
        .order_by(StockLotPortion.number)
        .with_for_update()
        .execution_options(populate_existing=True)  # a row read before the lock is refreshed
    )
    return list(await session.scalars(stmt))


# --- labels and history of a lot (Inventory 19) ----------------------------------------------


@dataclass(frozen=True, slots=True)
class PrintSummary:
    count: int
    last_at: datetime | None
    last_by: str | None


async def label_prints_summary(
    session: AsyncSession, *, company_id: uuid.UUID, lot_id: uuid.UUID
) -> dict[uuid.UUID, PrintSummary]:
    """Count and last print of each portion of a lot (one query)."""
    last = (
        select(StockLotLabelPrint.portion_id, StockLotLabelPrint.printed_at, StockLotLabelPrint.printed_by_name)
        .where(StockLotLabelPrint.company_id == company_id, StockLotLabelPrint.lot_id == lot_id)
        .order_by(StockLotLabelPrint.portion_id, StockLotLabelPrint.printed_at.desc(), StockLotLabelPrint.id.desc())
        .distinct(StockLotLabelPrint.portion_id)
        .subquery()
    )
    counts = (
        select(StockLotLabelPrint.portion_id, func.count().label("total"))
        .where(StockLotLabelPrint.company_id == company_id, StockLotLabelPrint.lot_id == lot_id)
        .group_by(StockLotLabelPrint.portion_id)
        .subquery()
    )
    stmt = select(counts.c.portion_id, counts.c.total, last.c.printed_at, last.c.printed_by_name).join(
        last, last.c.portion_id == counts.c.portion_id
    )
    return {
        portion_id: PrintSummary(count=total, last_at=at, last_by=by)
        for portion_id, total, at, by in (await session.execute(stmt)).all()
    }


async def add_label_prints(session: AsyncSession, rows: list[StockLotLabelPrint]) -> None:
    session.add_all(rows)
    await session.flush()


async def lot_movements(
    session: AsyncSession, *, company_id: uuid.UUID, lot_id: uuid.UUID, params: PaginationParams
) -> tuple[list[tuple[StockMovement, Decimal, Decimal]], int]:
    """(line, quantity of this lot, running balance of the lot) newest first. The running sum is
    in ledger order (entry_number), over the allocations of the lot (ix_stock_lot_allocations_lot)."""
    running = (
        select(
            StockLotAllocation.movement_id,
            StockLotAllocation.quantity,
            func.sum(StockLotAllocation.quantity)
            .over(order_by=(StockMovement.entry_number, StockLotAllocation.id))
            .label("balance_after"),
            StockMovement.entry_number,
        )
        .join(StockMovement, StockMovement.id == StockLotAllocation.movement_id)
        .where(StockLotAllocation.company_id == company_id, StockLotAllocation.lot_id == lot_id)
        .subquery()
    )
    total = await session.scalar(select(func.count()).select_from(running)) or 0
    stmt = (
        select(StockMovement, running.c.quantity, running.c.balance_after)
        .join(running, running.c.movement_id == StockMovement.id)
        .order_by(running.c.entry_number.desc())
        .limit(params.page_size)
        .offset(params.offset)
    )
    rows = (await session.execute(stmt)).all()
    return [(movement, Decimal(quantity), Decimal(balance)) for movement, quantity, balance in rows], total


async def lot_input_lines(
    session: AsyncSession, *, company_id: uuid.UUID, reference_id: uuid.UUID
) -> list[tuple[StockMovement, InventoryItem, str]]:
    """The Saídas written for the order that made the lot, and what came back of the labels read in
    it, with their items and category names, in ledger order."""
    stmt = (
        _with_category_and_group(
            select(StockMovement, InventoryItem, CATEGORY_LABEL).join(
                InventoryItem, and_(InventoryItem.id == StockMovement.item_id, InventoryItem.company_id == company_id)
            ),
            company_id,
        )
        .where(
            StockMovement.company_id == company_id,
            StockMovement.reference_id == reference_id,
            StockMovement.movement_type.in_((MovementType.PRODUCTION_USE, MovementType.LABEL_RETURN)),
        )
        .order_by(StockMovement.entry_number)
    )
    return [(m, i, c) for m, i, c in (await session.execute(stmt)).all()]


# --- label readings (Inventory 30) -------------------------------------------------------------


async def add_label_use(session: AsyncSession, use: StockLabelUse) -> StockLabelUse:
    session.add(use)
    await session.flush()
    await session.refresh(use)  # created_at comes from the database
    return use


async def add_label_return(session: AsyncSession, entry: StockLabelReturn) -> StockLabelReturn:
    session.add(entry)
    await session.flush()
    await session.refresh(entry)
    return entry


async def add_portion(session: AsyncSession, portion: StockLotPortion) -> StockLotPortion:
    session.add(portion)
    await session.flush()
    return portion


async def get_label_use(
    session: AsyncSession, *, company_id: uuid.UUID, use_id: uuid.UUID, for_update: bool = False
) -> StockLabelUse | None:
    stmt = select(StockLabelUse).where(StockLabelUse.company_id == company_id, StockLabelUse.id == use_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def last_use_of_portion(
    session: AsyncSession, *, company_id: uuid.UUID, portion_id: uuid.UUID
) -> StockLabelUse | None:
    stmt = (
        select(StockLabelUse)
        .where(StockLabelUse.company_id == company_id, StockLabelUse.portion_id == portion_id)
        .order_by(StockLabelUse.created_at.desc(), StockLabelUse.id.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


async def last_uses_of_portions(
    session: AsyncSession, *, company_id: uuid.UUID, portion_ids: list[uuid.UUID]
) -> dict[uuid.UUID, uuid.UUID]:
    """Label -> its latest reading."""
    if not portion_ids:
        return {}
    stmt = (
        select(StockLabelUse.portion_id, StockLabelUse.id)
        .where(StockLabelUse.company_id == company_id, StockLabelUse.portion_id.in_(portion_ids))
        .distinct(StockLabelUse.portion_id)
        .order_by(StockLabelUse.portion_id, StockLabelUse.created_at.desc(), StockLabelUse.id.desc())
    )
    return dict((await session.execute(stmt)).tuples().all())


async def open_uses_of_portion(
    session: AsyncSession, *, company_id: uuid.UUID, portion_id: uuid.UUID, limit: int
) -> list[StockLabelUse]:
    """Readings whose ledger line was not reversed, newest first (the admin reverses from there)."""
    reversal = aliased(StockMovement)
    stmt = (
        select(StockLabelUse)
        .where(
            StockLabelUse.company_id == company_id,
            StockLabelUse.portion_id == portion_id,
            ~exists().where(reversal.company_id == company_id, reversal.reversal_of_id == StockLabelUse.movement_id),
        )
        .order_by(StockLabelUse.created_at.desc(), StockLabelUse.id.desc())
        .limit(limit)
    )
    return list(await session.scalars(stmt))


async def label_uses_of_lot(
    session: AsyncSession, *, company_id: uuid.UUID, lot_id: uuid.UUID, params: PaginationParams
) -> tuple[list[StockLabelUse], int]:
    stmt = select(StockLabelUse).where(StockLabelUse.company_id == company_id, StockLabelUse.lot_id == lot_id)
    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(StockLabelUse.created_at.desc(), StockLabelUse.id.desc()).limit(params.page_size).offset(params.offset)
    return list(await session.scalars(page)), total


async def returns_of_uses(
    session: AsyncSession, *, company_id: uuid.UUID, use_ids: list[uuid.UUID]
) -> list[StockLabelReturn]:
    """Oldest first."""
    if not use_ids:
        return []
    stmt = (
        select(StockLabelReturn)
        .where(StockLabelReturn.company_id == company_id, StockLabelReturn.use_id.in_(use_ids))
        .order_by(StockLabelReturn.created_at, StockLabelReturn.id)
    )
    return list(await session.scalars(stmt))


async def uses_of_references(
    session: AsyncSession, *, company_id: uuid.UUID, reference_ids: list[uuid.UUID]
) -> list[StockLabelUse]:
    if not reference_ids:
        return []
    stmt = (
        select(StockLabelUse)
        .where(StockLabelUse.company_id == company_id, StockLabelUse.reference_id.in_(reference_ids))
        .order_by(StockLabelUse.created_at, StockLabelUse.id)
    )
    return list(await session.scalars(stmt))


async def lot_of_reference(
    session: AsyncSession, *, company_id: uuid.UUID, reference_id: uuid.UUID, for_update: bool = False
) -> StockLot | None:
    """The lot a document made; none before its completion."""
    stmt = select(StockLot).where(StockLot.company_id == company_id, StockLot.reference_id == reference_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def unseen_expiry_alerts(
    session: AsyncSession, *, company_id: uuid.UUID
) -> list[tuple[StockLabelUse, StockLabelUse]]:
    """(reading, the reading it corrects), oldest first."""
    corrected = aliased(StockLabelUse)
    stmt = (
        select(StockLabelUse, corrected)
        .join(corrected, corrected.id == StockLabelUse.corrects_use_id)
        .where(
            StockLabelUse.company_id == company_id,
            StockLabelUse.expiry_alert.is_(True),
            StockLabelUse.alert_seen_at.is_(None),
        )
        .order_by(StockLabelUse.created_at, StockLabelUse.id)
    )
    return [(use, other) for use, other in (await session.execute(stmt)).tuples().all()]


async def labels_in_stock(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> list[tuple[StockLot, StockLotPortion]]:
    """Labels of the lots with balance, stored or waiting for their print, by expiry, lot and number."""
    if not item_ids:
        return []
    stmt = (
        select(StockLot, StockLotPortion)
        .join(StockLotPortion, StockLotPortion.lot_id == StockLot.id)
        .where(
            StockLot.company_id == company_id,
            StockLotPortion.company_id == company_id,
            StockLot.item_id.in_(item_ids),
            StockLot.balance > 0,
            StockLotPortion.status.in_((PortionStatus.STORED, PortionStatus.LABEL_PENDING)),
        )
        .order_by(StockLot.expires_at, StockLot.code, StockLotPortion.number)
        .execution_options(populate_existing=True)
    )
    return [(lot, portion) for lot, portion in (await session.execute(stmt)).tuples().all()]


async def last_return_names(
    session: AsyncSession, *, company_id: uuid.UUID, portion_ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    """Who returned each label last (returns only, not leftovers)."""
    if not portion_ids:
        return {}
    stmt = (
        select(StockLabelUse.portion_id, StockLabelReturn.actor_name)
        .join(StockLabelUse, StockLabelUse.id == StockLabelReturn.use_id)
        .where(
            StockLabelReturn.company_id == company_id,
            StockLabelUse.portion_id.in_(portion_ids),
            StockLabelReturn.kind == "return",
        )
        .distinct(StockLabelUse.portion_id)
        .order_by(StockLabelUse.portion_id, StockLabelReturn.created_at.desc())
    )
    return dict((await session.execute(stmt)).tuples().all())


# --- declared losses (Inventory 29) --------------------------------------------------------------


async def add_declared_loss(session: AsyncSession, loss: StockDeclaredLoss) -> StockDeclaredLoss:
    session.add(loss)
    await session.flush()
    await session.refresh(loss)  # created_at comes from the database
    return loss


async def uses_of_movements(
    session: AsyncSession, *, company_id: uuid.UUID, movement_ids: list[uuid.UUID]
) -> dict[uuid.UUID, StockLabelUse]:
    if not movement_ids:
        return {}
    stmt = select(StockLabelUse).where(StockLabelUse.company_id == company_id, StockLabelUse.movement_id.in_(movement_ids))
    return {use.movement_id: use for use in await session.scalars(stmt)}


async def returns_of_movements(
    session: AsyncSession, *, company_id: uuid.UUID, movement_ids: list[uuid.UUID]
) -> dict[uuid.UUID, StockLabelReturn]:
    if not movement_ids:
        return {}
    stmt = select(StockLabelReturn).where(
        StockLabelReturn.company_id == company_id, StockLabelReturn.movement_id.in_(movement_ids)
    )
    return {entry.movement_id: entry for entry in await session.scalars(stmt)}


async def get_label_uses(
    session: AsyncSession, *, company_id: uuid.UUID, use_ids: list[uuid.UUID]
) -> dict[uuid.UUID, StockLabelUse]:
    if not use_ids:
        return {}
    stmt = select(StockLabelUse).where(StockLabelUse.company_id == company_id, StockLabelUse.id.in_(use_ids))
    return {use.id: use for use in await session.scalars(stmt)}


@dataclass(frozen=True, slots=True)
class LastPurchaseRow:
    item_id: uuid.UUID
    unit_cost: Decimal
    received_at: datetime
    quantity: Decimal  # base units, of the same Entrada (Inventory 55 Revision 3)
    supplier_id: uuid.UUID | None  # the latest Entrada with a supplier, maybe an older line


async def last_purchases(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID]
) -> list[LastPurchaseRow]:
    """The latest Entrada not reversed of each item, by ledger order (Inventory 55 §6.2), and the
    supplier of the latest one that had a supplier. Two queries, whatever the number of items."""
    if not item_ids:
        return []
    reversal = aliased(StockMovement)
    base = (
        select(
            StockMovement.item_id,
            StockMovement.unit_cost,
            StockMovement.effective_at,
            StockMovement.supplier_id,
            StockMovement.quantity,
        )
        .where(
            StockMovement.company_id == company_id,
            StockMovement.item_id.in_(list(item_ids)),
            StockMovement.movement_type == "purchase",
            ~exists().where(reversal.reversal_of_id == StockMovement.id),
        )
        .distinct(StockMovement.item_id)
        .order_by(StockMovement.item_id, StockMovement.entry_number.desc())
    )
    latest = (await session.execute(base)).tuples().all()
    with_supplier = (await session.execute(base.where(StockMovement.supplier_id.is_not(None)))).tuples().all()
    suppliers = {row[0]: row[3] for row in with_supplier}
    return [
        LastPurchaseRow(item_id, cost, at, quantity, suppliers.get(item_id)) for item_id, cost, at, _, quantity in latest
    ]


@dataclass(frozen=True, slots=True)
class PurchaseTotalRow:
    segment: int
    item_id: uuid.UUID
    supplier_id: uuid.UUID | None
    received_value: Decimal
    priced_value: Decimal
    priced_quantity: Decimal  # base units
    purchases: int  # the Entradas behind priced_*


async def purchase_totals(
    session: AsyncSession, *, company_id: uuid.UUID, breaks: list[datetime]
) -> list[PurchaseTotalRow]:
    """The Entradas and their reversals up to the last break, by segment, item and supplier (Inventory 67
    §6.1). A reversal counts in the segment of its own date, with the supplier of its original (it has
    none). An Entrada reversed at any time gives no price. One query."""
    original, reversal = aliased(StockMovement), aliased(StockMovement)
    segment = _segment_of(breaks)
    supplier = func.coalesce(original.supplier_id, StockMovement.supplier_id)
    never_reversed = and_(StockMovement.movement_type == MovementType.PURCHASE, reversal.id.is_(None))
    stmt = (
        select(
            segment,
            StockMovement.item_id,
            supplier,
            func.coalesce(func.sum(StockMovement.total_value), 0),
            func.coalesce(func.sum(StockMovement.total_value).filter(never_reversed), 0),
            func.coalesce(func.sum(StockMovement.quantity).filter(never_reversed), 0),
            func.count().filter(never_reversed),
        )
        .outerjoin(original, original.id == StockMovement.reversal_of_id)
        .outerjoin(reversal, reversal.reversal_of_id == StockMovement.id)  # one at most: no line repeats
        .where(
            StockMovement.company_id == company_id,
            StockMovement.effective_at <= breaks[-1],
            func.coalesce(original.movement_type, StockMovement.movement_type) == MovementType.PURCHASE,
        )
        .group_by(segment, StockMovement.item_id, supplier)
    )
    return [PurchaseTotalRow(*row) for row in (await session.execute(stmt)).tuples()]


@dataclass(frozen=True, slots=True)
class RecentPurchaseRow:
    item_id: uuid.UUID
    unit_cost: Decimal
    quantity: Decimal  # base units
    received_at: datetime
    entry_number: int


async def recent_purchases(
    session: AsyncSession, *, company_id: uuid.UUID, per_item: int
) -> list[RecentPurchaseRow]:
    """The `per_item` latest Entradas never reversed of each item ever bought, by the date of the fact and
    then by the ledger (Inventory 72 §6). One query."""
    reversal = aliased(StockMovement)
    place = func.row_number().over(
        partition_by=StockMovement.item_id, order_by=(StockMovement.effective_at.desc(), StockMovement.entry_number.desc())
    )
    ranked = (
        select(
            StockMovement.item_id, StockMovement.unit_cost, StockMovement.quantity, StockMovement.effective_at,
            StockMovement.entry_number, place.label("place"),
        )
        .where(
            StockMovement.company_id == company_id,
            StockMovement.movement_type == MovementType.PURCHASE,
            ~exists().where(reversal.reversal_of_id == StockMovement.id),
        )
        .subquery()
    )  # fmt: skip
    columns = [ranked.c[name] for name in ("item_id", "unit_cost", "quantity", "effective_at", "entry_number")]
    rows = await session.execute(select(*columns).where(ranked.c.place <= per_item))
    return [RecentPurchaseRow(*row) for row in rows.tuples()]


@dataclass(frozen=True, slots=True)
class SupplierLastPurchaseRow:
    item_id: uuid.UUID
    supplier_id: uuid.UUID | None
    unit_cost: Decimal
    quantity: Decimal  # base units
    received_at: datetime
    entry_number: int


async def supplier_last_purchases(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: Collection[uuid.UUID], until: datetime
) -> list[SupplierLastPurchaseRow]:
    """The latest Entrada never reversed of each item from each supplier, "without" included, by the date
    of the fact up to `until` (Inventory 67 §6.2). One query."""
    reversal = aliased(StockMovement)
    stmt = (
        select(
            StockMovement.item_id,
            StockMovement.supplier_id,
            StockMovement.unit_cost,
            StockMovement.quantity,
            StockMovement.effective_at,
            StockMovement.entry_number,
        )
        .where(
            StockMovement.company_id == company_id,
            StockMovement.item_id.in_(list(item_ids)),
            StockMovement.movement_type == MovementType.PURCHASE,
            StockMovement.effective_at <= until,
            ~exists().where(reversal.reversal_of_id == StockMovement.id),
        )
        .distinct(StockMovement.item_id, StockMovement.supplier_id)
        .order_by(
            StockMovement.item_id,
            StockMovement.supplier_id,
            StockMovement.effective_at.desc(),
            StockMovement.entry_number.desc(),
        )
    )
    return [SupplierLastPurchaseRow(*row) for row in (await session.execute(stmt)).tuples()]
