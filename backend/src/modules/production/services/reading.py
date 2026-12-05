"""List, cards and detail of the production orders (Production 03 §6.3 to §6.5). Read only."""

import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import (
    ItemKind,
    LabelUseInfo,
    LotRefOut,
    StockItemInfo,
    Unit,
    factor_to_base,
    shelf_life_out,
    to_display,
)
from src.modules.production import errors
from src.modules.production.constants import (
    DISPLAY_COST_PLACES,
    LOTS_TO_USE_SHOWN,
    LOW_YIELD_PERCENT,
    QUANTITY_PLACES,
    format_code,
)
from src.modules.production.database import repository
from src.modules.production.database.model import (
    CancelKind,
    LossCategory,
    OrderStatus,
    ProductionOrder,
    ProductionOrderItem,
)
from src.modules.production.services.lots import is_cook, lot_ref_out, order_lot_out
from src.modules.recipes import public as recipes_public
from src.modules.production.schemas.orders import (
    AnyOrderOut,
    ConsumedLotOut,
    OrderCookOut,
    OrderItemCookOut,
    OrderItemOut,
    OrderShelfLifeOut,
    OrderItemRefOut,
    OrderListOut,
    OrderOut,
    OrdersQuery,
    OrdersSummaryOut,
    OrdersSummaryQuery,
    RecipeRefOut,
)


def _per_display_unit(cost_per_base: Decimal | None, unit: Unit) -> Decimal | None:
    if cost_per_base is None:
        return None
    return (cost_per_base * factor_to_base(unit)).quantize(DISPLAY_COST_PLACES, rounding=ROUND_HALF_UP)


def _responsible_name(order: ProductionOrder) -> str:
    """Derived on read, no column (operational decision 48)."""
    if order.status != OrderStatus.PENDING and order.closed_by_name:
        return order.closed_by_name
    return order.created_by_name


def _list_fields(order: ProductionOrder, lot: LotRefOut | None = None) -> dict:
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
        "responsible_name": _responsible_name(order),
        "lot": lot,
    }


async def list_orders(
    session: AsyncSession, ctx: TenantContext, query: OrdersQuery
) -> tuple[list[OrderListOut], int]:
    recipe_ids = None
    if query.category_id is not None:
        recipe_ids = await recipes_public.get_recipe_ids_in_category(session, ctx, query.category_id)
        if not recipe_ids:
            return [], 0
    orders, total = await repository.list_orders(
        session, company_id=ctx.company_id, query=query, recipe_ids=recipe_ids
    )
    lot_ids = [o.lot_id for o in orders if o.lot_id]
    lots = await inventory_public.get_lots(session, ctx, lot_ids)
    return [
        OrderListOut(
            **_list_fields(
                order,
                lot_ref_out(_ref_of(lots[order.lot_id])) if order.lot_id in lots else None,
            )
        )
        for order in orders
    ], total


def _ref_of(info):
    return inventory_public.LotRef(
        id=info.id, code=info.code, item_id=info.item_id, item_name=info.item_name, expires_at=info.expires_at
    )


async def get_summary(session: AsyncSession, ctx: TenantContext, query: OrdersSummaryQuery) -> OrdersSummaryOut:
    pending, completed, cancelled = await repository.count_summary(
        session, company_id=ctx.company_id, day_from=query.day_from, day_to=query.day_to
    )
    return OrdersSummaryOut(pending_count=pending, completed_count=completed, cancelled_count=cancelled)


def _item_ref(item: StockItemInfo) -> OrderItemRefOut:
    # Current name and unit of the item (D3)
    return OrderItemRefOut(id=item.id, name=item.name, unit=item.unit, kind=item.kind, is_active=item.is_active)


def _consumed_of_uses(uses: list[LabelUseInfo], item: StockItemInfo) -> list[ConsumedLotOut]:
    """What the labels of an item took, by lot and net of what came back, by expiry."""
    lots: dict[uuid.UUID, LabelUseInfo] = {}
    totals: dict[uuid.UUID, Decimal] = {}
    for use in uses:
        if use.item_id == item.id and use.remaining > 0:
            lots[use.lot_id] = use
            totals[use.lot_id] = totals.get(use.lot_id, Decimal(0)) + use.remaining
    ordered = sorted(lots.values(), key=lambda use: (use.expires_at, use.lot_code))
    return [
        ConsumedLotOut(
            lot=LotRefOut(id=use.lot_id, code=use.lot_code, item_name=item.name, expires_at=use.expires_at),
            quantity=to_display(totals[use.lot_id], item.unit),
        )
        for use in ordered
    ]


