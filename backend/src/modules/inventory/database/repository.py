"""Queries and writes of the inventory module. Every function filters by company_id
and none of them commits: the transaction belongs to the use case."""

import re
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import Lateral, Text, and_, case, cast, delete, exists, func, literal, or_, select, true, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from src.core.schemas import PaginationParams
from src.modules.inventory.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    CONSERVATION_MODE_UNIQUE_NAME_CONSTRAINT,
    ConservationMode,
    InventoryAuditLog,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    StockSeparation,
    StockLabelReturn,
    StockLabelUse,
    StockLotLabelPrint,
    InventoryCategory,
    InventoryItem,
    InventoryItemPackage,
    MovementType,
    PortionStatus,
    ReservationStatus,
    StockDeclaredLoss,
    StockMovement,
    StockOrigin,
    StockReservation,
)
from src.modules.inventory.constants import CRITICAL_RATIO, EXPIRED_LOSS_REASON, EXPIRING_SOON_HOURS
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.declared_losses import ListLossesQuery
from src.modules.inventory.schemas.items import (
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


@dataclass(frozen=True, slots=True)
class LedgerRow:
    """A ledger line with its item and the item's category."""

    movement: StockMovement
    item: InventoryItem
    category: InventoryCategory


@dataclass(frozen=True, slots=True)
class ItemRow:
    """An item of the list page with its category and ledger balance (base unit)."""

    item: InventoryItem
    category: InventoryCategory
    balance: Decimal


@dataclass(frozen=True, slots=True)
class ItemState:
    """What the summary needs of an item (min_stock and max_stock in the base unit)."""

    id: uuid.UUID
    is_active: bool
    min_stock: Decimal
    max_stock: Decimal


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


async def get_items_by_ids(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID], with_category: bool = False
) -> list[InventoryItem]:
    """Items of the company among the ids; unknown ids and other companies' are left out. With
    `with_category`, the category comes in one more query for the whole batch."""
    stmt = (
        select(InventoryItem)
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
        .execution_options(populate_existing=True)
    )
    if with_category:
        stmt = stmt.options(selectinload(InventoryItem.category))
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
        select(StockMovement.balance_after, StockMovement.average_cost_after)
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


