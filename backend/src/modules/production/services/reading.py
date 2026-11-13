"""List, cards and detail of the production orders (Production 03 §6.3 to §6.5). Read only."""

import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import (
    ItemKind,
    LotRefOut,
    SeparationCoverage,
    StockItemInfo,
    Unit,
    factor_to_base,
    shelf_life_out,
    to_display,
)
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
from src.modules.production.services.lots import lot_ref_out, order_lot_out
from src.modules.recipes import public as recipes_public
from src.modules.production.schemas.orders import (
    ConsumedLotOut,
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


def _can_view_costs(ctx: TenantContext) -> bool:
    # The inventory's rule (its can_view_costs is not in the contract): cooks never see R$
    return ctx.role != CompanyRole.COOK


def _per_display_unit(cost_per_base: Decimal | None, unit: Unit) -> Decimal | None:
    if cost_per_base is None:
        return None
    return (cost_per_base * factor_to_base(unit)).quantize(DISPLAY_COST_PLACES, rounding=ROUND_HALF_UP)


def _responsible_name(order: ProductionOrder) -> str:
    """Derived on read, no column (operational decision 48)."""
    if order.status != OrderStatus.PENDING and order.closed_by_name:
        return order.closed_by_name
    return order.created_by_name


def _list_fields(order: ProductionOrder, separation_status: str | None = None, lot: LotRefOut | None = None) -> dict:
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
        "separation_status": separation_status,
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
    statuses = await _separation_statuses(session, ctx, [o for o in orders if o.status == OrderStatus.PENDING])
    lot_ids = [o.lot_id for o in orders if o.lot_id]
    lots = await inventory_public.get_lots(session, ctx, lot_ids)
    return [
        OrderListOut(
            **_list_fields(
                order,
                statuses.get(order.id),
                lot_ref_out(_ref_of(lots[order.lot_id])) if order.lot_id in lots else None,
            )
        )
        for order in orders
    ], total


def _ref_of(info):
    return inventory_public.LotRef(
        id=info.id, code=info.code, item_id=info.item_id, item_name=info.item_name, expires_at=info.expires_at
    )


async def _separation_statuses(
    session: AsyncSession, ctx: TenantContext, pending: list[ProductionOrder]
) -> dict[uuid.UUID, str]:
    """"separated" when the separated valid stock covers each semi-prepared item of the order on
    its own, "missing" otherwise (decision 59: between orders, whoever completes first takes it).
    One call to the contract per page (D4)."""
    rows = await repository.items_of_orders(session, company_id=ctx.company_id, order_ids=[o.id for o in pending])
    item_ids = {row.item_id for items in rows.values() for row in items}
    infos = await inventory_public.get_stock_items(session, ctx, item_ids)
    semi = [item_id for item_id in item_ids if infos[item_id].kind == ItemKind.SEMI_PREPARED]
    coverage = await inventory_public.get_separation_coverage(session, ctx, semi)
    result = {}
    for order_id, items in rows.items():
        needed = [row for row in items if row.item_id in coverage]
        if needed:
            covered = all(coverage[row.item_id].separated_valid >= row.required_base for row in needed)
            result[order_id] = "separated" if covered else "missing"
    return result


async def get_summary(session: AsyncSession, ctx: TenantContext, query: OrdersSummaryQuery) -> OrdersSummaryOut:
    pending, completed, cancelled = await repository.count_summary(
        session, company_id=ctx.company_id, day_from=query.day_from, day_to=query.day_to
    )
    return OrdersSummaryOut(pending_count=pending, completed_count=completed, cancelled_count=cancelled)


def _item_ref(item: StockItemInfo) -> OrderItemRefOut:
    # Current name and unit of the item (D3)
    return OrderItemRefOut(id=item.id, name=item.name, unit=item.unit, kind=item.kind, is_active=item.is_active)


def _planned(coverage: SeparationCoverage, required, unit: Unit) -> list[ConsumedLotOut]:
    """The separated entries an order would consume now, by PVPS, cut at its requirement (V3)."""
    planned, left = [], required
    for entry in coverage.entries:
        if left <= 0:
            break
        take = min(left, entry.quantity)
        left -= take
        planned.append(
            ConsumedLotOut(
                lot=LotRefOut(id=entry.lot_id, code=entry.code, item_name="", expires_at=entry.expires_at)
                if entry.lot_id
                else None,
                quantity=to_display(take, unit),
                portions_label=entry.portions_label,
            )
        )
    return planned


def _item_out(
    row: ProductionOrderItem,
    item: StockItemInfo,
    *,
    pending: bool,
    show_costs: bool,
    coverage: SeparationCoverage | None = None,
    suggested: LotRefOut | None = None,
    consumed: list[ConsumedLotOut] | None = None,
) -> OrderItemOut:
    semi_pending = pending and coverage is not None
    planned = _planned(coverage, row.required_base, item.unit) if semi_pending else []
    for entry in planned:
        if entry.lot is not None:
            entry.lot.item_name = item.name
    return OrderItemOut(
        item=_item_ref(item),
        required_quantity=to_display(row.required_base, item.unit),
        # The physical balance: it is what the completion needs (D1)
        balance_quantity=to_display(item.balance, item.unit) if pending else None,
        status=stock_status(item.balance, row.required_base) if pending else None,
        posted_total_value=row.posted_total_value if show_costs else None,
        posted_unit_cost=_per_display_unit(row.posted_unit_cost, item.unit) if show_costs else None,
        separated_quantity=to_display(coverage.separated_valid, item.unit) if semi_pending else None,
        missing_quantity=(
            to_display(max(row.required_base - coverage.separated_valid, 0), item.unit) if semi_pending else None
        ),
        suggested_lot=suggested if semi_pending else None,
        planned_lots=planned,
        consumed_lots=consumed or [],
    )


async def get_order_out(session: AsyncSession, ctx: TenantContext, order_id: uuid.UUID) -> OrderOut:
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
    semi = [row.item_id for row in rows if items[row.item_id].kind == ItemKind.SEMI_PREPARED]
    coverage, suggestions, consumed = {}, {}, {}
    if pending and semi:
        coverage = await inventory_public.get_separation_coverage(session, ctx, semi)
        for item_id, suggestion in (await inventory_public.suggest_lots_to_separate(session, ctx, semi)).items():
            if suggestion.lot is not None:
                suggestions[item_id] = LotRefOut(
                    id=suggestion.lot.lot_id,
                    code=suggestion.lot.code,
                    item_name=items[item_id].name,
                    expires_at=suggestion.lot.expires_at,
                )
    if order.status == OrderStatus.COMPLETED:
        for allocation in (await inventory_public.get_reference_allocations(session, ctx, [order.id])).get(order.id, []):
            if allocation.movement_type != "production_use":
                continue
            consumed.setdefault(allocation.item_id, []).append(
                ConsumedLotOut(
                    lot=lot_ref_out(allocation.lot) if allocation.lot else None,
                    quantity=to_display(allocation.quantity, items[allocation.item_id].unit),
                    portions_label=None,
                )
            )
        for entries in consumed.values():
            entries.sort(key=lambda e: (e.lot is not None, e.lot.expires_at if e.lot else None or 0))
    lot = None
    if order.lot_id:
        lot = order_lot_out((await inventory_public.get_lots(session, ctx, [order.lot_id]))[order.lot_id])
    copied = (await repository.shelf_lives_of(session, company_id=ctx.company_id, order_ids=[order.id])).get(order.id, [])
    statuses = await _separation_statuses(session, ctx, [order]) if pending else {}
    fields = _list_fields(order, statuses.get(order.id))
    fields.pop("lot")
    return OrderOut(
        **fields,
        lot=lot,
        shelf_lives=[
            OrderShelfLifeOut(
                conservation_mode_id=row.conservation_mode_id,
                name=row.conservation_mode_name,
                temperature_range=row.temperature_range,
                shelf_life=shelf_life_out(row.shelf_life_hours),
            )
            for row in copied
        ],
        recipe_yield_quantity=order.recipe_yield_quantity.quantize(QUANTITY_PLACES),
        output_item=_item_ref(items[order.output_item_id]),
        closed_at=order.closed_at,
        closed_by_name=order.closed_by_name,
        loss_category=LossCategory(order.loss_category) if order.loss_category else None,
        justification=order.justification,
        items=[
            _item_out(
                row,
                items[row.item_id],
                pending=pending,
                show_costs=show_costs,
                coverage=coverage.get(row.item_id),
                suggested=suggestions.get(row.item_id),
                consumed=consumed.get(row.item_id),
            )
            for row in rows
        ],
        real_cost=order.real_cost if show_costs else None,
        real_unit_cost=_per_display_unit(order.real_unit_cost_base, unit) if show_costs else None,
        theoretical_cost=order.theoretical_cost if show_costs else None,
        theoretical_unit_cost=_per_display_unit(order.theoretical_unit_cost_base, unit) if show_costs else None,
        theoretical_missing_cost=order.theoretical_missing_cost if show_costs else None,
        loss_cost=order.loss_cost if show_costs else None,
    )
