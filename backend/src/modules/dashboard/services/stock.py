"""`GET /dashboard/stock`: today's stock position, the items below the minimum and the expiry risks
(Dashboard 03 §6). Four reads in sequence on one session; nothing commits and no rule is recomputed here."""

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.constants import CLOSINGS_LOOKUP
from src.modules.dashboard.schemas.stock import (
    BelowMinimumBlock,
    CategorySlice,
    ExpiryBlock,
    LastCompleteCount,
    StockOut,
    StockValueBlock,
)
from src.modules.inventory.public import CategoryPosition, get_expiry_risks, get_level_counts, get_stock_position
from src.modules.stock_count.public import ClosingRef, get_closings

_TENTH = Decimal("0.1")
_HUNDRED = Decimal(100)


def _slice(category: CategoryPosition, total: Decimal) -> CategorySlice:
    share = (category.value / total * _HUNDRED).quantize(_TENTH, rounding=ROUND_HALF_UP) if total > 0 else None
    return CategorySlice(
        category_id=category.category_id, name=category.name, value=category.value, share_percent=share,
        items_with_balance=category.items_with_balance, items_without_cost=category.items_without_cost,
    )  # fmt: skip


def _last_complete(closings: list[ClosingRef]) -> LastCompleteCount | None:
    """The newest closing that closes a cycle: complete and not reversed (decisions 10 and 111, D3)."""
    for closing in closings:
        if closing.complete and not closing.reversed:
            return LastCompleteCount(execution_id=closing.execution_id, code=closing.code, cut_at=closing.cut_at, day=closing.day)
    return None


async def get_stock(session: AsyncSession, ctx: SecurityContext) -> StockOut:
    position = await get_stock_position(session, ctx)
    levels = await get_level_counts(session, ctx)
    risks = await get_expiry_risks(session, ctx)
    closings = await get_closings(session, ctx, limit=CLOSINGS_LOOKUP)
    return StockOut(
        generated_at=datetime.now(UTC),
        value=StockValueBlock(
            as_of=position.as_of, total_value=position.total_value, items_with_balance=position.items_with_balance,
            items_without_cost=position.items_without_cost, last_complete_count=_last_complete(closings),
            categories=[_slice(category, position.total_value) for category in position.categories],
        ),
        below_minimum=BelowMinimumBlock(
            total=levels.total, out_of_stock=levels.out_of_stock, below_minimum_with_balance=levels.below_minimum_with_balance
        ),
        expiry=ExpiryBlock(
            as_of=risks.as_of, expired=risks.expired, within_24h=risks.within_24h, in_2_to_3_days=risks.in_2_to_3_days,
            expiring_total=risks.within_24h + risks.in_2_to_3_days,
        ),
    )  # fmt: skip
