"""Completion and cancellation of production orders (Production 02 §6.3 and §6.4). The order is
locked before the items, in every action (D2): two actions on one order queue on its row."""

import logging
import uuid
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import (
    InsufficientStockError,
    ProductionPosting,
    StockOrigin,
    StockReference,
    factor_to_base,
    to_base,
)
from src.modules.production import errors
from src.modules.production.constants import (
    COMPLETION_REASON,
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
)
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


def _close(order: ProductionOrder, ctx: SecurityContext) -> None:
    order.closed_at = datetime.now(UTC)
    order.closed_by = ctx.user_id
    order.closed_by_name = ctx.name


def _out(order: ProductionOrder) -> ClosedOrderOut:
    return ClosedOrderOut(
        id=order.id,
        code=format_code(order.code_year, order.code_number),
        status=OrderStatus(order.status),
        cancel_kind=CancelKind(order.cancel_kind) if order.cancel_kind else None,
        actual_quantity=order.actual_quantity.quantize(QUANTITY_PLACES) if order.actual_quantity is not None else None,
        yield_variance_percent=order.yield_variance_percent,
    )


async def complete_order(
    session: AsyncSession, ctx: SecurityContext, order_id: uuid.UUID, payload: CompletionRequest
) -> ClosedOrderOut:
    """Posts the reserved items, the output at the real cost, and records the yield variance and
    the theoretical cost of the moment (decisions 14, 21 and 22). Inactive recipe and items
    complete normally (decisions 19 and 20); any yield above zero is accepted."""
    order = await _lock_pending(session, ctx, order_id)
    actual_base = to_base(payload.actual_quantity, factor_to_base(order.unit))
    try:
        posting = await inventory_public.post_production_completion(
            session,
            ctx,
            _reference(order),
            output_item_id=order.output_item_id,
            output_quantity=actual_base,
            reason=COMPLETION_REASON.format(recipe_name=order.recipe_name),
        )
    except InsufficientStockError as exc:
        raise await _shortage_error(session, ctx, exc, action="completion") from None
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
    _close(order, ctx)
    await session.commit()
    # No values in R$ in the log
    logger.info(
        "production_order_completed",
        extra={
            "company_id": str(ctx.company_id),
            "order_id": str(order.id),
            "actor_id": str(ctx.user_id),
            "yield_variance_percent": str(order.yield_variance_percent),
        },
    )
    return _out(order)


async def cancel_order(
    session: AsyncSession, ctx: SecurityContext, order_id: uuid.UUID, payload: CancellationRequest
) -> ClosedOrderOut:
    """Without use: the reservation is released and nothing enters the ledger (decision 15).
    With a loss: the items leave as Perdas, never back to the shelf (decision 16)."""
    order = await _lock_pending(session, ctx, order_id)
    if isinstance(payload, LossCancellationRequest):
        category = LOSS_CATEGORY_LABELS[payload.category]
        reason = LOSS_REASON.format(category=category, justification=payload.justification)
        try:
            posting = await inventory_public.post_production_loss(session, ctx, _reference(order), reason=reason)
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
