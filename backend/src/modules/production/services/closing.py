"""Completion and cancellation of production orders (Production 02 §6.3 and §6.4). The order is
locked before the items, in every action (D2): two actions on one order queue on its row."""

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import (
    InsufficientStockError,
    LotRequest,
    PortioningKind,
    ProductionPosting,
    SeparatedStockInsufficientError,
    StockOrigin,
    StockReference,
    Unit,
    base_unit_of,
    factor_to_base,
    format_quantity,
    to_base,
)
from src.modules.production import errors
from src.modules.production.constants import (
    COMPLETION_REASON,
    LABELS_PER_ORDER_MAX,
    LOSS_CATEGORY_LABELS,
    LOSS_REASON,
    QUANTITY_PLACES,
    format_code,
)
from src.modules.production.database import repository
from src.modules.production.database.model import CancelKind, OrderStatus, ProductionOrder
from src.modules.production.schemas.orders import (
    CancellationRequest,
    ClosedOrderOut,
    CompletionRequest,
    LossCancellationRequest,
    PortioningRequest,
)
from src.modules.production.services.lots import order_lot_out
from src.modules.production.services.shelf_lives import copies
from src.modules.recipes import public as recipes_public

logger = logging.getLogger(__name__)

_MONEY = Decimal("0.01")
_PERCENT = Decimal("0.01")


def _reference(order: ProductionOrder) -> StockReference:
    code = format_code(order.code_year, order.code_number)
    return StockReference(origin=StockOrigin.PRODUCTION, id=order.id, code=code)


async def _lock_pending(session: AsyncSession, ctx: SecurityContext, order_id: uuid.UUID) -> ProductionOrder:
    order = await repository.get_order(session, company_id=ctx.company_id, order_id=order_id, for_update=True)
    if order is None:
        raise errors.order_not_found()
    if order.status != OrderStatus.PENDING:
        raise errors.order_not_pending()  # also the loser of a race (D2)
    return order


async def _shortage_error(
    session: AsyncSession, ctx: SecurityContext, exc: InsufficientStockError, *, action: str
) -> Exception:
    items = await inventory_public.get_stock_items(session, ctx, [shortage.item_id for shortage in exc.shortages])
    return errors.insufficient_stock(exc.shortages, items, action=action)


async def _record_posted_values(
    session: AsyncSession, ctx: SecurityContext, order: ProductionOrder, posting: ProductionPosting
) -> None:
    """The value of each line as the ledger posted it."""
    posted = {line.item_id: line for line in posting.lines}
    for item in await repository.get_order_items(session, company_id=ctx.company_id, order_id=order.id):
        line = posted[item.item_id]
        item.posted_total_value = line.total_value
        item.posted_unit_cost = line.unit_cost


def _close(order: ProductionOrder, ctx: SecurityContext, now: datetime | None = None) -> None:
    order.closed_at = now or datetime.now(UTC)
    order.closed_by = ctx.user_id
    order.closed_by_name = ctx.name


_UNITS_OF = {"g": "kg ou g", "ml": "L ou ml", "un": "un"}


@dataclass(frozen=True, slots=True)
class _Mode:
    id: uuid.UUID
    name: str
    temperature_range: str
    hours: int


async def _shelf_lives(session: AsyncSession, ctx: SecurityContext, order: ProductionOrder) -> tuple[list[_Mode], list]:
    """The copied periods; an order opened before the lots copies the recipe's now (decision 57).
    Returns the modes and the rows still to write (written only if the completion goes on)."""
    copied = (await repository.shelf_lives_of(session, company_id=ctx.company_id, order_ids=[order.id])).get(order.id, [])
    if copied:
        modes = [_Mode(r.conservation_mode_id, r.conservation_mode_name, r.temperature_range, r.shelf_life_hours) for r in copied]
        return modes, []
    recipe = (await recipes_public.get_production_recipes(session, ctx, [order.recipe_id]))[order.recipe_id]
    if not recipe.shelf_lives:
        raise errors.recipe_without_shelf_life_on_completion()
    modes = [_Mode(line.conservation_mode_id, line.name, line.temperature_range, line.hours) for line in recipe.shelf_lives]
    return modes, copies(order, recipe.shelf_lives, at_completion=True)


