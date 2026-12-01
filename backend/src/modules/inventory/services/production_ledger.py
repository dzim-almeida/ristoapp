"""Ledger lines of a production order, written only through public.py (Transactions 11 §6.4;
production decisions 21 to 25). The contract posts the document's own reservations (D1).
Nothing here commits: the caller's use case owns the transaction. Errors are the contract's
own exceptions, never the API's."""

import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import MONEY_PLACES, MOVEMENT_REASON_MAX_LENGTH
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    MovementType,
    ReservationStatus,
    StockMovement,
    StockReservation,
)
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.lots import CreatedLot, LotAllocationInfo, LotRequest
from src.modules.inventory.services.reservations import StockReference, StockShortage
from src.modules.inventory.units import factor_to_base, is_exact_in_base, to_display
from src.modules.inventory.valuation import moving_average_after, round_half_up, unit_cost

logger = logging.getLogger(__name__)


class SeparatedStockInsufficientError(InventoryContractError):
    """The separated valid stock does not cover a semi-prepared line of an order (decision 59)."""

    def __init__(self, shortages: list[StockShortage]) -> None:  # available = separated valid
        super().__init__("separated stock is not enough for the order")
        self.shortages = shortages


@dataclass(frozen=True, slots=True)
class PostedLine:
    """An outgoing line written for a production order. Base unit; values positive."""

    item_id: uuid.UUID
    quantity: Decimal  # base unit
    total_value: Decimal  # 2 places
    unit_cost: Decimal  # average cost of the moment, per base unit, 8 places
    allocations: list[LotAllocationInfo] = field(default_factory=list)  # semi-prepared only (Inventory 17)


@dataclass(frozen=True, slots=True)
class ProductionPosting:
    lines: list[PostedLine]  # one per reserved item, ordered by item id
    total_value: Decimal  # sum of the lines, 2 places
    output_unit_cost: Decimal | None  # per base unit of the output, 8 places; None for a loss
    lot: CreatedLot | None = None  # the lot of the output, when the caller asked for one (Inventory 17)


class InsufficientStockError(InventoryContractError):
    """The physical balance does not cover a reserved quantity (production decision 14)."""

    def __init__(self, shortages: list[StockShortage]) -> None:  # available = physical balance
        super().__init__("stock is not enough for the posting")
        self.shortages = shortages


async def _reservations(
    session: AsyncSession, ctx: SecurityContext, reference: StockReference
) -> list[StockReservation]:
    reservations = await repository.reservations_of(session, company_id=ctx.company_id, reference_id=reference.id)
    if not reservations:
        # Already completed, cancelled, or a document of another company
        raise InventoryContractError("the reference has no active reservation")
    if any(r.origin != reference.origin or r.reference_code != reference.code for r in reservations):
        raise InventoryContractError("the reference does not match its reservations")
    return reservations


async def _lock_items(
    session: AsyncSession, ctx: SecurityContext, item_ids: set[uuid.UUID]
) -> dict[uuid.UUID, InventoryItem]:
    """One at a time in id order, as reserve_stock does (Inventory 14 D7)."""
    items = {}
    for item_id in sorted(item_ids):
        item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
        if item is None:
            raise InventoryContractError("unknown item")
        items[item_id] = item
    return items


def _input_of(item: InventoryItem, base_quantity: Decimal) -> tuple[Unit, Decimal, Decimal]:
    """(display unit, quantity in it, factor): the line reads as if typed in the display unit."""
    unit = Unit(item.unit)
    return unit, to_display(base_quantity, unit), factor_to_base(unit)


