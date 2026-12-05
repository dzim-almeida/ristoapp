"""The unit CMV of the menu and the active dishes, for the dashboard (Tech-spec 20; dashboard
decisions 13 to 15 and 18 to 20). The recipe of today, read through the same costing as the panel
of recipes. No role check (D4): the caller decides who sees values. Nothing here commits."""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import normalize_name
from src.modules.recipes.costing import FinalDishFinancials, Health, format_code
from src.modules.recipes.database import repository
from src.modules.recipes.services.costing import compute_costs


@dataclass(frozen=True, slots=True)
class MenuDish:
    recipe_id: uuid.UUID
    code: str  # "REC-007"
    name: str
    category_id: uuid.UUID
    category_name: str
    cost_per_portion: Decimal  # ingredients per portion, 2 places
    menu_price: Decimal  # 2 places
    profit: Decimal  # "Lucro líquido unitário": price − consolidated cost per portion, 2 places
    cmv_percent: Decimal  # 1 place
    health: Health  # profitable | balanced | alert
    missing_cost: bool  # some ingredient has no average cost and counted as zero


@dataclass(frozen=True, slots=True)
class MenuCosts:
    total_dishes: int  # active final dishes (of the category, when asked)
    missing_cost_count: int  # of those, how many have missing_cost (D1, dashboard decision 53)
    dishes: tuple[MenuDish, ...]  # highest cmv_percent first


@dataclass(frozen=True, slots=True)
class DishRef:
    recipe_id: uuid.UUID
    name: str
    category_id: uuid.UUID


async def get_menu_costs(
    session: AsyncSession, ctx: TenantContext, *, category_id: uuid.UUID | None = None, limit: int | None = None
) -> MenuCosts:
    """The active final dishes by CMV% desc, then name without accents, then id. `limit` cuts only the
    rows; the counters count every dish of the filter."""
    if limit is not None and limit < 1:
        raise ValueError("limit must be 1 or more")
    found = await repository.active_final_dishes(session, company_id=ctx.company_id, category_id=category_id)
    costs = await compute_costs(session, ctx, [recipe.id for recipe, _ in found])
    dishes = []
    for recipe, category in found:
        cost = costs[recipe.id]
        financials = cost.financials
        assert isinstance(financials, FinalDishFinancials)
        dishes.append(
            MenuDish(
                recipe_id=recipe.id, code=format_code(recipe.code_number), name=recipe.name,
                category_id=category.id, category_name=category.name,
                cost_per_portion=financials.cost_per_portion, menu_price=financials.menu_price, profit=financials.profit,
                cmv_percent=financials.cmv_percent, health=financials.health, missing_cost=cost.missing_cost,
            )  # fmt: skip
        )
    dishes.sort(key=lambda dish: (-dish.cmv_percent, normalize_name(dish.name), dish.recipe_id))
    return MenuCosts(
        total_dishes=len(dishes),
        missing_cost_count=sum(1 for dish in dishes if dish.missing_cost),
        dishes=tuple(dishes[:limit] if limit is not None else dishes),
    )


async def get_active_dishes(
    session: AsyncSession, ctx: TenantContext, *, category_id: uuid.UUID | None = None
) -> list[DishRef]:
    """The active final dishes by name without accents and id, without costs: one query."""
    found = await repository.active_final_dishes(session, company_id=ctx.company_id, category_id=category_id)
    return [DishRef(recipe_id=recipe.id, name=recipe.name, category_id=category.id) for recipe, category in found]