def _portioning(
    order: ProductionOrder, payload: PortioningRequest | None, actual_base: Decimal, actual_quantity: Decimal
) -> tuple[PortioningKind, Decimal | None, int | None]:
    """"Lote inteiro" by default; portions in the order's unit or a smaller one (D2), within
    the real yield and up to 50 labels with the remainder (decision 46)."""
    if payload is None or payload.kind is PortioningKind.WHOLE:
        return PortioningKind.WHOLE, None, None
    base = base_unit_of(Unit(order.unit))
    if base_unit_of(payload.portion_unit) != base:
        raise errors.portion_unit_not_compatible(_UNITS_OF[base])
    portion_base = to_base(payload.portion_quantity, factor_to_base(payload.portion_unit))
    count = payload.portion_count
    if portion_base * count > actual_base:
        raise errors.portioning_exceeds_yield(
            count,
            format_quantity(payload.portion_quantity, payload.portion_unit),
            format_quantity(actual_quantity, Unit(order.unit)),
        )
    labels = count + (1 if actual_base - portion_base * count > 0 else 0)
    if labels > LABELS_PER_ORDER_MAX:
        raise errors.label_limit_exceeded(LABELS_PER_ORDER_MAX)
    return PortioningKind.PORTIONS, portion_base, count


def _out(order: ProductionOrder, lot=None) -> ClosedOrderOut:
    return ClosedOrderOut(
        id=order.id,
        code=format_code(order.code_year, order.code_number),
        status=OrderStatus(order.status),
        cancel_kind=CancelKind(order.cancel_kind) if order.cancel_kind else None,
        actual_quantity=order.actual_quantity.quantize(QUANTITY_PLACES) if order.actual_quantity is not None else None,
        yield_variance_percent=order.yield_variance_percent,
        lot=lot,
    )


