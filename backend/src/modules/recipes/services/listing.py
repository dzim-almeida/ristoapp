"""The recipes panel: list, cards and the theoretical cost of an item (Tech-spec 04 §6).

Costs come from compute_costs on read (decision 2): without the health filter only the
page is costed; with it, every filtered recipe (D3).
"""

import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.recipes import errors
from src.modules.recipes.constants import MONEY_PLACES, PERCENT_PLACES
from src.modules.recipes.costing import FinalDishFinancials, SubRecipeFinancials, format_code, round_half_up
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeCategory, RecipeType
from src.modules.recipes.schemas.recipes import (
    HealthFilter,
    ListRecipesQuery,
    RecipeByItemOut,
    RecipeCategoryRefOut,
    RecipeListOut,
    RecipeListShelfLifeOut,
    RecipeRefOut,
    RecipesSummaryOut,
    RecipesSummaryQuery,
    RecipeStatusFilter,
    RecipeTypeCountsOut,
)
from src.modules.recipes.services.costing import RecipeCost, compute_costs
from src.modules.recipes.services.shelf_lives import list_shelf_lives

_STATUS_FILTER = {RecipeStatusFilter.ACTIVE: True, RecipeStatusFilter.INACTIVE: False}


def _shows_values(ctx: TenantContext) -> bool:
    return ctx.role != CompanyRole.COOK  # decision 31


def _row(
    recipe: Recipe,
    category: RecipeCategory,
    cost: RecipeCost,
    shows_values: bool,
    shelf_lives: dict[uuid.UUID, list[RecipeListShelfLifeOut]],
) -> RecipeListOut:
    financials = cost.financials
    is_dish = isinstance(financials, FinalDishFinancials)
    # A missing cost leaves no verdict on the dish (review R1); the costs stay, partial
    judged = is_dish and shows_values and not cost.missing_cost
    # Per portion on a dish, per dose on a sub-recipe: both are ingredients / portions
    cost_per_portion = financials.cost_per_portion
    lives = None if is_dish else shelf_lives.get(recipe.id, [])
    return RecipeListOut(
        id=recipe.id,
        code=format_code(recipe.code_number),
        name=recipe.name,
        recipe_type=RecipeType(recipe.recipe_type),
        category=RecipeCategoryRefOut(id=category.id, name=category.name, is_active=category.is_active),
        is_active=recipe.is_active,
        cost_per_portion=cost_per_portion if shows_values else None,
        menu_price=financials.menu_price if is_dish and shows_values else None,
        cmv_percent=financials.cmv_percent if judged else None,
        health=financials.health if judged else None,
        missing_cost=cost.missing_cost,
        has_shelf_life=None if is_dish else bool(lives),
        consolidated_cost=financials.consolidated_cost if shows_values else None,
        yield_quantity=recipe.yield_quantity,
        yield_unit=inventory_public.Unit(recipe.yield_unit),
        cost_per_unit=financials.cost_per_unit if not is_dish and shows_values else None,
        shelf_lives=lives,
    )


def _matches(cost: RecipeCost, health: HealthFilter) -> bool:
    if health == HealthFilter.INCOMPLETE:
        return cost.missing_cost
    return not cost.missing_cost and cost.financials.health == health