async def _post_outgoing(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    reservations: list[StockReservation],
    items: dict[uuid.UUID, InventoryItem],
    *,
    movement_type: MovementType,
    reason: str | None,
    now: datetime,
    use_separated: bool = False,
    device_id: uuid.UUID | None = None,
) -> list[PostedLine]:
    """One outgoing line per reservation at the average of the moment; all or nothing (D2).
    Inactive items are posted too (production decision 20). A Saída of a semi-prepared item
    never takes an expired lot (decision 70): that part is not available to it."""
    latest = {
        r.item_id: await repository.latest_line(session, company_id=ctx.company_id, item_id=r.item_id)
        for r in reservations
    }
    expired = {}
    if movement_type == MovementType.PRODUCTION_USE:
        figures = await repository.lot_figures_by_item(
            session, company_id=ctx.company_id, item_ids=[r.item_id for r in reservations], now=now
        )
        expired = {item_id: figure.expired for item_id, figure in figures.items()}
    shortages = []
    for reservation in reservations:
        balance = latest[reservation.item_id].balance_after if latest[reservation.item_id] else Decimal(0)
        available = balance - expired.get(reservation.item_id, Decimal(0))
        if reservation.quantity > available:
            shortages.append(
                StockShortage(item_id=reservation.item_id, required=reservation.quantity, available=available)
            )
    if shortages:
        raise InsufficientStockError(shortages)
    if use_separated and movement_type == MovementType.PRODUCTION_USE:
        # The order consumes only the separated valid stock of a semi-prepared item (decision 59)
        semi = [r for r in reservations if items[r.item_id].kind == ItemKind.SEMI_PREPARED]
        held = await repository.separated_figures(
            session, company_id=ctx.company_id, item_ids=[r.item_id for r in semi], now=now
        )
        missing = [
            StockShortage(item_id=r.item_id, required=r.quantity, available=held[r.item_id].valid if r.item_id in held else Decimal(0))
            for r in semi
            if r.quantity > (held[r.item_id].valid if r.item_id in held else Decimal(0))
        ]
        if missing:
            raise SeparatedStockInsufficientError(missing)

    posted = []
    for reservation in reservations:
        line = latest[reservation.item_id]
        assert line is not None and line.average_cost_after is not None  # a positive balance has an average
        average = line.average_cost_after
        value = round_half_up(reservation.quantity * average, MONEY_PLACES)
        unit, input_quantity, factor = _input_of(items[reservation.item_id], reservation.quantity)
        movement = await ledger.append(
            session,
            ctx,
            StockMovement(
                item_id=reservation.item_id,
                movement_type=movement_type,
                input_quantity=-input_quantity,
                input_unit=unit,
                applied_factor=factor,
                quantity=-reservation.quantity,
                total_value=-value,
                unit_cost=average,
                average_cost_after=average,
                reason=reason,
                origin=reference.origin,
                reference_id=reference.id,
                reference_code=reference.code,
            ),
            device_id=device_id,
            effective_at=now,
        )
        order = lots.AllocationOrder.OUTGOING if movement_type == MovementType.PRODUCTION_USE else lots.AllocationOrder.LOSS
        allocations = await lots.allocate(
            session, ctx, items[reservation.item_id], movement, order=order, now=now, use_separated=use_separated
        )
        posted.append(
            PostedLine(
                item_id=reservation.item_id,
                quantity=reservation.quantity,
                total_value=value,
                unit_cost=average,
                allocations=allocations,
            )
        )
    return posted


async def _consume(
    session: AsyncSession, ctx: SecurityContext, reference: StockReference, *, expected: int, kind: str, lines: int
) -> None:
    consumed = await repository.settle_reservations(
        session, company_id=ctx.company_id, reference_id=reference.id, status=ReservationStatus.CONSUMED
    )
    if consumed != expected:
        # Settled by a concurrent transaction after they were read: the caller rolls back
        raise InventoryContractError("the reservations changed during the posting")
    # No values, as the other logs of the module
    logger.info(
        "inventory_production_posted",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "reference_id": str(reference.id),
            "lines": lines,
            "kind": kind,
        },
    )