async def _consumed_of_lines(
    session: AsyncSession, ctx: TenantContext, order: ProductionOrder, items: dict[uuid.UUID, StockItemInfo]
) -> dict[uuid.UUID, list[ConsumedLotOut]]:
    """The lots of the Saídas of an order completed before Production 20."""
    consumed: dict[uuid.UUID, list[ConsumedLotOut]] = {}
    for allocation in (await inventory_public.get_reference_allocations(session, ctx, [order.id])).get(order.id, []):
        if allocation.movement_type != "production_use" or allocation.item_id not in items:
            continue
        consumed.setdefault(allocation.item_id, []).append(
            ConsumedLotOut(
                lot=lot_ref_out(allocation.lot) if allocation.lot else None,
                quantity=to_display(allocation.quantity, items[allocation.item_id].unit),
            )
        )
    for entries in consumed.values():
        entries.sort(key=lambda e: (e.lot is not None, e.lot.expires_at if e.lot else None or 0))
    return consumed


async def get_order_out(session: AsyncSession, ctx: TenantContext, order_id: uuid.UUID) -> AnyOrderOut:
    """The cook (and the device) gets another schema, without R$ nor stock figures (count decision 122)."""
    order = await repository.get_order(session, company_id=ctx.company_id, order_id=order_id)
    if order is None:
        raise errors.order_not_found()
    rows = await repository.get_order_items(session, company_id=ctx.company_id, order_id=order.id)
    uses = (await inventory_public.get_reference_label_uses(session, ctx, [order.id])).get(order.id, [])
    items = await inventory_public.get_stock_items(
        session, ctx, [row.item_id for row in rows] + [order.output_item_id]
    )
    pending, cook = order.status == OrderStatus.PENDING, is_cook(ctx)
    semi = [row.item_id for row in rows if items[row.item_id].kind == ItemKind.SEMI_PREPARED]
    to_use = await inventory_public.list_lots_to_use(session, ctx, semi if pending else [], limit=LOTS_TO_USE_SHOWN)
    old_lines = {}
    if order.status == OrderStatus.COMPLETED and not uses:
        old_lines = await _consumed_of_lines(session, ctx, order, items)

    def item_out(row: ProductionOrderItem) -> OrderItemCookOut:
        item = items[row.item_id]
        read = sum((use.remaining for use in uses if use.item_id == item.id), Decimal(0))
        fields = {
            "item": _item_ref(item),
            "required_quantity": to_display(row.required_base, item.unit),
            "read_quantity": to_display(read, item.unit) if item.kind == ItemKind.SEMI_PREPARED else None,
            "use_first": [lot_ref_out(lot) for lot in to_use.get(item.id, [])],
            "consumed_lots": [] if pending else _consumed_of_uses(uses, item) or old_lines.get(item.id, []),
        }
        if cook:
            return OrderItemCookOut(**fields)
        return OrderItemOut(
            **fields,
            posted_total_value=row.posted_total_value,
            posted_unit_cost=_per_display_unit(row.posted_unit_cost, item.unit),
        )

    lot = None
    if order.lot_id:
        lot = order_lot_out(ctx, (await inventory_public.get_lots(session, ctx, [order.lot_id]))[order.lot_id])
    copied = (await repository.shelf_lives_of(session, company_id=ctx.company_id, order_ids=[order.id])).get(order.id, [])
    detail = _list_fields(order) | {
        "lot": lot,
        "shelf_lives": [
            OrderShelfLifeOut(
                conservation_mode_id=row.conservation_mode_id,
                name=row.conservation_mode_name,
                temperature_range=row.temperature_range,
                shelf_life=shelf_life_out(row.shelf_life_hours),
            )
            for row in copied
        ],
        "recipe_yield_quantity": order.recipe_yield_quantity.quantize(QUANTITY_PLACES),
        "output_item": _item_ref(items[order.output_item_id]),
        "closed_at": order.closed_at,
        "closed_by_name": order.closed_by_name,
        "loss_category": LossCategory(order.loss_category) if order.loss_category else None,
        "justification": order.justification,
        "items": [item_out(row) for row in rows],
        "label_uses": await inventory_public.list_reference_uses(session, ctx, order.id) if uses else [],
    }
    if cook:
        return OrderCookOut(**detail)
    unit = Unit(order.unit)
    return OrderOut(
        **detail,
        real_cost=order.real_cost,
        real_unit_cost=_per_display_unit(order.real_unit_cost_base, unit),
        real_missing_cost=order.real_missing_cost,
        theoretical_cost=order.theoretical_cost,
        theoretical_unit_cost=_per_display_unit(order.theoretical_unit_cost_base, unit),
        theoretical_missing_cost=order.theoretical_missing_cost,
        loss_cost=order.loss_cost,
    )
