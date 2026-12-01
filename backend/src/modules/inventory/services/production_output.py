"""The Entrada of a completed production order at the cost of its recipe (Inventory 31; count decisions
84, 88, 90 and 91). Nothing leaves the stock here: the labels read inside the order already left, and
the raw items leave by the counts. Exposed by public.py; nothing commits."""

import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import MONEY_PLACES, MOVEMENT_REASON_MAX_LENGTH
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import MovementType, StockMovement
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.services.count_ledger import lock_items
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.label_uses import get_reference_label_uses
from src.modules.inventory.services.lots import CreatedLot, LotAllocationInfo, LotRequest
from src.modules.inventory.services.reservations import StockReference
from src.modules.inventory.services.stock_items import StockItemInfo, get_stock_items
from src.modules.inventory.units import factor_to_base, is_exact_in_base, to_display
from src.modules.inventory.valuation import moving_average_after, round_half_up, unit_cost

logger = logging.getLogger(__name__)

_ZERO = Decimal(0)


@dataclass(frozen=True, slots=True)
class EstimateLine:
    """What the recipe says an order uses of an item, as copied at its opening (decision 90)."""

    item_id: uuid.UUID
    quantity: Decimal  # base unit


@dataclass(frozen=True, slots=True)
class EstimatedLine:
    item_id: uuid.UUID
    quantity: Decimal  # base unit
    unit_cost: Decimal | None  # last known average, per base unit; None when the item never had one
    total_value: Decimal  # 2 places; zero without a cost


@dataclass(frozen=True, slots=True)
class ProductionOutput:
    lines: list[EstimatedLine]  # in the order sent
    total_value: Decimal  # 2 places
    output_unit_cost: Decimal  # per base unit of the output, 8 places
    missing_cost: bool  # some line without any cost (decision 84)
    lot: CreatedLot


def _estimated(line: EstimateLine, item: StockItemInfo) -> EstimatedLine:
    value = round_half_up(line.quantity * item.average_cost, MONEY_PLACES) if item.average_cost is not None else Decimal("0.00")
    return EstimatedLine(item_id=line.item_id, quantity=line.quantity, unit_cost=item.average_cost, total_value=value)


async def _read_lots(
    session: AsyncSession, ctx: SecurityContext, reference: StockReference, estimate: list[StockItemInfo]
) -> list[LotAllocationInfo]:
    """The lots still read inside the order, returns discounted, for the period of the new lot. A
    semi-prepared item of the recipe without any reading left marks the origin as not informed (D3)."""
    uses = (await get_reference_label_uses(session, ctx, [reference.id])).get(reference.id, [])
    left = [use for use in uses if use.remaining > 0]
    read = {use.item_id for use in left}
    consumed = [
        LotAllocationInfo(lot_id=use.lot_id, code=use.lot_code, expires_at=use.expires_at, quantity=use.remaining)
        for use in left
    ]
    if any(item.kind == ItemKind.SEMI_PREPARED and item.id not in read for item in estimate):
        consumed.append(LotAllocationInfo(lot_id=None, code=None, expires_at=None, quantity=_ZERO))
    return consumed


async def post_production_output(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    *,
    output_item_id: uuid.UUID,
    output_quantity: Decimal,
    estimate: Sequence[EstimateLine],
    lot: LotRequest,
    reason: str | None,
    device_id: uuid.UUID | None = None,
) -> ProductionOutput:
    """The lot, its labels and the Entrada of a completed order, at Σ (recipe quantity × average of the
    moment) ÷ output. It needs no balance: a completed order means there was stock (decision 88)."""
    ids = [line.item_id for line in estimate]
    if not ids or len(set(ids)) != len(ids) or any(line.quantity <= 0 for line in estimate):
        raise InventoryContractError("the estimate needs each item once, with a quantity above zero")
    if output_item_id in ids:
        raise InventoryContractError("the output cannot be one of the items of the estimate")
    if output_quantity <= 0:
        raise InventoryContractError("the output quantity must be above zero")
    if reason is not None and len(reason) > MOVEMENT_REASON_MAX_LENGTH:
        raise InventoryContractError(f"the reason must have up to {MOVEMENT_REASON_MAX_LENGTH} characters")
    # The items read inside the order too, as a return locks them: it either is seen here or finds
    # the lot made (D2). The caller holds the document, so no reading enters meanwhile
    uses = await repository.uses_of_references(session, company_id=ctx.company_id, reference_ids=[reference.id])
    locked = await lock_items(session, ctx, {output_item_id} | {use.item_id for use in uses})
    output = locked[output_item_id]
    if output.kind != ItemKind.SEMI_PREPARED:
        raise InventoryContractError("the output must be a semi-prepared item")
    if not is_exact_in_base(output_quantity, BaseUnit(output.base_unit)):
        raise InventoryContractError("the output quantity must be exact in the base unit")
    items = await get_stock_items(session, ctx, ids)
    if len(items) != len(ids):
        raise InventoryContractError("unknown item")

    lines = [_estimated(line, items[line.item_id]) for line in estimate]
    total = sum((line.total_value for line in lines), Decimal("0.00"))
    stock_lot, created = await lots.create_lot(
        session,
        ctx,
        item=output,
        origin=reference.origin,
        reference_id=reference.id,
        code=reference.code,
        request=lot,
        output_quantity=output_quantity,
        consumed=await _read_lots(session, ctx, reference, [items[item_id] for item_id in ids]),
    )
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=output.id)
    balance = latest.balance_after if latest else _ZERO
    average = latest.average_cost_after if latest else None
    cost = unit_cost(total, output_quantity)
    unit = Unit(output.unit)
    entry = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=output.id,
            movement_type=MovementType.PRODUCTION_OUTPUT,
            lot_id=stock_lot.id,
            input_quantity=to_display(output_quantity, unit),
            input_unit=unit,
            applied_factor=factor_to_base(unit),
            quantity=output_quantity,
            total_value=total,
            unit_cost=cost,
            average_cost_after=moving_average_after(balance, average, output_quantity, total),
            reason=reason,
            origin=reference.origin,
            reference_id=reference.id,
            reference_code=reference.code,
        ),
        device_id=device_id,
        effective_at=lot.produced_at,
    )
    await lots.write_parts(session, ctx, entry, [(stock_lot, output_quantity)])
    portions = await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=stock_lot.id)
    lots.check_portioned_lot(stock_lot, portions)
    # No values, as the other logs of the module
    logger.info(
        "inventory_production_output_posted",
        extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), "reference_id": str(reference.id)},
    )
    return ProductionOutput(
        lines=lines,
        total_value=total,
        output_unit_cost=cost,
        missing_cost=any(line.unit_cost is None for line in lines),
        lot=created,
    )
