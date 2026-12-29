"""Preview and opening of production orders (Production 01 §6.7; Production 20). An order neither
reserves nor needs stock (count decision 88); items and recipes are read through their public.py."""

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import (
    BaseUnit,
    ItemKind,
    StockItemInfo,
    factor_to_base,
    normalize_name,
    to_base,
    to_display,
)
from src.modules.production import errors
from src.modules.production.constants import LOTS_TO_USE_SHOWN, QUANTITY_PLACES, format_code
from src.modules.production.database import repository
from src.modules.production.database.model import OrderStatus, ProductionOrder, ProductionOrderItem
from src.modules.production.quantities import required_base
from src.modules.production.services.lots import lot_ref_out
from src.modules.production.services.shelf_lives import copies
from src.modules.production.schemas.orders import (
    CreatedOrderOut,
    OrderItemRefOut,
    OrderPreviewOut,
    OrderSelectionRequest,
    PreviewItemOut,
    PreviewOrderOut,
    RecipeRefOut,
)
from src.modules.recipes import public as recipes_public
from src.modules.recipes.public import ProductionRecipe, ProductionRecipeType

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class _PlannedLine:
    item_id: uuid.UUID
    position: int
    required_base: Decimal


@dataclass(frozen=True, slots=True)
class _PlannedOrder:
    recipe: ProductionRecipe
    quantity: Decimal  # as sent, in the recipe's unit of control
    planned_base: Decimal
    lines: list[_PlannedLine]  # by recipe position


@dataclass(frozen=True, slots=True)
class _Selection:
    orders: list[_PlannedOrder]  # in the order sent
    items: dict[uuid.UUID, StockItemInfo]

    def required(self) -> dict[uuid.UUID, Decimal]:
        """Consolidated requirement of each item over the whole selection (decision 10)."""
        total: dict[uuid.UUID, Decimal] = {}
        for order in self.orders:
            for line in order.lines:
                total[line.item_id] = total.get(line.item_id, Decimal(0)) + line.required_base
        return total


async def _resolve(session: AsyncSession, ctx: TenantContext, payload: OrderSelectionRequest) -> _Selection:
    """The same resolution for the preview and the opening (D7). First error by kind, in the
    order duplicated → not found → not a sub-recipe → inactive (§4)."""
    seen: set[uuid.UUID] = set()
    for index, line in enumerate(payload.lines):
        if line.recipe_id in seen:
            raise errors.duplicate_recipe(index)
        seen.add(line.recipe_id)
    recipes = await recipes_public.get_production_recipes(session, ctx, seen)
    for index, line in enumerate(payload.lines):
        if line.recipe_id not in recipes:
            raise errors.recipe_not_found(index)
    for index, line in enumerate(payload.lines):
        if recipes[line.recipe_id].recipe_type is not ProductionRecipeType.SUB_RECIPE:
            raise errors.recipe_not_sub_recipe(index)  # decision 3
    for index, line in enumerate(payload.lines):
        if not recipes[line.recipe_id].is_active:
            raise errors.recipe_inactive(index)  # an inactive recipe only leaves new orders (decision 19)
    for index, line in enumerate(payload.lines):
        if not recipes[line.recipe_id].shelf_lives:
            raise errors.recipe_without_shelf_life(index)  # decision 56

    # Inactive items and semi-prepared items enter as they are (decisions 6 and 20)
    item_ids = {composition.item_id for recipe in recipes.values() for composition in recipe.lines}
    items = await inventory_public.get_stock_items(session, ctx, item_ids)
    orders = []
    for line in payload.lines:
        recipe = recipes[line.recipe_id]
        planned_base = to_base(line.quantity, factor_to_base(recipe.yield_unit))
        orders.append(
            _PlannedOrder(
                recipe=recipe,
                quantity=line.quantity,
                planned_base=planned_base,
                lines=[
                    _PlannedLine(
                        item_id=composition.item_id,
                        position=position,
                        required_base=required_base(
                            composition.gross_base,
                            planned_base,
                            recipe.yield_base,
                            BaseUnit(items[composition.item_id].base_unit),
                        ),
                    )
                    for position, composition in enumerate(recipe.lines)
                ],
            )
        )
    return _Selection(orders=orders, items=items)


def _recipe_ref(recipe: ProductionRecipe) -> RecipeRefOut:
    return RecipeRefOut(id=recipe.id, code=recipe.code, name=recipe.name, category_name=recipe.category_name)


