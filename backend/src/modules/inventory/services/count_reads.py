"""Reads for the stock count module (Inventory 27 §6.2). Exposed by public.py.

Read only: no lock, no commit, no ledger write (stock-count decision 1).
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.database import repository


@dataclass(frozen=True, slots=True)
class StockMarker:
    """The last ledger line of an item: its entry number with the balance and average cost
    written on that same line (base unit; cost per base unit, 8 places)."""

    item_id: uuid.UUID
    entry_number: int  # 0 without lines
    balance: Decimal
    average_cost: Decimal | None


@dataclass(frozen=True, slots=True)
class ItemPackageInfo:
    id: uuid.UUID
    item_id: uuid.UUID
    name: str
    factor: Decimal  # base units per package, 4 places
    is_active: bool


async def get_stock_markers(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockMarker]:
    """The ledger marker of each item with its balance and average cost, from the same line. Reads
    only (no lock, no commit). A reader that needs consistency compares markers: a changed
    `entry_number` means a line was written, even if the balance came back to the same value."""
    if not item_ids:
        return {}
    # One statement decides who is absent and reads the three values together (D2)
    rows = await repository.get_latest_markers(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    return {
        item_id: StockMarker(item_id=item_id, entry_number=entry, balance=balance, average_cost=cost)
        for item_id, (entry, balance, cost) in rows.items()
    }


async def get_item_packages(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[ItemPackageInfo]]:
    """Packages of each item, active or not, by name. Items of the company without packages map to [];
    ids of other companies are absent."""
    if not item_ids:
        return {}
    items = await repository.get_items_by_ids(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    result: dict[uuid.UUID, list[ItemPackageInfo]] = {item.id: [] for item in items}
    if not result:
        return result
    packages = await repository.get_packages_of_items(session, company_id=ctx.company_id, item_ids=list(result))
    for package in packages:
        result[package.item_id].append(
            ItemPackageInfo(
                id=package.id,
                item_id=package.item_id,
                name=package.name,
                factor=package.factor,
                is_active=package.is_active,
            )
        )
    return result


async def list_active_item_ids(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    category_ids: Collection[uuid.UUID] | None = None,
    limit: int = 1000,
) -> list[uuid.UUID]:
    """Ids of the company's active items (any kind), optionally in the given categories, by category
    name then item name. `limit` bounds the answer: a caller that must refuse an oversized selection
    asks for its maximum plus one."""
    return await repository.list_active_item_ids(
        session,
        company_id=ctx.company_id,
        category_ids=list(category_ids) if category_ids is not None else None,
        limit=limit,
    )
