"""What the production module reads of the recipes (Tech-spec 09 §6.2). Exposed by public.py.
Read only: nothing here commits nor changes the costing on read."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import Unit
from src.modules.recipes.constants import UNIT_COST_PLACES
from src.modules.recipes.costing import format_code, round_half_up
from src.modules.recipes.database import repository
from src.modules.recipes.services.costing import compute_costs
from src.modules.recipes.services.shelf_lives import load_shelf_lives


class ProductionRecipeType(StrEnum):
    """Mirrors RecipeType without exporting the model."""

    FINAL_DISH = "final_dish"
    SUB_RECIPE = "sub_recipe"


@dataclass(frozen=True, slots=True)
class ProductionRecipeLine:
    item_id: uuid.UUID  # raw or semi-prepared item (production decision 6: no tree descent)
    gross_base: Decimal  # gross quantity for one recipe yield, base unit, 4 places


@dataclass(frozen=True, slots=True)
class ProductionShelfLife:
    """A conservation mode the recipe accepts and its period (Tech-spec 10 §6.4)."""

    conservation_mode_id: uuid.UUID
    name: str
    temperature_range: str
    hours: int


@dataclass(frozen=True, slots=True)
class ProductionRecipe:
    """What a production order copies from a recipe when it is opened (production decision 12)."""

    id: uuid.UUID
    code: str  # "REC-001"
    name: str
    recipe_type: ProductionRecipeType
    category_name: str
    is_active: bool
    output_item_id: uuid.UUID | None  # the semi-prepared item of a sub-recipe; None for a final dish
    yield_quantity: Decimal  # in yield_unit, 3 places
    yield_unit: Unit  # unit of control of a sub-recipe: kg, l or un (inventory Unit)
    yield_base: Decimal  # g, ml or un, 4 places
    portions: int  # what the recipe serves: portions of a dish, doses of a sub-recipe (Sales 24)
    lines: list[ProductionRecipeLine]  # by position
    shelf_lives: list[ProductionShelfLife]  # by position; empty = without shelf life (decision 56)


@dataclass(frozen=True, slots=True)
class TheoreticalCost:
    """Theoretical cost of the ingredients of one recipe yield, on read (tech-spec decision 2).
    Labor and losses of the recipe itself are out, as in the real cost (production decision 22)."""

    ingredients_cost: Decimal  # one recipe yield, 2 places
    ingredients_unit_cost_base: Decimal  # ingredients_cost ÷ yield_base, 8 places
    missing_cost: bool  # some leaf without average cost counted as zero (tech-spec decision 21)


async def get_production_recipes(
    session: AsyncSession, ctx: TenantContext, recipe_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ProductionRecipe]:
    """Recipes of any type and status, in two queries; ids of another company or unknown ones
    are absent. Refusing a final dish or an inactive recipe is the caller's rule (D1)."""
    if not recipe_ids:
        return {}
    rows = await repository.load_recipes_with_category(
        session, company_id=ctx.company_id, recipe_ids=set(recipe_ids)
    )
    recipe_ids_found = [recipe.id for recipe, _ in rows]
    lines = await repository.load_lines(session, company_id=ctx.company_id, recipe_ids=recipe_ids_found)
    shelf_lives = await load_shelf_lives(session, company_id=ctx.company_id, recipe_ids=recipe_ids_found)
    modes = await inventory_public.get_conservation_modes(
        session, ctx, {row.conservation_mode_id for rows in shelf_lives.values() for row in rows}
    )
    return {
        recipe.id: ProductionRecipe(
            id=recipe.id,
            code=format_code(recipe.code_number),
            name=recipe.name,
            recipe_type=ProductionRecipeType(recipe.recipe_type),
            category_name=category_name,
            is_active=recipe.is_active,
            output_item_id=recipe.inventory_item_id,
            yield_quantity=recipe.yield_quantity,
            yield_unit=Unit(recipe.yield_unit),
            yield_base=recipe.yield_base,
            portions=recipe.portions,
            # As stored: a semi-prepared line is not expanded (D4)
            lines=[
                ProductionRecipeLine(item_id=line.inventory_item_id, gross_base=line.gross_base)
                for line in lines.get(recipe.id, [])
            ],
            shelf_lives=[
                ProductionShelfLife(
                    conservation_mode_id=row.conservation_mode_id,
                    name=modes[row.conservation_mode_id].name,
                    temperature_range=modes[row.conservation_mode_id].temperature_range,
                    hours=row.shelf_life_hours,
                )
                for row in shelf_lives.get(recipe.id, [])
            ],
        )
        for recipe, category_name in rows
    }


async def get_recipe_ids_in_category(
    session: AsyncSession, ctx: TenantContext, category_id: uuid.UUID
) -> list[uuid.UUID]:
    """Recipes of any type and status now in the category: the order list filters by the
    current category, not the name copied at opening. Unknown or another company's: empty."""
    return await repository.recipe_ids_in_category(session, company_id=ctx.company_id, category_id=category_id)


async def get_theoretical_costs(
    session: AsyncSession, ctx: TenantContext, recipe_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, TheoreticalCost]:
    """Ingredients cost of one yield and per base unit (D2, D3). A sub-recipe in the composition
    enters at its own consolidated cost, as the recipe screen shows it. R$ regardless of the
    role: hiding them from cooks is the job of whoever shows them."""
    if not recipe_ids:
        return {}
    costs = await compute_costs(session, ctx, set(recipe_ids))
    recipes = await repository.load_recipes(session, company_id=ctx.company_id, recipe_ids=list(costs))
    return {
        recipe_id: TheoreticalCost(
            ingredients_cost=cost.ingredients_cost,
            ingredients_unit_cost_base=round_half_up(
                cost.ingredients_cost / recipes[recipe_id].yield_base, UNIT_COST_PLACES
            ),
            missing_cost=cost.missing_cost,
        )
        for recipe_id, cost in costs.items()
    }
