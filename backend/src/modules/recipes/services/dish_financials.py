"""Cost, menu price and CMV % of the final dishes, for the sales and the dashboard (Tech-spec 24).
Exposed by public.py. Read only: no lock, no commit and no arithmetic of its own."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.recipes.costing import FinalDishFinancials, Health, format_code
from src.modules.recipes.database import repository
from src.modules.recipes.services.costing import compute_costs


@dataclass(frozen=True, slots=True)
class DishFinancials:
    """A final dish as its recipe screen shows it now, for one unit sold."""

    recipe_id: uuid.UUID
    code: str  # "REC-001"
    name: str
    is_active: bool
    unit_cost: Decimal  # ingredients of one portion, 2 places
    menu_price: Decimal  # one portion, 2 places, always above zero
    cmv_percent: Decimal | None  # unit_cost / menu_price x 100, 1 place; None with a missing cost
    health: Health | None  # None with a missing cost: there is no verdict on a partial cost (review R1)
    missing_cost: bool  # some ingredient without average cost counted as zero


async def get_dish_financials(
    session: AsyncSession, ctx: TenantContext, recipe_ids: Collection[uuid.UUID] | None = None
) -> dict[uuid.UUID, DishFinancials]:
    """Every active dish (None) or the ones asked by id, active or not. The numbers are the ones of
    the recipe screen. Absent: sub-recipes, unknown ids and ids of another company. R$ regardless
    of the role: hiding them from cooks is the job of whoever shows them."""
    if recipe_ids is None:
        recipe_ids = await repository.active_final_dish_ids(session, company_id=ctx.company_id)
    if not recipe_ids:  # an empty collection is never "every dish"
        return {}
    costs = await compute_costs(session, ctx, set(recipe_ids))
    recipes = await repository.load_recipes(session, company_id=ctx.company_id, recipe_ids=list(costs))
    return {
        recipe_id: DishFinancials(
            recipe_id=recipe_id,
            code=format_code(recipes[recipe_id].code_number),
            name=recipes[recipe_id].name,
            is_active=recipes[recipe_id].is_active,
            unit_cost=cost.financials.cost_per_portion,
            menu_price=cost.financials.menu_price,
            cmv_percent=None if cost.missing_cost else cost.financials.cmv_percent,
            health=None if cost.missing_cost else cost.financials.health,
            missing_cost=cost.missing_cost,
        )
        for recipe_id, cost in costs.items()
        if isinstance(cost.financials, FinalDishFinancials)
    }
