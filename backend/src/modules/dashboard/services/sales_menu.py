"""`GET /dashboard/sales-menu`: the ranking of the last closed cycle and the unit CMV of the menu
(Dashboard 04 §6). The reads run in sequence on one session; nothing commits."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.dashboard.schemas.cycle import CycleRef
from src.modules.dashboard.schemas.sales_menu import (
    CategoryOption,
    MenuCostsBlock,
    MenuRow,
    PerformanceState,
    RankingRow,
    SalesCoverage,
    SalesMenuOut,
    SalesMenuQuery,
    SalesPerformance,
)
from src.modules.dashboard.services.cycles import cycle_ref, pick_cycle
from src.modules.dashboard.services.reads import load_cycles
from src.modules.recipes.public import (
    get_active_dishes,
    get_menu_costs,
    get_recipe_ids_in_category,
    list_recipe_category_options,
)
from src.modules.sales.public import MenuKind, MenuRanking, SalesWindow, get_menu_ranking, get_sales_period, get_sales_status
from src.modules.stock_count.public import CycleSummary, sales_window_of

_ROWS = 5  # "Mais vendidos", "Menos vendidos" and the unit CMV of the menu show five (D1)


def _rows(groups) -> list[RankingRow]:
    return [
        RankingRow(rank=rank, kind=group.kind.value, target_id=group.target_id, name=group.name, quantity=group.quantity)
        for rank, group in groups
    ]


async def _menu_costs(session: AsyncSession, ctx: SecurityContext) -> MenuCostsBlock:
    costs = await get_menu_costs(session, ctx, limit=_ROWS)
    return MenuCostsBlock(
        total_dishes=costs.total_dishes,
        missing_cost_count=costs.missing_cost_count,
        dishes=[
            MenuRow(
                recipe_id=dish.recipe_id, code=dish.code, name=dish.name, category_name=dish.category_name,
                cost_per_portion=dish.cost_per_portion, menu_price=dish.menu_price, profit=dish.profit,
                cmv_percent=dish.cmv_percent, health=dish.health.value, missing_cost=dish.missing_cost,
            )  # fmt: skip
            for dish in costs.dishes
        ],
    )


async def _ranking(session: AsyncSession, ctx: SecurityContext, window: SalesWindow, category: str) -> MenuRanking:
    """The filter of the card (decision 18): `all` is every recipe and the resale items, `resale` only the
    resale items, a category its recipes and no resale item."""
    if category == "all":
        return await get_menu_ranking(session, ctx, window, recipe_ids=None, include_resale=True)
    if category == "resale":
        return await get_menu_ranking(session, ctx, window, recipe_ids=[], include_resale=True)
    ids = await get_recipe_ids_in_category(session, ctx, uuid.UUID(category))
    return await get_menu_ranking(session, ctx, window, recipe_ids=ids, include_resale=False)


async def _performance(
    session: AsyncSession, ctx: SecurityContext, cycle: CycleSummary, category: str
) -> SalesPerformance:
    window = sales_window_of(cycle.cycle.start, cycle.cycle.end)
    if window is None:
        return SalesPerformance(
            state=PerformanceState.NO_WINDOW, coverage=None, counted_postings=0, left_out_postings=0, total_groups=0,
            top=[], bottom=[], dishes_without_sales=None,
        )  # fmt: skip
    sales = await get_sales_period(session, ctx, window)
    ranking = await _ranking(session, ctx, window, category)
    ordered = list(enumerate(ranking.groups, start=1))
    total = len(ordered)
    if ranking.counted_postings == 0:
        state = PerformanceState.NO_SALES
    elif not sales.gaps and ranking.left_out_postings == 0:
        state = PerformanceState.READY
    else:
        state = PerformanceState.PARTIAL
    without_sales = None
    if state == PerformanceState.READY and category != "resale":
        sold = {group.target_id for group in ranking.groups if group.kind == MenuKind.RECIPE}
        dishes = await get_active_dishes(session, ctx, category_id=None if category == "all" else uuid.UUID(category))
        without_sales = sum(1 for dish in dishes if dish.recipe_id not in sold)
    return SalesPerformance(
        state=state,
        coverage=SalesCoverage(
            covered_days=len(sales.days) - len(sales.missing_days), days=len(sales.days),
            gaps=[gap.value for gap in sales.gaps], missing_days=list(sales.missing_days),
        ),
        counted_postings=ranking.counted_postings, left_out_postings=ranking.left_out_postings, total_groups=total,
        top=_rows(ordered[:_ROWS]),
        bottom=_rows(reversed(ordered[-_ROWS:])) if total > _ROWS else [],
        dishes_without_sales=without_sales,
    )  # fmt: skip


async def get_sales_menu(session: AsyncSession, ctx: SecurityContext, query: SalesMenuQuery) -> SalesMenuOut:
    loaded = await load_cycles(session, ctx)
    last = pick_cycle(loaded.summaries, None)
    uses_sales = (await get_sales_status(session, ctx)).posted_until is not None
    performance, options = None, []
    cycle: CycleRef | None = cycle_ref(last.summary) if last else None
    if uses_sales and last is not None:
        performance = await _performance(session, ctx, last.summary, query.category)
        options = [CategoryOption(id=option.id, name=option.name) for option in await list_recipe_category_options(session, ctx)]
    return SalesMenuOut(
        generated_at=loaded.now, cycle=cycle, uses_sales=uses_sales, category=query.category, category_options=options,
        performance=performance, menu_costs=await _menu_costs(session, ctx),
    )  # fmt: skip
