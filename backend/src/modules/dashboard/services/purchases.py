"""GET /dashboard/purchases and its two lists (Dashboard 05): one reading of what was bought in the period, by whom
and at which price, and what came before it."""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.common import PeriodQuery
from src.modules.dashboard.schemas.periods import PeriodStage
from src.modules.dashboard.schemas.purchases import (
    PriceRowOut,
    PricesOut,
    PricesQuery,
    PricesSort,
    PurchasesOut,
    SupplierRowOut,
    SuppliersQuery,
    SuppliersSort,
)
from src.modules.dashboard.services import periods
from src.modules.dashboard.services.numbers import ZERO, page_of
from src.modules.dashboard.services.prices import (
    before_period,
    bought_by_item,
    comparison_of,
    last_against_the_one_before,
    price_rows,
)
from src.modules.dashboard.services.scope import scope_of
from src.modules.dashboard.services.suppliers import BLOCK_ROWS, Names, Ranking, rank_suppliers, suppliers_block, without_supplier_row
from src.modules.dashboard.services.timeline import Selection
from src.modules.inventory.public import (
    PurchaseTotal,
    RecentPurchase,
    SupplierLastPurchase,
    get_item_groups,
    get_purchase_totals,
    get_recent_purchases,
    get_stock_items,
    get_supplier_last_purchases,
    get_supplier_summaries,
    normalize_name,
)
from src.modules.stock_count.public import get_closing_items


@dataclass(frozen=True, slots=True)
class PurchaseReading:
    selection: Selection
    rows: Sequence[PurchaseTotal]  # of the period, only the items of the CMV
    previous: Sequence[PurchaseTotal]
    last: Sequence[SupplierLastPurchase]  # before the period
    recent: Mapping[uuid.UUID, tuple[RecentPurchase, ...]]  # the two latest of each item, only without a complete count
    names: Names

    def prices(self) -> list[PriceRowOut]:
        if self.selection.stage is PeriodStage.NO_COUNT:
            now, before = last_against_the_one_before(self.recent)
        else:
            now, before = bought_by_item(self.rows), before_period(self.previous, self.last)
        return price_rows(now, before, self.names.items)

    def ranking(self) -> Ranking:
        return rank_suppliers(self.rows, self.last, self.names)


def _opens_at(selection: Selection) -> datetime | None:
    """The cut the period starts at; None without any complete count."""
    start = selection.cycles[0].start if selection.cycles else selection.open_from
    return start.cut_at if start is not None else None


async def _read(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> PurchaseReading | None:
    """None in a period without a complete cycle. Whatever the items, the same number of queries."""
    period = await periods.resolve(session, ctx, query)
    selection = period.selection
    if selection.stage is PeriodStage.EMPTY:
        return None
    totals = await get_purchase_totals(session, ctx, breaks=period.timeline.breaks)
    inside, earlier = set(selection.segments), {cycle.segment for cycle in selection.previous}
    current = await get_item_groups(session, ctx, {row.item_id for row in totals})
    required = await get_closing_items(session, ctx, [cycle.end.execution_id for cycle in selection.cycles])
    scope = scope_of(selection, required, current)
    rows = [row for row in totals if row.segment in inside and scope.has(row)]
    bought = {row.item_id for row in rows}
    opens_at = _opens_at(selection)
    last: Sequence[SupplierLastPurchase] = []
    recent: Mapping[uuid.UUID, tuple[RecentPurchase, ...]] = {}
    if opens_at is not None:
        last = await get_supplier_last_purchases(session, ctx, bought, until=opens_at)
    else:
        recent = {
            item_id: each for item_id, each in (await get_recent_purchases(session, ctx)).items() if item_id in bought
        }
    suppliers = {row.supplier_id for row in (*rows, *last)} - {None}
    summaries = await get_supplier_summaries(session, ctx, suppliers)
    names = Names(await get_stock_items(session, ctx, bought), {key: each.name for key, each in summaries.items()})
    previous = [row for row in totals if row.segment in earlier]
    return PurchaseReading(selection, rows, previous, last, recent, names)


async def get_purchases(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> PurchasesOut:
    reading = await _read(session, ctx, query)
    if reading is None:
        return PurchasesOut(prices=None, suppliers=None)
    prices = reading.prices()
    return PurchasesOut(
        prices=PricesOut(comparison=comparison_of(reading.selection), rows=prices[:BLOCK_ROWS], total_items=len(prices)),
        suppliers=suppliers_block(reading.ranking(), reading.names),
    )


_PRICES_ORDER = {
    PricesSort.DIFFERENCE_DESC: lambda row: -abs(row.difference),
    PricesSort.CHANGE_DESC: lambda row: -row.change_percent,
    PricesSort.CHANGE: lambda row: row.change_percent,
    PricesSort.NAME: lambda row: 0,  # the name decides every tie
}
_SUPPLIERS_ORDER = {
    SuppliersSort.PURCHASES_DESC: lambda row: -row.purchases_value,
    SuppliersSort.OVERPAID_DESC: lambda row: (row.overpaid_value is None, -(row.overpaid_value or ZERO)),
    SuppliersSort.NAME: lambda row: 0,
}


async def list_prices(session: AsyncSession, ctx: SecurityContext, query: PricesQuery) -> tuple[list[PriceRowOut], int]:
    reading = await _read(session, ctx, query)
    text = normalize_name(query.search) if query.search else ""
    found = [
        row for row in (reading.prices() if reading else [])
        if text in normalize_name(row.item.name) and query.direction in (None, "up" if row.difference > 0 else "down")
    ]  # fmt: skip
    found.sort(key=lambda row: (_PRICES_ORDER[query.sort](row), normalize_name(row.item.name), row.item.id))
    return list(page_of(found, query)), len(found)


async def list_suppliers(
    session: AsyncSession, ctx: SecurityContext, query: SuppliersQuery
) -> tuple[list[SupplierRowOut], int]:
    """The purchases without a supplier are the last row in any order, and no search finds them."""
    reading = await _read(session, ctx, query)
    if reading is None:
        return [], 0
    ranking = reading.ranking()
    text = normalize_name(query.search) if query.search else ""
    found = [row for row in ranking.rows if text in normalize_name(row.supplier.name)]
    found.sort(key=lambda row: (_SUPPLIERS_ORDER[query.sort](row), normalize_name(row.supplier.name), row.supplier.id))
    if not query.search and (unnamed := without_supplier_row(ranking)) is not None:
        found.append(unnamed)
    return list(page_of(found, query)), len(found)
