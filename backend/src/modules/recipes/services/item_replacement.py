"""The recipes when the unit of an item changes (Tech-spec 23): every line of the old item passes to the
new one, with the quantity through the exact ratio. Registered in the inventory by main.py."""

import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from fractions import Fraction

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    NewItem,
    RecipeChange,
    ReplacedItem,
    ReplacementChoices,
    ReplacementPlan,
    Unit,
    UnitConversion,
)
from src.modules.recipes import errors
from src.modules.recipes.costing import format_code, line_cost, net_from_factor, round_half_up
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeAuditAction, RecipeItem
from src.modules.recipes.services import history

_ONE_PLACE = Decimal("0.1")


def _change(line: RecipeItem, recipe: Recipe, item: ReplacedItem, conversion: UnitConversion) -> RecipeChange:
    """The cost of the line before and after, by the average of the item: what the owner sees change (D2)."""
    quantity = conversion.quantity(line.gross_base)
    old_cost = new_cost = deviation = None
    if item.average_cost is not None:
        old_cost = line_cost(line.gross_base, item.average_cost)
        if quantity > 0:
            new_cost = line_cost(quantity, conversion.unit_cost(item.average_cost))
            # By the quantities, not by the rounded R$: a line of cents would show a jump that is not there
            exact = conversion.exact(line.gross_base)
            ratio = Fraction(quantity) / exact - 1
            deviation = round_half_up(Decimal(ratio.numerator) * 100 / Decimal(ratio.denominator), _ONE_PLACE)
    return RecipeChange(
        recipe_id=recipe.id,
        code=format_code(recipe.code_number),
        name=recipe.name,
        is_active=recipe.is_active,
        old_quantity=line.gross_quantity,
        old_unit=Unit(line.input_unit),
        new_quantity=quantity,
        new_unit=Unit(conversion.new_base),
        old_line_cost=old_cost,
        new_line_cost=new_cost,
        deviation_percent=deviation,
        is_zero=quantity == 0,
    )


def _fingerprint(rows: list[tuple[RecipeItem, Recipe]]) -> str:
    """Changes when a recipe that uses the item is edited, and when one starts or stops using it."""
    parts = sorted(
        [str(recipe.id), recipe.updated_at.isoformat(), str(line.gross_quantity), line.input_unit, str(line.net_quantity)]
        for line, recipe in rows
    )
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


class RecipeReplacement:
    name = "recipes"

    async def plan(
        self, session: AsyncSession, ctx: SecurityContext, item: ReplacedItem, conversion: UnitConversion
    ) -> ReplacementPlan:
        rows = await repository.lines_using_item(session, company_id=ctx.company_id, item_id=item.id)
        changes = [_change(line, recipe, item, conversion) for line, recipe in rows]
        # What needs attention first: the zeros, then the largest differences, then the name (the query's order)
        changes.sort(key=lambda change: (not change.is_zero, -abs(change.deviation_percent or Decimal(0))))
        return ReplacementPlan(
            moved={"recipes": len(changes)}, recipes=tuple(changes), fingerprint=_fingerprint(rows)
        )

    async def apply(
        self,
        session: AsyncSession,
        ctx: SecurityContext,
        item: ReplacedItem,
        new_item: NewItem,
        conversion: UnitConversion,
        choices: ReplacementChoices,
    ) -> None:
        await repository.lock_company_recipes(session, company_id=ctx.company_id)
        rows = await repository.lines_using_item(session, company_id=ctx.company_id, item_id=item.id, for_update=True)
        using = {recipe.id for _, recipe in rows}
        chosen: dict = {}
        for index, (recipe_id, quantity) in enumerate(choices.recipe_quantities):
            if recipe_id not in using:
                raise errors.unit_change_recipe_invalid(index)
            if quantity <= 0 or quantity % conversion.step != 0:
                raise errors.unit_change_quantity_invalid(index)
            chosen[recipe_id] = quantity
        quantities = {
            recipe.id: chosen.get(recipe.id, conversion.quantity(line.gross_base)) for line, recipe in rows
        }
        if zeroed := [recipe.name for _, recipe in rows if quantities[recipe.id] == 0]:
            raise errors.unit_change_zero_quantity(zeroed)
        now = datetime.now(UTC)  # a plain value: the recipes go in one batch, not one statement each
        for line, recipe in rows:
            gross = quantities[recipe.id]
            before = history.line_snapshot(item.id, item.name, line)
            line.inventory_item_id = new_item.id
            line.input_unit = Unit(conversion.new_base)  # kg and l would need more than 3 places (§6.1)
            line.gross_quantity = line.gross_base = gross
            # The factor stays: how much of the item is lost in the preparation has no unit
            line.net_quantity = net_from_factor(gross, line.correction_factor) or conversion.step
            recipe.updated_at = now
            # One entry per recipe, from the old item to the new one (Tech-spec 32 §6.2)
            after = history.line_snapshot(new_item.id, new_item.name, line)
            changed = [{"name": new_item.name, "from": before, "to": after}]
            history.record(
                session,
                ctx,
                recipe,
                RecipeAuditAction.UNIT_CHANGE,
                {"items": {"added": [], "removed": [], "changed": changed}},
            )
        await session.flush()


recipe_replacement = RecipeReplacement()
