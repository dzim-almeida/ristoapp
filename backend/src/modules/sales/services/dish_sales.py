"""How much each dish and resale item sold inside windows of days, for the dashboard (Sales 44). The windows are
judged once, by `expected.py`: a week posted twice never counts twice. Read only. Exposed by public.py."""

import uuid
from collections import defaultdict
from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.sales.database import repository
from src.modules.sales.database.model import LinkTarget, SalePostingProduct
from src.modules.sales.services.coverage_days import SalesWindow
from src.modules.sales.services.expected import comparable_postings, read_windows


@dataclass(frozen=True, slots=True)
class DishSales:
    """A dish or a resale item inside one window. Exactly one of the ids is filled."""

    recipe_id: uuid.UUID | None
    item_id: uuid.UUID | None  # resale item, as recorded
    sold: Decimal  # units, 3 places
    costed_units: Decimal  # the ones with a whole cost recorded (Sales 23)
    cost_value: Decimal  # R$ of costed_units
    menu_value: Decimal  # menu price x units, over costed_units; zero for a resale item
    priced_units: Decimal  # the ones with a revenue
    revenue: Decimal  # R$ of priced_units


@dataclass(frozen=True, slots=True)
class WindowDishSales:
    dishes: tuple[DishSales, ...] | None  # None when the days cannot be compared
    ignored_products: int  # sold products marked as "Ignorar": the recipes expected nothing for them
    missing_cost_products: int  # dishes and items recorded with some ingredient without cost


def _sum(products: Iterable[SalePostingProduct]) -> WindowDishSales:
    """§6.2. Quantities and values, never means: whoever adds up windows divides once, at the end."""
    totals: dict[tuple[uuid.UUID | None, uuid.UUID | None], list[Decimal]] = {}
    ignored: set[str] = set()
    missing: set[tuple[uuid.UUID | None, uuid.UUID | None]] = set()
    for product in products:
        if product.target_kind == LinkTarget.IGNORE:
            ignored.add(product.product_key or product.product_name)
            continue
        key = (product.recipe_id, product.item_id)
        total = totals.setdefault(key, [Decimal(0)] * 6)
        total[0] += product.quantity
        if product.missing_cost:
            missing.add(key)
        elif product.unit_cost is not None:  # null: a sale from before the recorded cost (Sales 23)
            total[1] += product.quantity
            total[2] += product.quantity * product.unit_cost
            total[3] += product.quantity * (product.menu_price or 0)
        if product.revenue is not None:
            total[4] += product.quantity
            total[5] += product.revenue
    dishes = tuple(DishSales(recipe_id, item_id, *total) for (recipe_id, item_id), total in totals.items())
    return WindowDishSales(dishes, len(ignored), len(missing))


async def get_dish_sales[K: Hashable](
    session: AsyncSession, ctx: TenantContext, windows: Mapping[K, SalesWindow]
) -> dict[K, WindowDishSales]:
    """What each dish and resale item sold inside each window, every key answered. Without a revenue the
    quantity still counts (decision 219). Up to four queries, whatever the windows."""
    readings = await read_windows(session, ctx, windows.values())
    products: dict[uuid.UUID, list[SalePostingProduct]] = defaultdict(list)
    for product in await repository.products_of_postings(
        session, company_id=ctx.company_id, posting_ids=comparable_postings(readings)
    ):
        products[product.posting_id].append(product)
    found = {
        window: WindowDishSales(None, 0, 0)
        if reading.gaps
        else _sum(product for posting in reading.whole for product in products[posting.id])
        for window, reading in readings.items()
    }
    return {key: found[window] for key, window in windows.items()}


async def get_posted_days(session: AsyncSession, ctx: TenantContext) -> SalesWindow | None:
    """From the first to the last day of the confirmed postings; None when nothing was ever posted."""
    first = await repository.first_period_start(session, company_id=ctx.company_id)
    last, _ = await repository.posting_status_figures(session, company_id=ctx.company_id)
    return SalesWindow(first, last) if first is not None and last is not None else None