async def list_recipes(
    session: AsyncSession, ctx: TenantContext, query: ListRecipesQuery
) -> tuple[list[RecipeListOut], int]:
    shows_values = _shows_values(ctx)
    if query.health is not None and not shows_values:
        raise errors.health_filter_forbidden()

    ingredient_recipe_ids: set[uuid.UUID] = set()
    if query.search:
        # The item names live in the inventory: only through its contract (D1)
        item_ids = await inventory_public.search_item_ids(session, ctx, query.search)
        used = await repository.where_used(session, company_id=ctx.company_id, item_ids=item_ids)
        ingredient_recipe_ids = set(used)

    recipe_type = RecipeType.FINAL_DISH if query.health is not None else query.recipe_type
    if query.health is not None and query.recipe_type == RecipeType.SUB_RECIPE:
        return [], 0  # a sub-recipe has no health band
    filters = {
        "company_id": ctx.company_id,
        "search": query.search,
        "ingredient_recipe_ids": ingredient_recipe_ids,
        "category_id": query.category_id,
        "recipe_type": recipe_type,
        "is_active": _STATUS_FILTER[query.status] if query.status else None,
    }

    if query.health is None:
        rows, total = await repository.list_recipes(session, **filters, params=query)
        costs = await compute_costs(session, ctx, [recipe.id for recipe, _ in rows])
        shelf_lives = await list_shelf_lives(session, ctx, [recipe.id for recipe, _ in rows])
        return [_row(recipe, category, costs[recipe.id], shows_values, shelf_lives) for recipe, category in rows], total

    # The band comes from the cost, computed on read: filtered in Python, then paged (D2)
    rows, _ = await repository.list_recipes(session, **filters, params=None)
    costs = await compute_costs(session, ctx, [recipe.id for recipe, _ in rows])
    matching = [(recipe, category) for recipe, category in rows if _matches(costs[recipe.id], query.health)]
    page = matching[query.offset : query.offset + query.page_size]
    # Only final dishes have a health band: no shelf life to look up
    return [_row(recipe, category, costs[recipe.id], shows_values, {}) for recipe, category in page], len(matching)


def _average(values: list[Decimal], places: Decimal) -> Decimal | None:
    return round_half_up(sum(values, Decimal(0)) / len(values), places) if values else None


async def get_summary(session: AsyncSession, ctx: SecurityContext, query: RecipesSummaryQuery) -> RecipesSummaryOut:
    """The cards of the whole company, never the list filters (decision 32), optionally of one
    type (Tech-spec 20 Revision 1). Averages over the rounded values the list shows (D4), only of
    the dishes with every cost known (review R1)."""
    recipe_type = query.recipe_type
    total = await repository.count_active_recipes(session, company_id=ctx.company_id, recipe_type=recipe_type)
    by_type = await repository.count_recipes_by_type(session, company_id=ctx.company_id)
    counts = RecipeTypeCountsOut(final_dish=by_type[RecipeType.FINAL_DISH], sub_recipe=by_type[RecipeType.SUB_RECIPE])
    without_shelf_life = (
        None
        if recipe_type == RecipeType.FINAL_DISH
        else await repository.count_active_sub_recipes_without_shelf_life(session, company_id=ctx.company_id)
    )
    average_cmv_percent = average_profit = incomplete_cost = None
    if _shows_values(ctx):
        active_ids = await repository.active_recipe_ids(session, company_id=ctx.company_id, recipe_type=recipe_type)
        costs = (await compute_costs(session, ctx, active_ids)).values()
        incomplete_cost = sum(cost.missing_cost for cost in costs)
        dishes = [
            cost.financials
            for cost in costs
            if isinstance(cost.financials, FinalDishFinancials) and not cost.missing_cost
        ]
        average_cmv_percent = _average([dish.cmv_percent for dish in dishes], PERCENT_PLACES)
        average_profit = _average([dish.profit for dish in dishes], MONEY_PLACES)
    return RecipesSummaryOut(
        total_recipes=total,
        average_cmv_percent=average_cmv_percent,
        average_profit=average_profit,
        without_shelf_life=without_shelf_life,
        incomplete_cost=incomplete_cost,
        counts=counts,
    )


async def get_by_item(session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID) -> RecipeByItemOut:
    """The sub-recipe of a semi-prepared item, for its detail in the inventory (decision 10)."""
    recipe = await repository.get_recipe_by_item(session, company_id=ctx.company_id, item_id=item_id)
    if recipe is None:
        raise errors.recipe_not_found()
    financials = (await compute_costs(session, ctx, [recipe.id]))[recipe.id].financials
    assert isinstance(financials, SubRecipeFinancials)
    return RecipeByItemOut(
        recipe=RecipeRefOut(
            id=recipe.id, code=format_code(recipe.code_number), name=recipe.name, is_active=recipe.is_active
        ),
        unit=inventory_public.Unit(recipe.yield_unit),
        cost_per_unit=financials.cost_per_unit if _shows_values(ctx) else None,
    )
