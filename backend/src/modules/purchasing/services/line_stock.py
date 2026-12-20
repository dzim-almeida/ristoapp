"""The stock context of an item for the purchase screens: daily use, projected balance and forecast
(Purchasing 02 Revision 2, decision 19). One place for the draft line, the search of items and the
items of a purchase list, so the three show the same numbers. Nothing is written or locked; a fixed
number of queries for any number of items."""

import uuid
from collections.abc import Iterable
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import StockItemInfo, Unit, to_display
from src.modules.purchasing.schemas.purchases import LineStockOut
from src.modules.purchasing.services import stock_projection
from src.modules.stock_count.public import get_item_consumption

CONSUMPTION_WINDOW_DAYS = 14  # decision 19: the consumption of the last 14 days of cycles, at least
COVERAGE_PLACES = Decimal("0.1")


async def read_line_stocks(
    session: AsyncSession,
    ctx: TenantContext,
    infos: Iterable[StockItemInfo],
    *,
    now: datetime | None = None,
) -> dict[uuid.UUID, LineStockOut]:
    """The balance of each item and, when the validated count cycles give a consumption base, its daily
    use, projected balance and coverage. Display unit of the item; the three projection numbers are
    `None` without a base."""
    now = now or datetime.now(UTC)
    by_id = {info.id: info for info in infos}
    if not by_id:
        return {}
    consumption = await get_item_consumption(session, ctx, min_window_days=CONSUMPTION_WINDOW_DAYS, item_ids=list(by_id))
    stocks: dict[uuid.UUID, LineStockOut] = {}
    for item_id, info in by_id.items():
        unit = Unit(info.unit)
        projected = daily = coverage = None
        cycle = consumption.get(item_id)
        if cycle is not None:
            d = stock_projection.daily_consumption(cycle.consumed, cycle.days)
            p = stock_projection.projected_balance(info.balance, d, stock_projection.days_since(now, cycle.window_end))
            k = stock_projection.coverage_days(p, d)
            daily, projected = to_display(d, unit), to_display(p, unit)
            coverage = k.quantize(COVERAGE_PLACES, rounding=ROUND_HALF_UP) if k is not None else None
        stocks[item_id] = LineStockOut(
            balance=to_display(info.balance, unit),
            projected_balance=projected,
            daily_consumption=daily,
            coverage_days=coverage,
        )
    return stocks