def _item_ref(item: StockItemInfo) -> OrderItemRefOut:
    return OrderItemRefOut(id=item.id, name=item.name, unit=item.unit, kind=item.kind, is_active=item.is_active)


async def preview_orders(
    session: AsyncSession, ctx: TenantContext, payload: OrderSelectionRequest
) -> OrderPreviewOut:
    """What the recipes ask for, with the lots to use first of each semi-prepared item (count decision
    89). It says nothing of the stock. No lock and no write."""
    selection = await _resolve(session, ctx, payload)
    required = selection.required()
    semi = [item_id for item_id in required if selection.items[item_id].kind == ItemKind.SEMI_PREPARED]
    lots = await inventory_public.list_lots_to_use(session, ctx, semi, limit=LOTS_TO_USE_SHOWN)

    def item_out(item_id: uuid.UUID, quantity: Decimal) -> PreviewItemOut:
        item = selection.items[item_id]
        return PreviewItemOut(
            item=_item_ref(item),
            required_quantity=to_display(quantity, item.unit),
            use_first=[lot_ref_out(lot) for lot in lots.get(item_id, [])],
        )

    orders = [
        PreviewOrderOut(
            recipe=_recipe_ref(order.recipe),
            unit=order.recipe.yield_unit,
            quantity=order.quantity.quantize(QUANTITY_PLACES),
            recipe_yield_quantity=order.recipe.yield_quantity.quantize(QUANTITY_PLACES),
            items=[item_out(line.item_id, line.required_base) for line in order.lines],
        )
        for order in selection.orders
    ]
    consolidated = sorted(
        (item_out(item_id, quantity) for item_id, quantity in required.items()),
        key=lambda out: (normalize_name(out.item.name), out.item.id),
    )
    return OrderPreviewOut(orders=orders, items=consolidated)


async def open_orders(
    session: AsyncSession,
    ctx: SecurityContext,
    payload: OrderSelectionRequest,
    *,
    device_id: uuid.UUID | None = None,
) -> list[CreatedOrderOut]:
    """One order per recipe of the selection, with its code; all or nothing (decision 2). Any role may
    open (decision 17). device_id: the operational device that opens them (Production 17), None from
    the app."""
    await inventory_public.hold_item_references(session, ctx)  # before any other lock (Inventory 62 §6.2)
    selection = await _resolve(session, ctx, payload)
    year = datetime.now(UTC).year  # D4
    codes: list[tuple[uuid.UUID, int]] = []  # (order id, code number), in the order sent
    for _ in selection.orders:
        number = await repository.next_code_number(session, company_id=ctx.company_id, year=year)
        codes.append((uuid.uuid4(), number))

    orders, items = [], []
    for order, (order_id, number) in zip(selection.orders, codes, strict=True):
        recipe = order.recipe
        assert recipe.output_item_id is not None  # every sub-recipe has its item
        orders.append(
            ProductionOrder(
                id=order_id,
                company_id=ctx.company_id,
                created_by=ctx.user_id,
                created_by_name=ctx.name,
                opened_device_id=device_id,
                code_year=year,
                code_number=number,
                recipe_id=recipe.id,
                recipe_code=recipe.code,
                recipe_name=recipe.name,
                recipe_normalized_name=normalize_name(recipe.name),
                category_name=recipe.category_name,
                output_item_id=recipe.output_item_id,
                unit=recipe.yield_unit,
                recipe_yield_quantity=recipe.yield_quantity,
                recipe_yield_base=recipe.yield_base,
                planned_quantity=order.quantity,
                planned_base=order.planned_base,
                status=OrderStatus.PENDING,
            )
        )
        items.extend(
            ProductionOrderItem(
                company_id=ctx.company_id,
                order_id=order_id,
                item_id=line.item_id,
                position=line.position,
                required_base=line.required_base,
            )
            for line in order.lines
        )
    await repository.add_orders(session, orders, items)
    # The shelf lives of the recipe, as the composition: editing the recipe later changes nothing (decision 55)
    await repository.add_shelf_lives(
        session,
        [
            row
            for order, planned in zip(orders, selection.orders, strict=True)
            for row in copies(order, planned.recipe.shelf_lives, at_completion=False)
        ],
    )
    await session.commit()
    # No names nor quantities in the log
    logger.info(
        "production_orders_opened",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "order_ids": [str(order.id) for order in orders],
        },
    )
    return [
        CreatedOrderOut(id=order.id, code=format_code(order.code_year, order.code_number), recipe=_recipe_ref(o.recipe))
        for order, o in zip(orders, selection.orders, strict=True)
    ]