async def get_stock_snapshots(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, StockSnapshot]:
    """Balance and moving average of each item from its last line (balance_after), and the
    last purchase cost. Items without movements get a zero balance and no cost."""
    if not item_ids:
        return {}
    in_company = and_(StockMovement.company_id == company_id, StockMovement.item_id.in_(item_ids))

    latest = _latest_of_each_item(company_id)
    lasts = (
        select(InventoryItem.id, latest.c.balance_after, latest.c.average_cost_after)
        .outerjoin(latest, true())
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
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

    rows = (await session.execute(lasts)).tuples()
    latest_by_item = {item_id: (balance, average) for item_id, balance, average in rows}
    last_by_item = dict((await session.execute(last_purchases)).tuples().all())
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
    """(entry_number, balance_after, average_cost_after) of the last ledger line of each item,
    read in ONE statement so the three values belong to the same line. Items of the company
    without lines map to (0, 0, None); ids of other companies are absent."""
    if not item_ids:
        return {}
    latest = (
        select(StockMovement.entry_number, StockMovement.balance_after, StockMovement.average_cost_after)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == InventoryItem.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .lateral("latest_marker")
    )
    stmt = (
        select(InventoryItem.id, latest.c.entry_number, latest.c.balance_after, latest.c.average_cost_after)
        .outerjoin(latest, true())
        .where(InventoryItem.company_id == company_id, InventoryItem.id.in_(item_ids))
    )
    return {
        item_id: (entry or 0, balance if balance is not None else Decimal(0), cost)
        for item_id, entry, balance, cost in (await session.execute(stmt)).all()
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
    """Active items of the company, optionally in the categories, by category name, item name
    and id. The category join is always made: the order depends on it."""
    stmt = (
        select(InventoryItem.id)
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(
            InventoryItem.company_id == company_id,
            InventoryCategory.company_id == company_id,
            InventoryItem.is_active.is_(True),
        )
        .order_by(InventoryCategory.normalized_name, InventoryItem.normalized_name, InventoryItem.id)
        .limit(limit)
    )
    if category_ids is not None:
        stmt = stmt.where(InventoryItem.category_id.in_(category_ids))
    return list(await session.scalars(stmt))


async def list_countable_item_ids(session: AsyncSession, *, company_id: uuid.UUID, limit: int) -> list[uuid.UUID]:
    """Active items, and the inactive ones with a balance, by category name, item name and id."""
    balance = (
        select(StockMovement.balance_after)
        .where(StockMovement.company_id == company_id, StockMovement.item_id == InventoryItem.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .correlate(InventoryItem)
        .scalar_subquery()
    )
    stmt = (
        select(InventoryItem.id)
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(
            InventoryItem.company_id == company_id,
            InventoryCategory.company_id == company_id,
            or_(InventoryItem.is_active, balance > 0),
        )
        .order_by(InventoryCategory.normalized_name, InventoryItem.normalized_name, InventoryItem.id)
        .limit(limit)
    )
    return list(await session.scalars(stmt))


async def get_ledger_rows(
    session: AsyncSession, *, company_id: uuid.UUID, movement_ids: list[uuid.UUID]
) -> list[LedgerRow]:
    """Lines of the company by id, with item and category, in ledger order."""
    if not movement_ids:
        return []
    stmt = (
        select(StockMovement, InventoryItem, InventoryCategory)
        .join(InventoryItem, and_(InventoryItem.id == StockMovement.item_id, InventoryItem.company_id == company_id))
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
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


async def ledger_for_replay(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[ReplayLine]:
    """Every line of the item in ledger order, with "already reversed" (Transactions 04 §6.3)."""
    reversal = aliased(StockMovement)
    stmt = (
        select(
            StockMovement.id,
            StockMovement.movement_type,
            StockMovement.quantity,
            StockMovement.total_value,
            StockMovement.reversal_of_id,
            exists().where(reversal.reversal_of_id == StockMovement.id),
        )
        .where(StockMovement.company_id == company_id, StockMovement.item_id == item_id)
        .order_by(StockMovement.entry_number)
    )
    return [ReplayLine(*row) for row in (await session.execute(stmt)).tuples().all()]


# A code term: 4 to 8 hex characters, with an optional "MV-" (decision 29)
CODE_TERM = re.compile(r"^(?:mv-)?([0-9a-f]{4,8})$", re.IGNORECASE)


async def list_ledger(
    session: AsyncSession, *, company_id: uuid.UUID, query: ListMovementsQuery
) -> tuple[list[LedgerRow], int]:
    """Lines of the company with item and category, newest first (entry_number)."""
    stmt = (
        select(StockMovement, InventoryItem, InventoryCategory)
        .join(InventoryItem, and_(InventoryItem.id == StockMovement.item_id, InventoryItem.company_id == company_id))
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(StockMovement.company_id == company_id)
    )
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
    page = stmt.order_by(StockMovement.entry_number.desc()).limit(query.page_size).offset(query.offset)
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
    date, in the type of the original (decision 27); base unit change reversals are not counted."""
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
    reversals = (
        select(func.count())
        .select_from(StockMovement)
        .join(original, original.id == StockMovement.reversal_of_id)
        .where(
            in_period,
            StockMovement.movement_type == MovementType.REVERSAL,
            original.movement_type != MovementType.INITIAL_BALANCE,
            StockMovement.origin.is_(None),  # a posting reversal writes many lines: not a user reversal
        )
    )
    totals = dict((await session.execute(sums)).tuples().all())
    return totals, await session.scalar(reversals) or 0


# --- validated counts (Inventory 28) ------------------------------------------------------------


_COUNT_TYPES = (MovementType.COUNT_CONSUMPTION, MovementType.COUNT_SURPLUS)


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
    """(line, already reversed) of each item written after its marker, in ledger order."""
    if not markers:
        return []
    reversal = aliased(StockMovement)
    newer = or_(
        *(and_(StockMovement.item_id == item_id, StockMovement.entry_number > entry) for item_id, entry in markers.items())
    )
    stmt = (
        select(StockMovement, exists().where(reversal.reversal_of_id == StockMovement.id))
        .where(StockMovement.company_id == company_id, newer)
        .order_by(StockMovement.entry_number)
    )
    return [(movement, reversed_) for movement, reversed_ in (await session.execute(stmt)).all()]


async def ledger_totals(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    entries: dict[uuid.UUID, tuple[int, int]] | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> list[tuple[uuid.UUID, str, bool, Decimal, Decimal]]:
    """(item, type, is a reversal, quantity, value) summed. A reversal takes the type of its
    original. Filter by entry range per item ((after, until]) or by date of the fact ((start, end])."""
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
    if end is not None:
        stmt = stmt.where(StockMovement.effective_at <= end)
    if start is not None:
        stmt = stmt.where(StockMovement.effective_at > start)
    return [tuple(row) for row in (await session.execute(stmt)).all()]


async def daily_ledger_totals(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    start: datetime | None,
    end: datetime,
    timezone: str,
    day_start_hour: int,
    breaks: list[datetime],
) -> list[tuple[int, date, str, Decimal]]:
    """(segment, operational day, type, value) summed, for the lines with their date of the fact in
    (start, end], purchases and initial balances (and their reversals) left out. A reversal takes
    the type of its original. The segment is how many breaks come before the line."""
    original = aliased(StockMovement)
    kind = func.coalesce(original.movement_type, StockMovement.movement_type)
    day = func.date(func.timezone(timezone, StockMovement.effective_at) - timedelta(hours=day_start_hour))
    segment = case(
        *((StockMovement.effective_at <= moment, index) for index, moment in enumerate(sorted(breaks))),
        else_=len(breaks),
    ) if breaks else literal(0)
    stmt = (
        select(segment, day, kind, func.coalesce(func.sum(StockMovement.total_value), 0))
        .outerjoin(original, original.id == StockMovement.reversal_of_id)
        .where(
            StockMovement.company_id == company_id,
            StockMovement.effective_at <= end,
            kind.not_in([MovementType.PURCHASE.value, MovementType.INITIAL_BALANCE.value]),
        )
        .group_by(segment, day, kind)
    )
    if start is not None:
        stmt = stmt.where(StockMovement.effective_at > start)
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


async def current_initial_balance(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> StockMovement | None:
    """The latest initial balance of the item that no reversal points to."""
    reversal = aliased(StockMovement)
    stmt = (
        select(StockMovement)
        .where(
            StockMovement.company_id == company_id,
            StockMovement.item_id == item_id,
            StockMovement.movement_type == MovementType.INITIAL_BALANCE,
            ~exists().where(reversal.reversal_of_id == StockMovement.id),
        )
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
    )
    return await session.scalar(stmt)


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
}
_BELOW_MINIMUM_MAX_SEVERITY = 2


async def list_items(
    session: AsyncSession, *, company_id: uuid.UUID, query: ListItemsQuery
) -> tuple[list[ItemRow], int]:
    """Filter, order and paginate in the database, so the level filter pages correctly."""
    latest = _latest_of_each_item(company_id)
    balance = func.coalesce(latest.c.balance_after, 0)
    severity = case(
        (balance <= 0, 0),
        (balance <= InventoryItem.min_stock * CRITICAL_RATIO, 1),
        (balance < InventoryItem.min_stock, 2),
        (balance > InventoryItem.max_stock, 4),
        else_=3,
    )

    stmt = (
        select(InventoryItem, InventoryCategory, balance)
        .join(
            InventoryCategory,
            and_(
                InventoryCategory.id == InventoryItem.category_id,
                InventoryCategory.company_id == company_id,
            ),
        )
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
        stmt = stmt.where(severity <= _BELOW_MINIMUM_MAX_SEVERITY)
    elif query.stock_level is not None:
        stmt = stmt.where(severity == _LEVEL_SEVERITY_FILTER[query.stock_level])

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    if query.sort is ItemSort.STOCK_LEVEL:
        # Within a level, the lowest balance / minimum first; a zero minimum goes last
        ratio = balance / func.nullif(InventoryItem.min_stock, 0)
        order = (severity, ratio.asc().nulls_last(), InventoryItem.normalized_name, InventoryItem.id)
    else:
        order = (InventoryItem.normalized_name, InventoryItem.id)
    page = stmt.order_by(*order).limit(query.page_size).offset(query.offset)
    rows = (await session.execute(page)).tuples().all()
    return [ItemRow(item=item, category=category, balance=Decimal(value)) for item, category, value in rows], total


async def list_item_states(
    session: AsyncSession, *, company_id: uuid.UUID, kind: str | None = None
) -> list[ItemState]:
    """Every item of the company (or of one kind), active and inactive, for the summary."""
    stmt = select(
        InventoryItem.id,
        InventoryItem.is_active,
        InventoryItem.min_stock,
        InventoryItem.max_stock,
    ).where(InventoryItem.company_id == company_id)
    if kind is not None:
        stmt = stmt.where(InventoryItem.kind == kind)
    return [ItemState(*row) for row in (await session.execute(stmt)).tuples().all()]


async def count_active_categories(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    stmt = (
        select(func.count())
        .select_from(InventoryCategory)
        .where(InventoryCategory.company_id == company_id, InventoryCategory.is_active.is_(True))
    )
    return await session.scalar(stmt) or 0


# --- audit log --------------------------------------------------------------------------------


async def add_audit_log(session: AsyncSession, entry: InventoryAuditLog) -> None:
    session.add(entry)
    await session.flush()


# --- reservations (Inventory 14) --------------------------------------------------------------


async def reserved_by_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    """Sum of the active reservations of each item, base unit; items without any are left out."""
    if not item_ids:
        return {}
    stmt = (
        select(StockReservation.item_id, func.sum(StockReservation.quantity))
        .where(
            StockReservation.company_id == company_id,
            StockReservation.item_id.in_(item_ids),
            StockReservation.status == ReservationStatus.ACTIVE,
        )
        .group_by(StockReservation.item_id)
    )
    return dict((await session.execute(stmt)).tuples().all())


async def active_reservations(
    session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID
) -> list[StockReservation]:
    """Active reservations of an item, oldest first."""
    stmt = (
        select(StockReservation)
        .where(
            StockReservation.company_id == company_id,
            StockReservation.item_id == item_id,
            StockReservation.status == ReservationStatus.ACTIVE,
        )
        .order_by(StockReservation.created_at, StockReservation.id)
    )
    return list(await session.scalars(stmt))


async def reservations_of(
    session: AsyncSession, *, company_id: uuid.UUID, reference_id: uuid.UUID
) -> list[StockReservation]:
    """Active reservations of a document, by item id (Transactions 11)."""
    stmt = (
        select(StockReservation)
        .where(
            StockReservation.company_id == company_id,
            StockReservation.reference_id == reference_id,
            StockReservation.status == ReservationStatus.ACTIVE,
        )
        .order_by(StockReservation.item_id)
    )
    return list(await session.scalars(stmt))


async def add_reservations(session: AsyncSession, reservations: list[StockReservation]) -> None:
    session.add_all(reservations)
    await session.flush()


async def settle_reservations(
    session: AsyncSession, *, company_id: uuid.UUID, reference_id: uuid.UUID, status: ReservationStatus
) -> int:
    """Releases or consumes the active reservations of a document; returns how many."""
    stmt = (
        update(StockReservation)
        .where(
            StockReservation.company_id == company_id,
            StockReservation.reference_id == reference_id,
            StockReservation.status == ReservationStatus.ACTIVE,
        )
        .values(status=status, settled_at=func.now(), updated_at=func.now())
        .execution_options(synchronize_session=False)
    )
    result = await session.execute(stmt)
    return result.rowcount


async def has_reservations(session: AsyncSession, *, company_id: uuid.UUID, item_id: uuid.UUID) -> bool:
    """Any reservation of the item, whatever its status."""
    stmt = select(
        exists().where(StockReservation.company_id == company_id, StockReservation.item_id == item_id)
    )
    return bool(await session.scalar(stmt))


async def reference_has_reservations(
    session: AsyncSession, *, company_id: uuid.UUID, reference_ids: list[uuid.UUID]
) -> bool:
    """Whether any of the documents already reserved stock, in any status."""
    stmt = select(
        exists().where(
            StockReservation.company_id == company_id, StockReservation.reference_id.in_(reference_ids)
        )
    )
    return bool(await session.scalar(stmt))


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
    category: InventoryCategory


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
    stmt = (
        select(StockLot, InventoryItem, InventoryCategory)
        .join(InventoryItem, InventoryItem.id == StockLot.item_id)
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(StockLot.company_id == company_id, StockLot.id.in_(lot_ids))
    )
    return [LotRow(lot, item, category) for lot, item, category in (await session.execute(stmt)).tuples()]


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
    category_id: uuid.UUID | None,
    item_id: uuid.UUID | None,
    now: datetime,
    params: PaginationParams,
) -> tuple[list[LotRow], int]:
    stmt = (
        select(StockLot, InventoryItem, InventoryCategory)
        .join(InventoryItem, and_(InventoryItem.id == StockLot.item_id, InventoryItem.company_id == company_id))
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(StockLot.company_id == company_id)
    )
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
    if category_id is not None:
        stmt = stmt.where(InventoryItem.category_id == category_id)
    if item_id is not None:
        stmt = stmt.where(StockLot.item_id == item_id)

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(StockLot.expires_at, StockLot.produced_at, StockLot.code).limit(params.page_size).offset(params.offset)
    rows = (await session.execute(page)).tuples().all()
    return [LotRow(lot, item, category) for lot, item, category in rows], total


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


# --- separation (Inventory 18) -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SeparatedFigures:
    """What is separated of one item (active separations), base unit."""

    total: Decimal
    valid: Decimal  # unlotted or in a lot not expired
    expired: Decimal  # in expired lots
    unlotted: Decimal
    by_lot: dict[uuid.UUID, Decimal]


async def separated_figures(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID], now: datetime
) -> dict[uuid.UUID, SeparatedFigures]:
    """Items without an active separation are absent (one query)."""
    if not item_ids:
        return {}
    stmt = (
        select(StockSeparation.item_id, StockSeparation.lot_id, StockLot.expires_at, func.sum(StockSeparation.remaining))
        .outerjoin(StockLot, StockLot.id == StockSeparation.lot_id)
        .where(
            StockSeparation.company_id == company_id,
            StockSeparation.item_id.in_(item_ids),
            StockSeparation.status == "active",
        )
        .group_by(StockSeparation.item_id, StockSeparation.lot_id, StockLot.expires_at)
    )
    raw: dict[uuid.UUID, list[tuple[uuid.UUID | None, datetime | None, Decimal]]] = {}
    for item_id, lot_id, expires_at, remaining in (await session.execute(stmt)).all():
        raw.setdefault(item_id, []).append((lot_id, expires_at, Decimal(remaining)))
    figures = {}
    for item_id, rows in raw.items():
        expired = sum((q for lot_id, exp, q in rows if lot_id is not None and exp <= now), Decimal(0))
        total = sum((q for _, _, q in rows), Decimal(0))
        figures[item_id] = SeparatedFigures(
            total=total,
            valid=total - expired,
            expired=expired,
            unlotted=sum((q for lot_id, _, q in rows if lot_id is None), Decimal(0)),
            by_lot={lot_id: q for lot_id, _, q in rows if lot_id is not None},
        )
    return figures


async def separated_by_lot(
    session: AsyncSession, *, company_id: uuid.UUID, lot_ids: list[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    if not lot_ids:
        return {}
    stmt = (
        select(StockSeparation.lot_id, func.sum(StockSeparation.remaining))
        .where(
            StockSeparation.company_id == company_id,
            StockSeparation.lot_id.in_(lot_ids),
            StockSeparation.status == "active",
        )
        .group_by(StockSeparation.lot_id)
    )
    return {lot_id: Decimal(total) for lot_id, total in (await session.execute(stmt)).all()}


async def active_separations(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    item_ids: list[uuid.UUID] | None = None,
    lot_id: uuid.UUID | None = None,
    unlotted_of: uuid.UUID | None = None,
    for_update: bool = False,
) -> list[StockSeparation]:
    """Active separations, oldest first (then by portion number): the order they are consumed in."""
    stmt = (
        select(StockSeparation)
        .outerjoin(StockLotPortion, StockLotPortion.id == StockSeparation.portion_id)
        .where(StockSeparation.company_id == company_id, StockSeparation.status == "active")
        .order_by(StockSeparation.created_at, StockLotPortion.number.nulls_last(), StockSeparation.id)
    )
    if item_ids is not None:
        stmt = stmt.where(StockSeparation.item_id.in_(item_ids))
    if lot_id is not None:
        stmt = stmt.where(StockSeparation.lot_id == lot_id)
    if unlotted_of is not None:
        stmt = stmt.where(StockSeparation.item_id == unlotted_of, StockSeparation.lot_id.is_(None))
    if for_update:
        stmt = stmt.with_for_update(of=StockSeparation).execution_options(populate_existing=True)  # a row read before the lock is refreshed
    return list(await session.scalars(stmt))


async def last_separation_of_portions(
    session: AsyncSession, *, company_id: uuid.UUID, portion_ids: list[uuid.UUID]
) -> dict[uuid.UUID, StockSeparation]:
    """The latest active separation of each portion (who separated it and when)."""
    if not portion_ids:
        return {}
    stmt = (
        select(StockSeparation)
        .where(
            StockSeparation.company_id == company_id,
            StockSeparation.portion_id.in_(portion_ids),
            StockSeparation.status == "active",
        )
        .order_by(StockSeparation.portion_id, StockSeparation.created_at.desc())
        .distinct(StockSeparation.portion_id)
    )
    return {separation.portion_id: separation for separation in await session.scalars(stmt)}


async def add_separations(session: AsyncSession, separations: list[StockSeparation]) -> None:
    session.add_all(separations)
    await session.flush()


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


async def separation_item_ids(
    session: AsyncSession, *, company_id: uuid.UUID, search: str | None
) -> list[tuple[InventoryItem, InventoryCategory]]:
    """Semi-prepared items with an active separation or an active reservation (the groups of
    the Separação page), by name. `search` matches the item name or the code of a separated lot."""
    has_separation = exists().where(
        StockSeparation.company_id == company_id,
        StockSeparation.item_id == InventoryItem.id,
        StockSeparation.status == "active",
    )
    has_reservation = exists().where(
        StockReservation.company_id == company_id,
        StockReservation.item_id == InventoryItem.id,
        StockReservation.status == ReservationStatus.ACTIVE,
    )
    stmt = (
        select(InventoryItem, InventoryCategory)
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(InventoryItem.company_id == company_id, InventoryItem.kind == "semi_prepared", or_(has_separation, has_reservation))
        .order_by(InventoryItem.normalized_name, InventoryItem.id)
    )
    if search:
        name_pattern = f"%{escape_like(normalize_name(search))}%"
        code_pattern = f"%{escape_like(search.upper())}%"
        lot_code = exists().where(
            StockSeparation.company_id == company_id,
            StockSeparation.item_id == InventoryItem.id,
            StockSeparation.status == "active",
            StockLot.id == StockSeparation.lot_id,
            StockLot.code.ilike(code_pattern, escape="\\"),
        )
        stmt = stmt.where(or_(InventoryItem.normalized_name.ilike(name_pattern, escape="\\"), lot_code))
    return [(item, category) for item, category in (await session.execute(stmt)).tuples()]


async def active_reservations_by_item(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[StockReservation]]:
    if not item_ids:
        return {}
    stmt = (
        select(StockReservation)
        .where(
            StockReservation.company_id == company_id,
            StockReservation.item_id.in_(item_ids),
            StockReservation.status == ReservationStatus.ACTIVE,
        )
        .order_by(StockReservation.created_at, StockReservation.reference_code)
    )
    reservations: dict[uuid.UUID, list[StockReservation]] = {}
    for reservation in await session.scalars(stmt):
        reservations.setdefault(reservation.item_id, []).append(reservation)
    return reservations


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
) -> list[tuple[StockMovement, InventoryItem, InventoryCategory]]:
    """The Saídas written for the order that made the lot, and what came back of the labels read in
    it, with their items, in ledger order."""
    stmt = (
        select(StockMovement, InventoryItem, InventoryCategory)
        .join(InventoryItem, InventoryItem.id == StockMovement.item_id)
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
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
    """Readings with something left to return, newest first."""
    returned = (
        select(func.coalesce(func.sum(StockLabelReturn.quantity), 0))
        .where(StockLabelReturn.use_id == StockLabelUse.id, StockLabelReturn.company_id == company_id)
        .correlate(StockLabelUse)
        .scalar_subquery()
    )
    stmt = (
        select(StockLabelUse)
        .where(
            StockLabelUse.company_id == company_id,
            StockLabelUse.portion_id == portion_id,
            StockLabelUse.quantity > returned,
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


async def get_declared_loss(
    session: AsyncSession, *, company_id: uuid.UUID, loss_id: uuid.UUID, for_update: bool = False
) -> StockDeclaredLoss | None:
    stmt = select(StockDeclaredLoss).where(StockDeclaredLoss.company_id == company_id, StockDeclaredLoss.id == loss_id)
    if for_update:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return await session.scalar(stmt)


async def list_declared_losses(
    session: AsyncSession, *, company_id: uuid.UUID, query: ListLossesQuery
) -> tuple[list[tuple[StockDeclaredLoss, InventoryItem]], int]:
    """A page of the losses not cancelled, newest first, with their items."""
    conditions = [StockDeclaredLoss.company_id == company_id, StockDeclaredLoss.cancelled_at.is_(None)]
    if query.item_id is not None:
        conditions.append(StockDeclaredLoss.item_id == query.item_id)
    if query.actor_id is not None:
        conditions.append(StockDeclaredLoss.created_by == query.actor_id)
    if query.occurred_from is not None:
        conditions.append(StockDeclaredLoss.occurred_at >= query.occurred_from)
    if query.occurred_to is not None:
        conditions.append(StockDeclaredLoss.occurred_at < query.occurred_to)
    total = await session.scalar(select(func.count()).select_from(StockDeclaredLoss).where(*conditions))
    stmt = (
        select(StockDeclaredLoss, InventoryItem)
        .join(InventoryItem, InventoryItem.id == StockDeclaredLoss.item_id)
        .where(*conditions)
        .order_by(StockDeclaredLoss.occurred_at.desc(), StockDeclaredLoss.id)
        .offset(query.offset)
        .limit(query.page_size)
    )
    return [(loss, item) for loss, item in (await session.execute(stmt)).all()], total or 0


async def declared_loss_rows(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    item_id: uuid.UUID | None,
    actor_id: uuid.UUID | None,
    cause: str | None,
    occurred_from: datetime | None,
    occurred_to: datetime | None,
    include_cancelled: bool,
    offset: int | None,
    limit: int | None,
) -> tuple[list[tuple[StockDeclaredLoss, InventoryItem, str]], int]:
    """The losses of the losses tab (Inventory 35), newest first, with the item and its category
    name. Without offset and limit, every matching row."""
    conditions = [StockDeclaredLoss.company_id == company_id]
    if not include_cancelled:
        conditions.append(StockDeclaredLoss.cancelled_at.is_(None))
    if search and search.strip():
        pattern = f"%{escape_like(normalize_name(search))}%"
        conditions.append(InventoryItem.normalized_name.ilike(pattern, escape="\\"))
    if item_id is not None:
        conditions.append(StockDeclaredLoss.item_id == item_id)
    if actor_id is not None:
        conditions.append(StockDeclaredLoss.created_by == actor_id)
    if cause is not None:
        conditions.append(StockDeclaredLoss.cause == cause)
    if occurred_from is not None:
        conditions.append(StockDeclaredLoss.occurred_at >= occurred_from)
    if occurred_to is not None:
        conditions.append(StockDeclaredLoss.occurred_at < occurred_to)
    joined = select(StockDeclaredLoss).join(InventoryItem, InventoryItem.id == StockDeclaredLoss.item_id).where(*conditions)
    total = await session.scalar(select(func.count()).select_from(joined.subquery())) or 0
    stmt = (
        select(StockDeclaredLoss, InventoryItem, InventoryCategory.name)
        .join(InventoryItem, InventoryItem.id == StockDeclaredLoss.item_id)
        .join(InventoryCategory, InventoryCategory.id == InventoryItem.category_id)
        .where(*conditions)
        .order_by(StockDeclaredLoss.occurred_at.desc(), StockDeclaredLoss.id)
    )
    if offset is not None:
        stmt = stmt.offset(offset)
    if limit is not None:
        stmt = stmt.limit(limit)
    return [(loss, item, category) for loss, item, category in (await session.execute(stmt)).all()], total


async def declared_loss_actors(session: AsyncSession, *, company_id: uuid.UUID) -> list[tuple[uuid.UUID, str]]:
    """Who declared a loss, with the name of the most recent one, by name (Inventory 35)."""
    latest = (
        select(StockDeclaredLoss.created_by, StockDeclaredLoss.actor_name)
        .where(StockDeclaredLoss.company_id == company_id)
        .order_by(StockDeclaredLoss.created_by, StockDeclaredLoss.created_at.desc(), StockDeclaredLoss.id.desc())
        .distinct(StockDeclaredLoss.created_by)
        .subquery()
    )
    stmt = select(latest.c.created_by, latest.c.actor_name).order_by(latest.c.actor_name, latest.c.created_by)
    return [(actor_id, name) for actor_id, name in (await session.execute(stmt)).all()]


async def declared_losses_until(
    session: AsyncSession, *, company_id: uuid.UUID, item_ids: list[uuid.UUID], end: datetime
) -> list[StockDeclaredLoss]:
    stmt = (
        select(StockDeclaredLoss)
        .where(
            StockDeclaredLoss.company_id == company_id,
            StockDeclaredLoss.item_id.in_(item_ids),
            StockDeclaredLoss.cancelled_at.is_(None),
            StockDeclaredLoss.occurred_at <= end,
        )
        .order_by(StockDeclaredLoss.occurred_at, StockDeclaredLoss.id)
    )
    return list(await session.scalars(stmt))


# --- movements of the kitchen (Inventory 33) -----------------------------------------------------


def _by_actor(column_id, column_name, actor_id: uuid.UUID | None, actor_name: str | None) -> list:
    conditions = []
    if actor_id is not None:
        conditions.append(column_id == actor_id)
    if actor_name:
        pattern = "%" + actor_name.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        conditions.append(column_name.ilike(pattern, escape="\\"))
    return conditions


async def kitchen_lines(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    since: datetime,
    actor_id: uuid.UUID | None,
    actor_name: str | None,
    limit: int,
) -> tuple[list[tuple[StockMovement, InventoryItem]], int]:
    """Readings, returns, leftovers, completed orders and discards since a moment, newest first."""
    read_in_order = select(StockLabelUse.movement_id).where(StockLabelUse.company_id == company_id)
    kinds = or_(
        StockMovement.movement_type.in_((MovementType.LABEL_USE, MovementType.LABEL_RETURN, MovementType.PRODUCTION_OUTPUT)),
        and_(StockMovement.movement_type == MovementType.PRODUCTION_USE, StockMovement.id.in_(read_in_order)),
        and_(
            StockMovement.movement_type == MovementType.WASTE,
            StockMovement.origin.is_(None),
            StockMovement.reason == EXPIRED_LOSS_REASON,
        ),
    )
    conditions = [
        StockMovement.company_id == company_id,
        StockMovement.created_at >= since,
        kinds,
        *_by_actor(StockMovement.created_by, StockMovement.actor_name, actor_id, actor_name),
    ]
    total = await session.scalar(select(func.count()).select_from(StockMovement).where(*conditions))
    stmt = (
        select(StockMovement, InventoryItem)
        .join(InventoryItem, InventoryItem.id == StockMovement.item_id)
        .where(*conditions)
        .order_by(StockMovement.created_at.desc(), StockMovement.entry_number.desc())
        .limit(limit)
    )
    return [(m, i) for m, i in (await session.execute(stmt)).all()], total or 0


async def kitchen_losses(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    since: datetime,
    actor_id: uuid.UUID | None,
    actor_name: str | None,
    limit: int,
) -> tuple[list[tuple[StockDeclaredLoss, InventoryItem]], int]:
    conditions = [
        StockDeclaredLoss.company_id == company_id,
        StockDeclaredLoss.created_at >= since,
        StockDeclaredLoss.cancelled_at.is_(None),
        *_by_actor(StockDeclaredLoss.created_by, StockDeclaredLoss.actor_name, actor_id, actor_name),
    ]
    total = await session.scalar(select(func.count()).select_from(StockDeclaredLoss).where(*conditions))
    stmt = (
        select(StockDeclaredLoss, InventoryItem)
        .join(InventoryItem, InventoryItem.id == StockDeclaredLoss.item_id)
        .where(*conditions)
        .order_by(StockDeclaredLoss.created_at.desc(), StockDeclaredLoss.id)
        .limit(limit)
    )
    return [(loss, item) for loss, item in (await session.execute(stmt)).all()], total or 0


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
