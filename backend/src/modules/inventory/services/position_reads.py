"""Reads of today for the dashboard (Inventory 37): stock value by category, items below the
minimum and lots close to expiry. Contract only: no route, no role check (D8), no commit."""

import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.constants import LOCAL_TIMEZONE
from src.modules.inventory.database import repository
from src.modules.inventory.services import lots
from src.modules.inventory.valuation import stock_value


@dataclass(frozen=True, slots=True)
class CategoryPosition:
    category_id: uuid.UUID
    name: str
    value: Decimal  # R$, 2 places: what is known
    items_with_balance: int
    items_without_cost: int  # balance above zero and no average cost


@dataclass(frozen=True, slots=True)
class StockPosition:
    as_of: datetime  # server clock, UTC
    total_value: Decimal  # R$, 2 places
    items_with_balance: int
    items_without_cost: int
    categories: list[CategoryPosition]


@dataclass(frozen=True, slots=True)
class PositionAt:
    at: datetime  # the instant asked, as given
    total_value: Decimal  # R$, 2 places
    items_with_balance: int  # items whose balance at `at` is above zero
    items_without_cost: int  # of those, the ones with no average cost at `at`


@dataclass(frozen=True, slots=True)
class LevelCounts:
    out_of_stock: int  # balance zero, with a minimum (decision 77)
    below_minimum_with_balance: int  # critical + low
    total: int  # the sum of the two: the `below_minimum` of the summary


@dataclass(frozen=True, slots=True)
class ExpiryRisks:
    as_of: datetime
    expired: int  # lots with balance, expires_at <= now
    within_24h: int  # lots with balance, now < expires_at < now + 24 h
    in_2_to_3_days: int  # lots with balance, from now + 24 h until the end of the local day today + 2
    unlotted_items: int  # semi-prepared items with balance above the sum of their lots


async def get_stock_position(session: AsyncSession, ctx: TenantContext) -> StockPosition:
    """Every item with a positive balance, active or not (D1), valued as the summary values it;
    categories by value, then name without accents, then id (D2)."""
    by_category: dict[uuid.UUID, list[repository.PositionRow]] = {}
    for row in await repository.position_rows(session, company_id=ctx.company_id):
        by_category.setdefault(row.category_id, []).append(row)
    categories = [_category_position(rows) for rows in by_category.values()]
    names = {rows[0].category_id: rows[0].category_normalized_name for rows in by_category.values()}
    categories.sort(key=lambda category: (-category.value, names[category.category_id], category.category_id))
    return StockPosition(
        as_of=lots.now_utc(),
        total_value=sum((category.value for category in categories), Decimal("0.00")),
        items_with_balance=sum(category.items_with_balance for category in categories),
        items_without_cost=sum(category.items_without_cost for category in categories),
        categories=categories,
    )


def _category_position(rows: list[repository.PositionRow]) -> CategoryPosition:
    return CategoryPosition(
        category_id=rows[0].category_id,
        name=rows[0].category_name,
        value=sum((stock_value(row.balance, row.average_cost) for row in rows), Decimal("0.00")),
        items_with_balance=len(rows),
        items_without_cost=sum(1 for row in rows if row.average_cost is None),
    )


async def get_stock_position_at(session: AsyncSession, ctx: TenantContext, *, at: datetime) -> PositionAt:
    """The stock value at an instant, as known today (Inventory 38): the balance sums the lines by
    the date of the fact, never balance_after (D1), and the cost is the average after the last
    line by the date of the fact (D2). Active, inactive and semi-prepared items (D4). `at` without a
    timezone raises ValueError; `at` in the future gives every line already written."""
    if at.tzinfo is None or at.utcoffset() is None:
        raise ValueError("`at` must carry a timezone")
    rows = await repository.position_at_rows(session, company_id=ctx.company_id, at=at)
    return PositionAt(
        at=at,
        total_value=sum((stock_value(row.balance, row.average_cost) for row in rows), Decimal("0.00")),
        items_with_balance=len(rows),
        items_without_cost=sum(1 for row in rows if row.average_cost is None),
    )


async def get_level_counts(session: AsyncSession, ctx: TenantContext) -> LevelCounts:
    """Active items below the minimum, split between the zeroed and the rest (D3, decision 77)."""
    out_of_stock, with_balance = await repository.level_counts(session, company_id=ctx.company_id)
    return LevelCounts(
        out_of_stock=out_of_stock, below_minimum_with_balance=with_balance, total=out_of_stock + with_balance
    )


async def get_expiry_risks(
    session: AsyncSession, ctx: TenantContext, *, timezone: str = LOCAL_TIMEZONE
) -> ExpiryRisks:
    """Lots by expiry band, with the filters of GET /lots (decision 11). An unknown timezone
    raises ZoneInfoNotFoundError: a programming error, not a user's."""
    now = lots.now_utc()
    expired, within_24h, in_2_to_3_days = await repository.count_lots_by_band(
        session, company_id=ctx.company_id, now=now, timezone=timezone
    )
    return ExpiryRisks(
        as_of=now,
        expired=expired,
        within_24h=within_24h,
        in_2_to_3_days=in_2_to_3_days,
        unlotted_items=await repository.unlotted_items_count(session, company_id=ctx.company_id),
    )