async def complete_order(
    session: AsyncSession,
    ctx: SecurityContext,
    order_id: uuid.UUID,
    payload: CompletionRequest,
    *,
    device_id: uuid.UUID | None = None,
) -> ClosedOrderOut:
    """Posts the reserved items, the output at the real cost, and records the yield variance and
    the theoretical cost of the moment (decisions 14, 21 and 22). Inactive recipe and items
    complete normally (decisions 19 and 20); any yield above zero is accepted."""
    order = await _lock_pending(session, ctx, order_id)
    now = datetime.now(UTC)  # one instant for the order, the lot and its labels (Inventory 17 D2)
    actual_base = to_base(payload.actual_quantity, factor_to_base(order.unit))
    modes, new_copies = await _shelf_lives(session, ctx, order)
    if payload.conservation_mode_id is None:
        mode = modes[0]  # the first of the recipe (decision 53)
    else:
        mode = next((m for m in modes if m.id == payload.conservation_mode_id), None)
        if mode is None:
            raise errors.conservation_mode_not_allowed()
    portioning, portion_base, portion_count = _portioning(order, payload.portioning, actual_base, payload.actual_quantity)
    try:
        posting = await inventory_public.post_production_completion(
            session,
            ctx,
            _reference(order),
            output_item_id=order.output_item_id,
            output_quantity=actual_base,
            reason=COMPLETION_REASON.format(recipe_name=order.recipe_name),
            lot=LotRequest(
                conservation_mode_id=mode.id,
                conservation_mode_name=mode.name,
                temperature_range=mode.temperature_range,
                shelf_life_hours=mode.hours,
                portioning=portioning,
                portion_quantity=portion_base,
                portion_count=portion_count,
                produced_at=now,
            ),
            use_separated=True,  # the semi-prepared items leave only the separated stock (decision 59)
            device_id=device_id,
        )
    except InsufficientStockError as exc:
        raise await _shortage_error(session, ctx, exc, action="completion") from None
    except SeparatedStockInsufficientError as exc:
        items = await inventory_public.get_stock_items(session, ctx, [shortage.item_id for shortage in exc.shortages])
        raise errors.separated_stock_insufficient(exc.shortages, items) from None
    if new_copies:
        await repository.add_shelf_lives(session, new_copies)
    theoretical = (await recipes_public.get_theoretical_costs(session, ctx, [order.recipe_id]))[order.recipe_id]
    # Before touching the order: reading its items autoflushes it (CHECK by status)
    await _record_posted_values(session, ctx, order, posting)

    order.status = OrderStatus.COMPLETED
    order.actual_quantity = payload.actual_quantity
    order.actual_base = actual_base
    # Against the planned volume, already proportional to the recipe (D5)
    order.yield_variance_percent = ((actual_base - order.planned_base) / order.planned_base * 100).quantize(
        _PERCENT, rounding=ROUND_HALF_UP
    )
    order.real_cost = posting.total_value
    order.real_unit_cost_base = posting.output_unit_cost
    order.theoretical_unit_cost_base = theoretical.ingredients_unit_cost_base
    order.theoretical_cost = (theoretical.ingredients_unit_cost_base * order.planned_base).quantize(
        _MONEY, rounding=ROUND_HALF_UP
    )
    order.theoretical_missing_cost = theoretical.missing_cost
    order.conservation_mode_id = mode.id
    order.portioning = portioning
    order.portion_quantity_base = portion_base
    order.portion_count = portion_count
    order.lot_id = posting.lot.id
    order.closed_device_id = device_id
    _close(order, ctx, now)
    await session.commit()
    # No values in R$ in the log
    logger.info(
        "production_order_completed",
        extra={
            "company_id": str(ctx.company_id),
            "order_id": str(order.id),
            "actor_id": str(ctx.user_id),
            "yield_variance_percent": str(order.yield_variance_percent),
            "lot_id": str(order.lot_id),
        },
    )
    lot = (await inventory_public.get_lots(session, ctx, [order.lot_id]))[order.lot_id]
    return _out(order, order_lot_out(lot))


async def cancel_order(
    session: AsyncSession,
    ctx: SecurityContext,
    order_id: uuid.UUID,
    payload: CancellationRequest,
    *,
    device_id: uuid.UUID | None = None,
) -> ClosedOrderOut:
    """Without use: the reservation is released and nothing enters the ledger (decision 15).
    With a loss: the items leave as Perdas, never back to the shelf (decision 16). device_id:
    the operational device that cancels it (Production 17), None from the app."""
    order = await _lock_pending(session, ctx, order_id)
    if isinstance(payload, LossCancellationRequest):
        category = LOSS_CATEGORY_LABELS[payload.category]
        reason = LOSS_REASON.format(category=category, justification=payload.justification)
        try:
            # The semi-prepared items leave the separated stock first (decision 73)
            posting = await inventory_public.post_production_loss(
                session, ctx, _reference(order), reason=reason, use_separated=True, device_id=device_id
            )
        except InsufficientStockError as exc:
            raise await _shortage_error(session, ctx, exc, action="loss") from None
        # Before touching the order: reading its items autoflushes it, and the CHECK by status
        # refuses a half-closed row
        await _record_posted_values(session, ctx, order, posting)
        order.cancel_kind = CancelKind.LOSS
        order.loss_category = payload.category
        order.loss_cost = posting.total_value
    else:
        released = await inventory_public.release_reservations(session, ctx, order.id)
        assert released > 0  # a pending order always holds its reservations
        order.cancel_kind = CancelKind.UNUSED
    order.status = OrderStatus.CANCELLED
    order.justification = payload.justification
    order.closed_device_id = device_id
    _close(order, ctx)
    await session.commit()
    # Never the justification: typed texts stay out of the log
    logger.info(
        "production_order_cancelled",
        extra={
            "company_id": str(ctx.company_id),
            "order_id": str(order.id),
            "actor_id": str(ctx.user_id),
            "cancel_kind": order.cancel_kind,
        },
    )
    return _out(order)
