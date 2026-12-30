"""Validation and conversion of the composition lines (Tech-spec 03 §4.4, §6.1)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import StockItemInfo, Unit
from src.modules.recipes import errors
from src.modules.recipes.costing import correction_factor_of, net_from_factor
from src.modules.recipes.database.model import Recipe, RecipeItem
from src.modules.recipes.schemas.recipes import LineRequest


@dataclass(frozen=True, slots=True)
class ValidLine:
    index: int
    item: StockItemInfo
    unit: Unit
    gross_quantity: Decimal
    net_quantity: Decimal
    correction_factor: Decimal  # 4 places
    gross_base: Decimal


def valid_line(index: int, item: StockItemInfo, unit: Unit, gross: Decimal, net: Decimal) -> ValidLine:
    """A checked line with its derived factor and gross base."""
    return ValidLine(
        index=index,
        item=item,
        unit=unit,
        gross_quantity=gross,
        net_quantity=net,
        correction_factor=correction_factor_of(gross, net),
        gross_base=inventory_public.to_base(gross, inventory_public.factor_to_base(unit)),
    )


async def validate_lines(
    session: AsyncSession,
    ctx: SecurityContext,
    lines: Sequence[LineRequest],
    *,
    previous_item_ids: frozenset[uuid.UUID] = frozenset(),
) -> list[ValidLine]:
    """The checks of §4.4 in order, line by line, with one get_stock_items call for every
    line. An inactive item already in the recipe stays accepted on edit (decision 15)."""
    stock = await inventory_public.get_stock_items(session, ctx, {line.inventory_item_id for line in lines})
    seen: set[uuid.UUID] = set()
    valid: list[ValidLine] = []
    for index, line in enumerate(lines):
        item = stock.get(line.inventory_item_id)
        if item is None:
            raise errors.composition_item_not_found(index)
        if not item.is_active and item.id not in previous_item_ids:
            raise errors.composition_item_inactive(index)
        if item.id in seen:
            raise errors.duplicate_item(index)
        seen.add(item.id)
        if not inventory_public.is_compatible(line.unit, item.base_unit):
            raise errors.unit_not_allowed(index)
        if line.net_quantity is not None:
            net = line.net_quantity
        else:
            net = net_from_factor(line.gross_quantity, line.correction_factor)
            if net == 0:
                raise errors.net_quantity_zero(index)
        valid.append(valid_line(index, item, line.unit, line.gross_quantity, net))
    return valid


def to_rows(recipe: Recipe, lines: Sequence[ValidLine]) -> list[RecipeItem]:
    """Unit and quantities as typed, the derived factor and the gross base (decision 12)."""
    return [
        RecipeItem(
            company_id=recipe.company_id,
            recipe_id=recipe.id,
            inventory_item_id=line.item.id,
            position=position,
            input_unit=line.unit,
            gross_quantity=line.gross_quantity,
            net_quantity=line.net_quantity,
            correction_factor=line.correction_factor,
            gross_base=line.gross_base,
        )
        for position, line in enumerate(lines)
    ]
