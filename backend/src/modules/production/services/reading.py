"""List, cards and detail of the production orders (Production 03 §6.3 to §6.5). Read only."""

import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import StockItemInfo, Unit, factor_to_base, to_display
from src.modules.production import errors
from src.modules.production.constants import DISPLAY_COST_PLACES, LOW_YIELD_PERCENT, QUANTITY_PLACES, format_code
from src.modules.production.database import repository
from src.modules.production.database.model import (
    CancelKind,
    LossCategory,
    OrderStatus,
    ProductionOrder,
    ProductionOrderItem,
)
from src.modules.production.quantities import stock_status
from src.modules.recipes import public as recipes_public
from src.modules.production.schemas.orders import (
    OrderItemOut,
    OrderItemRefOut,
    OrderListOut,
    OrderOut,
    OrdersQuery,
    OrdersSummaryOut,
    OrdersSummaryQuery,
    RecipeRefOut,
)


def _can_view_costs(ctx: SecurityContext) -> bool:
    # The inventory's rule (its can_view_costs is not in the contract): cooks never see R$
    return ctx.role != CompanyRole.COOK


def _per_display_unit(cost_per_base: Decimal | None, unit: Unit) -> Decimal | None:
    if cost_per_base is None:
        return None
    return (cost_per_base * factor_to_base(unit)).quantize(DISPLAY_COST_PLACES, rounding=ROUND_HALF_UP)


def _list_fields(order: ProductionOrder) -> dict:
    variance = order.yield_variance_percent
    actual = order.actual_quantity
    return {
        "id": order.id,
        "code": format_code(order.code_year, order.code_number),
        "created_at": order.created_at,
        "recipe": RecipeRefOut(
            id=order.recipe_id, code=order.recipe_code, name=order.recipe_name, category_name=order.category_name
        ),
        "unit": Unit(order.unit),
        "planned_quantity": order.planned_quantity.quantize(QUANTITY_PLACES),
        "actual_quantity": actual.quantize(QUANTITY_PLACES) if actual is not None else None,
        "status": OrderStatus(order.status),
        "cancel_kind": CancelKind(order.cancel_kind) if order.cancel_kind else None,
        # Calculated on read: follows the constant if the limit changes (D4)
        "low_yield": order.status == OrderStatus.COMPLETED and variance is not None and variance < LOW_YIELD_PERCENT,
        "yield_variance_percent": variance,
        "author_name": order.created_by_name,
    }


async def list_orders(
    session: AsyncSession, ctx: SecurityContext, query: OrdersQuery
) -> tuple[list[OrderListOut], int]:
    recipe_ids = None
    if query.category_id is not None:
        recipe_ids = await recipes_public.get_recipe_ids_in_category(session, ctx, query.category_id)
        if not recipe_ids:
            return [], 0
    orders, total = await repository.list_orders(
        session, company_id=ctx.company_id, query=query, recipe_ids=recipe_ids
    )
    return [OrderListOut(**_list_fields(order)) for order in orders], total


async def get_summary(session: AsyncSession, ctx: SecurityContext, query: OrdersSummaryQuery) -> OrdersSummaryOut:
    pending, completed, cancelled = await repository.count_summary(
        session, company_id=ctx.company_id, day_from=query.day_from, day_to=query.day_to
    )
    return OrdersSummaryOut(pending_count=pending, completed_count=completed, cancelled_count=cancelled)


def _item_ref(item: StockItemInfo) -> OrderItemRefOut:
    # Current name and unit of the item (D3)
    return OrderItemRefOut(id=item.id, name=item.name, unit=item.unit, kind=item.kind, is_active=item.is_active)


def _item_out(
    row: ProductionOrderItem, item: StockItemInfo, *, pending: bool, show_costs: bool
) -> OrderItemOut:
    return OrderItemOut(
        item=_item_ref(item),
        required_quantity=to_display(row.required_base, item.unit),
        # The physical balance: it is what the completion needs (D1)
        balance_quantity=to_display(item.balance, item.unit) if pending else None,
        status=stock_status(item.balance, row.required_base) if pending else None,
        posted_total_value=row.posted_total_value if show_costs else None,
        posted_unit_cost=_per_display_unit(row.posted_unit_cost, item.unit) if show_costs else None,
    )


async def get_order_out(session: AsyncSession, ctx: SecurityContext, order_id: uuid.UUID) -> OrderOut:
    order = await repository.get_order(session, company_id=ctx.company_id, order_id=order_id)
    if order is None:
        raise errors.order_not_found()
    rows = await repository.get_order_items(session, company_id=ctx.company_id, order_id=order.id)
    items = await inventory_public.get_stock_items(
        session, ctx, [row.item_id for row in rows] + [order.output_item_id]
    )
    pending = order.status == OrderStatus.PENDING
    show_costs = _can_view_costs(ctx)
    unit = Unit(order.unit)
    return OrderOut(
        **_list_fields(order),
        recipe_yield_quantity=order.recipe_yield_quantity.quantize(QUANTITY_PLACES),
        output_item=_item_ref(items[order.output_item_id]),
        closed_at=order.closed_at,
        closed_by_name=order.closed_by_name,
        loss_category=LossCategory(order.loss_category) if order.loss_category else None,
        justification=order.justification,
        items=[_item_out(row, items[row.item_id], pending=pending, show_costs=show_costs) for row in rows],
        real_cost=order.real_cost if show_costs else None,
        real_unit_cost=_per_display_unit(order.real_unit_cost_base, unit) if show_costs else None,
        theoretical_cost=order.theoretical_cost if show_costs else None,
        theoretical_unit_cost=_per_display_unit(order.theoretical_unit_cost_base, unit) if show_costs else None,
        theoretical_missing_cost=order.theoretical_missing_cost if show_costs else None,
        loss_cost=order.loss_cost if show_costs else None,
    )
