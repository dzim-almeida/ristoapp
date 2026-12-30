"""A dish saved with more than 1 portion becomes a recipe of 1 dish (Tech-spec 28; import decisions 7
and 35): divided by N, or only corrected when the quantities already are of 1 dish.

One calculation serves the preview and the application: what is shown is what is saved.
"""

import logging
import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import Unit
from src.modules.recipes import errors
from src.modules.recipes.constants import FINAL_DISH_YIELD_QUANTITY, FINAL_DISH_YIELD_UNIT
from src.modules.recipes.costing import correction_factor_of, final_dish_financials
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeAuditAction, RecipeItem, RecipeType
from src.modules.recipes.schemas.recipes import (
    RecipeCookOut,
    RecipeOut,
    SingleDishLineOut,
    SingleDishMode,
    SingleDishPreviewOut,
    SingleDishRequest,
    SingleDishValuesOut,
)
from src.modules.recipes.services import history
from src.modules.recipes.services.costing import DraftLine, compute_costs, cost_lines
from src.modules.recipes.services.import_values import split_line, split_money
from src.modules.recipes.services.recipes import _get_locked, get_recipe_out

logger = logging.getLogger(__name__)

_ZERO = Decimal("0.00")


@dataclass(frozen=True, slots=True)
class _NewLine:
    saved: RecipeItem
    name: str
    unit: Unit
    gross: Decimal
    net: Decimal
    factor: Decimal  # 4 places, as saved
    gross_base: Decimal


@dataclass(frozen=True, slots=True)
class _Conversion:
    lines: list[_NewLine]  # by position
    labor_cost: Decimal
    additional_costs: Decimal
    other_fees: Decimal


def _check(recipe: Recipe, payload: SingleDishRequest) -> None:
    if recipe.recipe_type != RecipeType.FINAL_DISH:
        raise errors.recipe_not_final_dish()
    # A second click or another tab never divides twice (D2)
    if recipe.portions == 1 or recipe.portions != payload.portions:
        raise errors.recipe_portions_changed()


async def _convert(session: AsyncSession, ctx: SecurityContext, recipe: Recipe, payload: SingleDishRequest) -> _Conversion:
    """The new values, without touching the recipe."""
    count = payload.portions if payload.mode is SingleDishMode.DIVIDE else 1
    saved = (await repository.load_lines(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(recipe.id, [])
    items = await inventory_public.get_stock_items(session, ctx, {line.inventory_item_id for line in saved})
    lines = []
    for line in saved:
        unit, gross, net = split_line(line.gross_quantity, line.net_quantity, Unit(line.input_unit), count)
        vanished = gross == 0 or net == 0
        lines.append(
            _NewLine(
                saved=line,
                name=items[line.inventory_item_id].name,
                unit=unit,
                gross=gross,
                net=net,
                factor=line.correction_factor if count == 1 or vanished else correction_factor_of(gross, net),
                gross_base=line.gross_base
                if count == 1
                else inventory_public.to_base(gross, inventory_public.factor_to_base(unit)),
            )
        )
    if zeroed := [line.name for line in lines if line.gross == 0 or line.net == 0]:
        raise errors.single_dish_quantity_zero(zeroed)
    additional, fees = recipe.additional_costs or _ZERO, recipe.other_fees or _ZERO
    if payload.merge_other_fees:
        additional, fees = additional + fees, _ZERO  # added before dividing: one rounding only
    return _Conversion(
        lines=lines,
        labor_cost=split_money(recipe.labor_cost, count),
        additional_costs=split_money(additional, count),
        other_fees=split_money(fees, count),
    )


async def preview_single_dish(
    session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID, payload: SingleDishRequest
) -> SingleDishPreviewOut:
    """How the recipe would be saved, with the cost of one dish before and after. Nothing is written."""
    recipe = await repository.get_recipe(session, company_id=ctx.company_id, recipe_id=recipe_id)
    if recipe is None:
        raise errors.recipe_not_found()
    _check(recipe, payload)
    conversion = await _convert(session, ctx, recipe, payload)
    before = (await compute_costs(session, ctx, [recipe.id]))[recipe.id].financials
    drafts = [DraftLine(item_id=line.saved.inventory_item_id, gross_base=line.gross_base) for line in conversion.lines]
    ingredients = sum((cost.cost for cost in await cost_lines(session, ctx, drafts)), _ZERO)
    after = final_dish_financials(
        ingredients,
        portions=1,
        labor=conversion.labor_cost,
        additional=conversion.additional_costs,
        fees=conversion.other_fees,
        markup=recipe.markup,
        menu_price=recipe.menu_price,
    )
    return SingleDishPreviewOut(
        portions=recipe.portions,
        items=[
            SingleDishLineOut(
                name=line.name,
                unit_before=Unit(line.saved.input_unit),
                gross_before=line.saved.gross_quantity,
                unit_after=line.unit,
                gross_after=line.gross,
            )
            for line in conversion.lines
        ],
        before=SingleDishValuesOut(
            labor_cost=before.labor_cost,
            additional_costs=before.additional_costs,
            other_fees=before.other_fees,
            cost_per_dish=before.consolidated_cost_per_portion,
        ),
        after=SingleDishValuesOut(
            labor_cost=after.labor_cost,
            additional_costs=after.additional_costs,
            other_fees=after.other_fees,
            cost_per_dish=after.consolidated_cost_per_portion,
        ),
    )


async def apply_single_dish(
    session: AsyncSession, ctx: SecurityContext, recipe_id: uuid.UUID, payload: SingleDishRequest
) -> RecipeOut | RecipeCookOut:
    """The lines keep their ids and positions. An item inactivated later doesn't stop the correction,
    so the checks of the composition aren't made again."""
    recipe = await _get_locked(session, ctx, recipe_id)
    _check(recipe, payload)
    conversion = await _convert(session, ctx, recipe, payload)
    before = await history.snapshot(session, ctx, recipe)
    for line in conversion.lines:
        line.saved.input_unit = line.unit
        line.saved.gross_quantity = line.gross
        line.saved.net_quantity = line.net
        line.saved.correction_factor = line.factor
        line.saved.gross_base = line.gross_base
    recipe.labor_cost = conversion.labor_cost
    recipe.additional_costs = conversion.additional_costs
    recipe.other_fees = conversion.other_fees
    recipe.portions = 1
    # The expected consumption of the sales divides by yield_base: an old yield of 4 would leave it 4
    # times smaller (Tech-spec 28 §6)
    recipe.yield_quantity = FINAL_DISH_YIELD_QUANTITY
    recipe.yield_unit = FINAL_DISH_YIELD_UNIT
    recipe.yield_base = FINAL_DISH_YIELD_QUANTITY
    await session.flush()
    changes = history.diff(before, await history.snapshot(session, ctx, recipe))
    history.record(session, ctx, recipe, RecipeAuditAction.SINGLE_DISH, changes)
    await session.commit()
    logger.info(
        "recipes_recipe_single_dish",
        extra={
            "company_id": str(ctx.company_id),
            "recipe_id": str(recipe.id),
            "actor_id": str(ctx.user_id),
            "mode": payload.mode.value,
            "portions": payload.portions,
            "merged_fees": payload.merge_other_fees,
        },
    )
    return await get_recipe_out(session, ctx, recipe.id)
