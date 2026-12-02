"""Costs of recipes and of unsaved lines, computed on read (Tech-spec 02 §6.5, decision 2).

The tree is loaded in a fixed number of queries (closure, recipes, lines, stock items) and
each recipe is costed once, in Python (Tech-spec 02 D3). Nothing is stored.
"""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.recipes.costing import (
    FinalDishFinancials,
    HealthBands,
    SubRecipeFinancials,
    final_dish_financials,
    line_cost,
    sub_recipe_financials,
)
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeItem, RecipeType
from src.modules.settings import public as settings_public


@dataclass(frozen=True, slots=True)
class LineCost:
    item_id: uuid.UUID
    sub_recipe_id: uuid.UUID | None  # the item is a semi-prepared item with this recipe
    cost: Decimal  # 2 places
    missing_cost: bool  # a leaf without average cost below this line counted as zero (decision 21)


@dataclass(frozen=True, slots=True)
class RecipeCost:
    lines: list[LineCost]  # by position
    ingredients_cost: Decimal
    missing_cost: bool
    financials: FinalDishFinancials | SubRecipeFinancials


@dataclass(frozen=True, slots=True)
class DraftLine:
    """A line not saved yet: the item and the gross quantity in its base unit."""

    item_id: uuid.UUID
    gross_base: Decimal


class _Graph:
    """The loaded closure: recipes, their lines, the sub-recipe of each item and the
    average cost of every item used by a line."""

    def __init__(
        self,
        recipes: dict[uuid.UUID, Recipe],
        lines: dict[uuid.UUID, list[RecipeItem]],
        stock: dict[uuid.UUID, inventory_public.StockItemInfo],
        bands: HealthBands,
    ) -> None:
        self.recipes = recipes
        self.bands = bands
        self.lines = lines
        self.stock = stock
        self.sub_recipe_of = {
            recipe.inventory_item_id: recipe.id for recipe in recipes.values() if recipe.inventory_item_id
        }
        self._costs: dict[uuid.UUID, RecipeCost] = {}
        self._visiting: set[uuid.UUID] = set()

    def line(self, item_id: uuid.UUID, gross_base: Decimal) -> LineCost:
        sub_recipe_id = self.sub_recipe_of.get(item_id)
        if sub_recipe_id is not None:
            sub_cost = self.recipe(sub_recipe_id)
            assert isinstance(sub_cost.financials, SubRecipeFinancials)
            # What the sub-recipe passes on: its theoretical cost per base unit (decision 21)
            return LineCost(
                item_id=item_id,
                sub_recipe_id=sub_recipe_id,
                cost=line_cost(gross_base, sub_cost.financials.unit_cost_base),
                missing_cost=sub_cost.missing_cost,
            )
        info = self.stock.get(item_id)
        if info is None:
            raise RuntimeError("recipe line item missing from the inventory")  # FK RESTRICT forbids it
        return LineCost(
            item_id=item_id,
            sub_recipe_id=None,
            cost=line_cost(gross_base, info.average_cost),
            missing_cost=info.average_cost is None,
        )

    def recipe(self, recipe_id: uuid.UUID) -> RecipeCost:
        cached = self._costs.get(recipe_id)
        if cached is not None:
            return cached
        if recipe_id in self._visiting:
            raise RuntimeError("recipe cycle")  # never with the lock of Tech-spec 03
        self._visiting.add(recipe_id)
        recipe = self.recipes[recipe_id]
        lines = [self.line(line.inventory_item_id, line.gross_base) for line in self.lines.get(recipe_id, [])]
        self._visiting.discard(recipe_id)
        ingredients = sum((line.cost for line in lines), Decimal("0.00"))
        cost = RecipeCost(
            lines=lines,
            ingredients_cost=ingredients,
            missing_cost=any(line.missing_cost for line in lines),
            financials=financials_of(recipe, ingredients, self.bands),
        )
        self._costs[recipe_id] = cost
        return cost


async def load_bands(session: AsyncSession, ctx: TenantContext) -> HealthBands:
    """The bands in force for the company of the context: one query (Tech-spec 17 D2)."""
    return HealthBands.from_parameters(await settings_public.get_parameters(session, ctx.company_id))


def financials_of(
    recipe: Recipe, ingredients: Decimal, bands: HealthBands
) -> FinalDishFinancials | SubRecipeFinancials:
    if recipe.recipe_type == RecipeType.FINAL_DISH:
        return final_dish_financials(
            ingredients,
            portions=recipe.portions,
            labor=recipe.labor_cost,
            additional=recipe.additional_costs,
            fees=recipe.other_fees,
            markup=recipe.markup,
            menu_price=recipe.menu_price,
            bands=bands,
        )
    # The yield of a sub-recipe is typed in its unit of control (Tech-spec 03 §4)
    return sub_recipe_financials(
        ingredients,
        portions=recipe.portions,
        yield_quantity=recipe.yield_quantity,
        yield_base=recipe.yield_base,
        labor=recipe.labor_cost,
        losses=recipe.losses_cost,
    )


async def _load_graph(
    session: AsyncSession,
    ctx: TenantContext,
    roots: Collection[uuid.UUID],
    bands: HealthBands | None = None,
) -> _Graph:
    """Always the same queries, whatever the size of the tree. Bands already read by the
    caller are reused: one read of the parameters per costing call (Tech-spec 17 D2)."""
    recipe_ids = await repository.closure_down(session, company_id=ctx.company_id, recipe_ids=roots)
    recipes = await repository.load_recipes(session, company_id=ctx.company_id, recipe_ids=recipe_ids)
    lines = await repository.load_lines(session, company_id=ctx.company_id, recipe_ids=recipe_ids)
    item_ids = {line.inventory_item_id for recipe_lines in lines.values() for line in recipe_lines}
    stock = await inventory_public.get_stock_items(session, ctx, item_ids)
    return _Graph(recipes, lines, stock, bands or await load_bands(session, ctx))


async def compute_costs(
    session: AsyncSession, ctx: TenantContext, recipe_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, RecipeCost]:
    """Costs of the given recipes on read (decision 2), in a fixed number of queries.
    Ids of another company or unknown ones are absent from the result."""
    graph = await _load_graph(session, ctx, set(recipe_ids))
    return {recipe_id: graph.recipe(recipe_id) for recipe_id in recipe_ids if recipe_id in graph.recipes}


async def cost_lines(
    session: AsyncSession,
    ctx: SecurityContext,
    lines: Sequence[DraftLine],
    bands: HealthBands | None = None,
) -> list[LineCost]:
    """Costs of lines that are not saved yet (preview and the initial balance of a new
    sub-recipe, Tech-spec 03): each line costs as in a saved recipe."""
    item_ids = {line.item_id for line in lines}
    sub_recipes = await repository.recipes_by_item(session, company_id=ctx.company_id, item_ids=item_ids)
    graph = await _load_graph(session, ctx, set(sub_recipes.values()), bands)
    # Raw items of the draft are leaves the closure doesn't reach
    leaves = item_ids - graph.stock.keys() - graph.sub_recipe_of.keys()
    graph.stock |= await inventory_public.get_stock_items(session, ctx, leaves)
    return [graph.line(line.item_id, line.gross_base) for line in lines]
