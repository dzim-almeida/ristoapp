"""What other modules read of the inventory items (Inventory 12 §6.2). Exposed by public.py."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.constants import CORRECTION_FACTOR_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, StockLevel, Unit
from src.modules.inventory.valuation import stock_level


@dataclass(frozen=True, slots=True)
class StockItemInfo:
    """What a recipe needs of an item. Quantities and costs in the base unit."""

    id: uuid.UUID
    name: str
    kind: ItemKind
    unit: Unit  # display unit
    base_unit: BaseUnit
    is_active: bool
    is_resale: bool  # sold as it comes (Inventory 24)
    category: str  # the category name (Inventory 24 rev. 5: the sales review shows it)
    correction_factor: Decimal  # default FC, 2 places
    balance: Decimal  # base unit
    stock_level: StockLevel
    min_stock: Decimal | None  # base unit (Inventory 24 rev. 3)
    average_cost: Decimal | None  # per base unit, 8 places; None without any cost entry


async def get_stock_items(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockItemInfo]:
    """Items of the caller's company, in one query plus the batch snapshot. Ids of another
    company or unknown ones are simply absent: the caller decides what that means."""
    if not item_ids:
        return {}
    items = await repository.get_items_by_ids(
        session, company_id=ctx.company_id, item_ids=list(set(item_ids)), with_category=True
    )
    snapshots = await repository.get_stock_snapshots(
        session, company_id=ctx.company_id, item_ids=[item.id for item in items]
    )
    # The average stays per base unit and unrounded: the recipe multiplies it by base
    # quantities (D1). Hiding R$ from cooks is the job of whoever shows it.
    return {
        item.id: StockItemInfo(
            id=item.id,
            name=item.name,
            kind=ItemKind(item.kind),
            unit=Unit(item.unit),
            base_unit=BaseUnit(item.base_unit),
            is_active=item.is_active,
            is_resale=item.is_resale,
            category=item.category.name,
            correction_factor=item.correction_factor.quantize(CORRECTION_FACTOR_PLACES),
            balance=snapshots[item.id].balance,
            stock_level=stock_level(snapshots[item.id].balance, item.min_stock, item.max_stock),
            min_stock=item.min_stock,
            average_cost=snapshots[item.id].average_cost,
        )
        for item in items
    }


async def search_item_ids(
    session: AsyncSession, ctx: TenantContext, search: str, *, limit: int = 500
) -> set[uuid.UUID]:
    """Ids of the company's items (any kind, active or not) whose normalized name contains
    the normalized search, as GET /items does (Revision 1). Bounded: the caller turns them
    into recipes through its own where-used query."""
    normalized = normalize_name(search)
    if not normalized:
        return set()
    ids = await repository.search_item_ids(
        session, company_id=ctx.company_id, normalized_search=normalized, limit=limit
    )
    return set(ids)


async def list_active_item_names(
    session: AsyncSession, ctx: TenantContext,
) -> list[tuple[uuid.UUID, str, BaseUnit]]:
    """Company-scoped names and units for matching imported ingredients."""
    query = select(InventoryItem.id, InventoryItem.name, InventoryItem.base_unit).where(
        InventoryItem.company_id == ctx.company_id, InventoryItem.is_active.is_(True),
    )
    return [(item_id, name, BaseUnit(unit)) for item_id, name, unit in await session.execute(query)]
