"""GET /dashboard/dishes and its chart (Dashboard 04): the dishes with what they sold in the cycles whose sales can be
compared or, without any, with the recipes of today."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.common import PeriodQuery
from src.modules.dashboard.schemas.dishes import DishChartOut, DishesQuery, DishesSort, DishRowOut
from src.modules.dashboard.services import periods
from src.modules.dashboard.services.dish_rows import chart_dishes, dish_rows, sum_sales
from src.modules.dashboard.services.numbers import ZERO, page_of
from src.modules.dashboard.services.timeline import Selection
from src.modules.inventory.public import get_item_lineage, get_stock_items, normalize_name
from src.modules.recipes.public import get_dish_financials
from src.modules.sales.public import SalesWindow, WindowDishSales, get_dish_sales, get_posted_days
from src.modules.stock_count.public import open_sales_window, sales_comparison_on, sales_window

_ORDER = {
    DishesSort.CMV_DESC: lambda row: -(row.cmv_percent or ZERO),
    DishesSort.CMV: lambda row: row.cmv_percent or ZERO,
    DishesSort.COST_DESC: lambda row: -(row.cost or ZERO),
    DishesSort.SOLD_DESC: lambda row: -(row.sold or ZERO),
}


@dataclass(frozen=True, slots=True)
class DishReading:
    rows: list[DishRowOut]
    cycles: int
    cycles_with_sales: int


async def _windows(session: AsyncSession, ctx: SecurityContext, selection: Selection) -> dict[int, SalesWindow]:
    """The days of sales of each cycle. The open one goes to the last day posted: the next ones are not late
    yet. None at all while the comparison is off or before the first posting."""
    if not sales_comparison_on():
        return {}
    posted = await get_posted_days(session, ctx)
    if posted is None:
        return {}
    if selection.open_from is not None:
        found = {0: open_sales_window(selection.open_from, posted.end)}
    else:
        found = {cycle.segment: sales_window(cycle.start, cycle.end) for cycle in selection.cycles}
    return {key: window for key, window in found.items() if window is not None and window.start <= window.end}


async def _read(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> DishReading:
    selection = (await periods.resolve(session, ctx, query)).selection
    windows = await _windows(session, ctx, selection)
    answered = await get_dish_sales(session, ctx, windows) if windows else {}
    used: list[WindowDishSales] = [window for window in answered.values() if window.dishes is not None]
    dishes = (await get_dish_financials(session, ctx)).values()
    cycles = 1 if selection.open_from is not None else len(selection.cycles)
    if not used:
        return DishReading(dish_rows(dishes, None, {}), cycles, 0)
    lineage = await get_item_lineage(session, ctx)
    sales = [each for window in used for each in window.dishes]
    newest = {each.item_id: lineage.newest(each.item_id) for each in sales if each.item_id is not None}
    items = await get_stock_items(session, ctx, set(newest.values()))
    return DishReading(dish_rows(dishes, sum_sales(sales, newest), items), cycles, len(used))


async def get_chart(session: AsyncSession, ctx: SecurityContext, query: PeriodQuery) -> DishChartOut:
    reading = await _read(session, ctx, query)
    shown, found = chart_dishes(reading.rows)
    return DishChartOut(
        source="sales" if reading.cycles_with_sales else "recipes", cycles=reading.cycles,
        cycles_with_sales=reading.cycles_with_sales, dishes=shown, dishes_total=found, out_of_chart=len(reading.rows) - found,
    )  # fmt: skip


async def list_dishes(session: AsyncSession, ctx: SecurityContext, query: DishesQuery) -> tuple[list[DishRowOut], int]:
    """The rows of the page and how many there are. The ones without a CMV % come last, except by name."""
    rows = (await _read(session, ctx, query)).rows
    text = normalize_name(query.search) if query.search else ""
    found = [
        row for row in rows
        if text in normalize_name(row.name) and (row.issue is not None or not query.out_of_chart)
    ]  # fmt: skip

    def by_name(row: DishRowOut) -> tuple:
        return normalize_name(row.name), row.id

    if query.sort is DishesSort.NAME:
        found.sort(key=by_name)
    else:
        found.sort(key=lambda row: (row.issue is not None, _ORDER[query.sort](row), *by_name(row)))
    return list(page_of(found, query)), len(found)