async def post_production_completion(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    *,
    output_item_id: uuid.UUID,
    output_quantity: Decimal,
    reason: str | None,
    lot: LotRequest | None = None,
    use_separated: bool = False,
    device_id: uuid.UUID | None = None,
) -> ProductionPosting:
    """Saídas of the reserved items and the Entrada de produção of the semi-prepared item at the
    real cost: Σ (quantity × average of the moment) ÷ output (production decision 21). With
    `lot`, the Entrada creates the lot of the order (Inventory 17 §6.6; decisions 43 and 54);
    without it, the output goes to "Sem lote". With `use_separated`, each semi-prepared line
    consumes the separated stock by PVPS and the lack of it raises
    SeparatedStockInsufficientError before anything is written (Inventory 18 §6.8)."""
    reservations = await _reservations(session, ctx, reference)
    reserved_ids = {r.item_id for r in reservations}
    if output_item_id in reserved_ids:
        raise InventoryContractError("the output cannot be one of the reserved items")
    if output_quantity <= 0:
        raise InventoryContractError("the output quantity must be above zero")
    if reason is not None and len(reason) > MOVEMENT_REASON_MAX_LENGTH:
        raise InventoryContractError(f"the reason must have up to {MOVEMENT_REASON_MAX_LENGTH} characters")
    items = await _lock_items(session, ctx, reserved_ids | {output_item_id})
    output = items[output_item_id]
    if output.kind != ItemKind.SEMI_PREPARED:
        raise InventoryContractError("the output must be a semi-prepared item")
    if not is_exact_in_base(output_quantity, BaseUnit(output.base_unit)):
        raise InventoryContractError("the output quantity must be exact in the base unit")

    now = lot.produced_at if lot is not None else lots.now_utc()
    posted = await _post_outgoing(
        session,
        ctx,
        reference,
        reservations,
        items,
        movement_type=MovementType.PRODUCTION_USE,
        reason=reason,
        now=now,
        use_separated=use_separated,
        device_id=device_id,
    )
    total = sum((line.total_value for line in posted), Decimal("0.00"))
    stock_lot = created = None
    if lot is not None:
        consumed = [
            allocation
            for line in posted
            if items[line.item_id].kind == ItemKind.SEMI_PREPARED
            for allocation in line.allocations
        ]
        stock_lot, created = await lots.create_lot(
            session,
            ctx,
            item=output,
            origin=reference.origin,
            reference_id=reference.id,
            code=reference.code,
            request=lot,
            output_quantity=output_quantity,
            consumed=consumed,
        )
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=output.id)
    balance = latest.balance_after if latest else Decimal(0)
    average = latest.average_cost_after if latest else None
    cost = unit_cost(total, output_quantity)
    unit, input_quantity, factor = _input_of(output, output_quantity)
    entry = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=output.id,
            movement_type=MovementType.PRODUCTION_OUTPUT,
            lot_id=stock_lot.id if stock_lot else None,  # only this line carries the lot (decision 47)
            input_quantity=input_quantity,
            input_unit=unit,
            applied_factor=factor,
            quantity=output_quantity,
            total_value=total,
            unit_cost=cost,
            # Document §4.3: the same moving average as any entry with cost
            average_cost_after=moving_average_after(balance, average, output_quantity, total),
            reason=reason,
            origin=reference.origin,
            reference_id=reference.id,
            reference_code=reference.code,
        ),
        device_id=device_id,
        effective_at=now,
    )
    await lots.allocate(session, ctx, output, entry, order=lots.AllocationOrder.INCOMING, lot=stock_lot, now=now)
    await _consume(session, ctx, reference, expected=len(reservations), kind="completion", lines=len(posted) + 1)
    return ProductionPosting(lines=posted, total_value=total, output_unit_cost=cost, lot=created)


async def post_production_loss(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    *,
    reason: str,
    use_separated: bool = False,
    device_id: uuid.UUID | None = None,
) -> ProductionPosting:
    """One Perda per reserved item; nothing comes back to the stock (document §3.3). The reason
    comes ready from the caller (D3). With `use_separated`, a semi-prepared line leaves the
    separated stock first, expired included, then the stored one (decision 73)."""
    reservations = await _reservations(session, ctx, reference)
    if not 1 <= len(reason) <= MOVEMENT_REASON_MAX_LENGTH:
        raise InventoryContractError(f"the reason must have 1 to {MOVEMENT_REASON_MAX_LENGTH} characters")
    items = await _lock_items(session, ctx, {r.item_id for r in reservations})
    posted = await _post_outgoing(
        session,
        ctx,
        reference,
        reservations,
        items,
        movement_type=MovementType.WASTE,
        reason=reason,
        now=lots.now_utc(),
        use_separated=use_separated,
        device_id=device_id,
    )
    await _consume(session, ctx, reference, expected=len(reservations), kind="loss", lines=len(posted))
    total = sum((line.total_value for line in posted), Decimal("0.00"))
    return ProductionPosting(lines=posted, total_value=total, output_unit_cost=None)
