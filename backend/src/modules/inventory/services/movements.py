"""Use cases of the stock movements (Transactions 02 to 04). Every write locks the item before
reading balance and cost (decision 20 of the inventory) and enters the ledger by ledger.append."""

import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext, verify_user_password
from src.modules.inventory import errors
from src.modules.inventory.constants import (
    DISPLAY_COST_PLACES,
    EXPIRED_LOSS_REASON,
    MONEY_PLACES,
    QUANTITY_PLACES,
    REVERSIBLE_TYPES,
)
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    InventoryItemPackage,
    MovementType,
    StockMovement,
    StockOrigin,
)
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.schemas.lots import LotRefOut
from src.modules.inventory.schemas.movements import (
    MovementSupplierOut,
    AdjustmentDirection,
    CreateMovementRequest,
    ListMovementsQuery,
    MovementItemOut,
    MovementLotOut,
    MovementOut,
    MovementReferenceOut,
    MovementRefOut,
    MovementsSummaryOut,
    MovementsSummaryQuery,
    PurchaseRequest,
    ReversalPreviewOut,
    ReversalRequest,
    StockAdjustmentRequest,
)
from src.modules.inventory.services import ledger, lots, supplier_bridge
from src.modules.inventory.services.compensation import CostState, stage_compensation
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.services.contract import InventoryContractError, StockReference
from src.modules.inventory.services.items import lock_item, refuse_replaced
from src.modules.inventory.services.ledger import movement_code
from src.modules.inventory.units import factor_to_base, is_compatible, is_exact_in_base, to_base, to_display, unit_label
from src.modules.inventory.valuation import (
    entry_total,
    moving_average_after,
    replay_average,
    round_half_up,
    stock_value,
    unit_cost,
)

logger = logging.getLogger(__name__)


def _ref(movement_id: uuid.UUID | None) -> MovementRefOut | None:
    return MovementRefOut(id=movement_id, code=movement_code(movement_id)) if movement_id else None


def _lot_entries(allocations: list, lots_by_id: dict, unit: Unit) -> list[MovementLotOut]:
    """"Sem lote" first, then by expiry: the allocations of a line tie on created_at."""
    unlotted = [a for a in allocations if a.lot_id is None]
    lotted = sorted(
        (a for a in allocations if a.lot_id is not None),
        key=lambda a: (lots_by_id[a.lot_id].lot.expires_at, lots_by_id[a.lot_id].lot.code),
    )
    rows = unlotted + lotted
    return [
        MovementLotOut(
            lot=(
                LotRefOut(
                    id=a.lot_id,
                    code=lots_by_id[a.lot_id].lot.code,
                    item_name=lots_by_id[a.lot_id].item.name,
                    expires_at=lots_by_id[a.lot_id].lot.expires_at,
                )
                if a.lot_id
                else None
            ),
            quantity=to_display(a.quantity, unit),
        )
        for a in rows
    ]


def _sign_of(payload: CreateMovementRequest) -> int:
    if isinstance(payload, PurchaseRequest):
        return 1
    if isinstance(payload, StockAdjustmentRequest) and payload.direction is AdjustmentDirection.INCREASE:
        return 1
    return -1


def _costs(
    payload: CreateMovementRequest, base_qty: Decimal, balance: Decimal, average: Decimal | None
) -> tuple[Decimal, Decimal, Decimal | None]:
    """(total_value, unit_cost per base unit, average_cost_after) by type (§6.1, decisions 21 and 23)."""
    if isinstance(payload, PurchaseRequest):
        total = entry_total(payload.cost, payload.quantity)
    elif isinstance(payload, StockAdjustmentRequest) and payload.unit_price is not None:
        total = round_half_up(payload.unit_price * payload.quantity, MONEY_PLACES)
    else:
        # Outgoing: the average of the moment, as a snapshot; the average does not change. A
        # positive balance always has an average: None here is inconsistent data (500)
        assert average is not None
        return -round_half_up(base_qty * average, MONEY_PLACES), average, average
    return total, unit_cost(total, base_qty), moving_average_after(balance, average, base_qty, total)


async def _input_of(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, payload: CreateMovementRequest
) -> tuple[Unit | None, InventoryItemPackage | None, Decimal]:
    """Typed unit or package, and its factor to the base unit (decisions 22 and 41). Called with
    the item locked: package edits lock it too, so the factor read here is the one recorded."""
    if isinstance(payload, PurchaseRequest) and payload.package_id is not None:
        package = await repository.get_package(
            session, company_id=ctx.company_id, item_id=item.id, package_id=payload.package_id
        )
        if package is None:
            raise errors.package_not_found()
        if not package.is_active:
            raise errors.package_inactive()
        return None, package, package.factor
    assert payload.unit is not None  # guaranteed by the schema
    if not is_compatible(payload.unit, BaseUnit(item.base_unit)):
        raise errors.unit_not_allowed("unit")
    return payload.unit, None, factor_to_base(payload.unit)


async def create_movement(session: AsyncSession, ctx: SecurityContext, payload: CreateMovementRequest) -> MovementOut:
    """Entrada, Saída, Perda or Ajuste, processed at once with the item locked until the commit."""
    movement = await stage_movement(session, ctx, payload)
    await session.commit()
    # No values in R$ nor typed texts in the log
    logger.info(
        "inventory_movement_created",
        extra={
            "company_id": str(ctx.company_id),
            "item_id": str(payload.item_id),
            "movement_id": str(movement.id),
            "movement_type": payload.movement_type,
            "actor_id": str(ctx.user_id),
        },
    )
    return await get_movement_out(session, ctx, movement.id)


async def stage_movement(
    session: AsyncSession, ctx: SecurityContext, payload: CreateMovementRequest, *,
    movement_id: uuid.UUID | None = None,
    reference: StockReference | None = None,  # Inventory 54: the receipt of a purchase order
) -> StockMovement:
    """Stage a movement with the item locked until the caller completes the transaction. Only the Entrada
    takes the date of its receipt; the others are dated now (count decision 149), and the average of an
    outgoing line is the one of the moment (count decisions 104, 130 and 164)."""
    item = await lock_item(session, ctx, payload.item_id)  # 404 ITEM_NOT_FOUND
    if not item.is_active:
        raise errors.item_inactive()
    if isinstance(payload, PurchaseRequest):
        if item.kind == ItemKind.SEMI_PREPARED:
            raise errors.semi_prepared_purchase_not_allowed()  # it is produced, not bought (decision 9)
        if payload.received_at is not None and payload.received_at > lots.now_utc():
            raise errors.received_at_in_future()
    if reference is not None and not isinstance(payload, PurchaseRequest):
        raise InventoryContractError("A reference is only accepted on an Entrada.")
    unit, package, factor = await _input_of(session, ctx, item, payload)
    link = None
    if isinstance(payload, PurchaseRequest) and payload.supplier_id is not None:
        # After the item lock: item -> supplier -> link, the order of every price write (Inventory 53 §6.2.5)
        link = await supplier_bridge.check_entry_supplier(session, ctx, item.id, payload.supplier_id)
    base_qty = to_base(payload.quantity, factor)
    if package is not None and not is_exact_in_base(base_qty, BaseUnit(item.base_unit)):
        raise errors.package_quantity_not_exact()
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    balance = latest.balance_after if latest else Decimal(0)
    average = latest.average_cost_after if latest else None
    sign = _sign_of(payload)
    if sign < 0 and base_qty > balance:
        raise errors.insufficient_stock(to_display(balance, Unit(item.unit)), Unit(item.unit))
    semi = item.kind == ItemKind.SEMI_PREPARED
    if semi and sign < 0:
        await lots.check_unlotted_exit(session, ctx, item, balance, base_qty)  # SEMI_LOT_MANUAL_NOT_ALLOWED
    total, cost, average_after = _costs(payload, base_qty, balance, average)
    movement = StockMovement(
        id=movement_id or uuid.uuid4(),
        item_id=item.id,
        movement_type=payload.movement_type,
        input_quantity=sign * payload.quantity,
        input_unit=unit,
        package_id=package.id if package else None,
        applied_factor=factor,
        quantity=sign * base_qty,
        total_value=total,
        unit_cost=cost,
        average_cost_after=average_after,
        reason=payload.reason,
        notes=payload.notes,
        supplier_id=payload.supplier_id if link is not None else None,
    )
    if reference is not None:
        movement.origin, movement.reference_id, movement.reference_code = reference.origin, reference.id, reference.code
    received_at = payload.received_at if isinstance(payload, PurchaseRequest) else None
    await ledger.append(session, ctx, movement, effective_at=received_at)
    if link is not None:
        await supplier_bridge.record_entry_price(session, ctx, link, movement)  # same transaction (decision 7)
    if semi:
        await lots.allocate_unlotted(session, ctx, movement)  # the "Sem lote" only (decision 152)
    return movement


def _typed_unit_cost(movement: StockMovement) -> Decimal | None:
    """R$ per typed unit: the number the user saw ("15 kg × R$ 100,00"), D3. A cost adjustment has no
    quantity: the new cost per its unit (Inventory 60 §6.5)."""
    if movement.total_value is None:
        return None
    if movement.movement_type == MovementType.COST_ADJUSTMENT:
        if movement.unit_cost is None:  # a compensation of an item left without cost (Transactions 25)
            return None
        return round_half_up(movement.unit_cost * movement.applied_factor, DISPLAY_COST_PLACES)
    return round_half_up(abs(movement.total_value) / abs(movement.input_quantity), DISPLAY_COST_PLACES)


async def build_movement_outs(
    session: AsyncSession, ctx: SecurityContext, rows: list[repository.LedgerRow]
) -> list[MovementOut]:
    """MovementOut of a whole page with a fixed number of queries, never one per row (§6.3)."""
    ids = [row.movement.id for row in rows]
    reversed_by = await repository.reversal_links(session, company_id=ctx.company_id, movement_ids=ids)
    original_ids = [row.movement.reversal_of_id for row in rows if row.movement.reversal_of_id]
    original_types = await repository.movement_types_by_id(
        session, company_id=ctx.company_id, movement_ids=original_ids
    )
    package_ids = [row.movement.package_id for row in rows if row.movement.package_id]
    packages = await repository.package_names(session, company_id=ctx.company_id, package_ids=package_ids)
    # The lots of the page in two queries (Transactions 13 §6.2)
    allocations = await repository.allocations_of_movements(session, company_id=ctx.company_id, movement_ids=ids)
    lot_rows = await repository.get_lot_rows(
        session, company_id=ctx.company_id, lot_ids=list({a.lot_id for rows_ in allocations.values() for a in rows_ if a.lot_id})
    )
    lots_by_id = {row.lot.id: row for row in lot_rows}
    # One more query per page: the supplier names of today (Inventory 54 §6.4)
    supplier_ids = {row.movement.supplier_id for row in rows if row.movement.supplier_id}
    supplier_names = await supplier_bridge.supplier_names(session, ctx, supplier_ids) if supplier_ids else {}

    outs = []
    for row in rows:
        movement, item = row.movement, row.item
        unit = Unit(item.unit)
        reversal_id = reversed_by.get(movement.id)
        # Lines of a base unit change may be in an old base unit (D5)
        old_base = (movement.movement_type == MovementType.INITIAL_BALANCE and reversal_id is not None) or (
            original_types.get(movement.reversal_of_id) == MovementType.INITIAL_BALANCE
        )
        outs.append(
            MovementOut(
                id=movement.id,
                code=movement_code(movement.id),
                created_at=movement.created_at,
                effective_at=movement.effective_at,
                movement_type=MovementType(movement.movement_type),
                item=MovementItemOut(
                    id=item.id, name=item.name, sku=item.sku, category_name=row.category_name, unit=unit,
                    kind=ItemKind(item.kind),
                ),
                quantity=movement.input_quantity.quantize(QUANTITY_PLACES),
                quantity_unit=(
                    unit_label(Unit(movement.input_unit))
                    if movement.input_unit
                    else packages.get(movement.package_id, "")
                ),
                stock_quantity=None if old_base else to_display(movement.quantity, unit),
                unit_cost=_typed_unit_cost(movement),
                total_value=movement.total_value.quantize(MONEY_PLACES) if movement.total_value is not None else None,
                balance_after=None if old_base else to_display(movement.balance_after, unit),
                actor_name=movement.actor_name,
                reason=movement.reason,
                notes=movement.notes,
                reversal_of=_ref(movement.reversal_of_id),
                reversed_by=_ref(reversal_id),
                compensates=_ref(movement.compensates_id),
                origin=StockOrigin(movement.origin) if movement.origin else None,
                reference=(
                    MovementReferenceOut(id=movement.reference_id, code=movement.reference_code)
                    if movement.origin
                    else None
                ),
                supplier=(
                    MovementSupplierOut(id=movement.supplier_id, name=supplier_names[movement.supplier_id])
                    if movement.supplier_id in supplier_names
                    else None
                ),
                is_reversible=(
                    movement.movement_type in REVERSIBLE_TYPES
                    and reversal_id is None
                    and movement.origin is None
                    and item.replaced_by_id is None  # locked for good: the reversal is refused (Inventory 62)
                ),
                lots=_lot_entries(allocations.get(movement.id, []), lots_by_id, unit),
            )
        )
    return outs


async def get_movement_out(session: AsyncSession, ctx: SecurityContext, movement_id: uuid.UUID) -> MovementOut:
    rows = await repository.get_ledger_rows(session, company_id=ctx.company_id, movement_ids=[movement_id])
    [out] = await build_movement_outs(session, ctx, rows)
    return out


# --- history and cards (Transactions 03) ------------------------------------------------------


async def list_movements(
    session: AsyncSession, ctx: SecurityContext, query: ListMovementsQuery
) -> tuple[list[MovementOut], int]:
    rows, total = await repository.list_ledger(session, company_id=ctx.company_id, query=query)
    return await build_movement_outs(session, ctx, rows), total


_OUTGOING_CARD = (
    MovementType.PRODUCTION_USE,
    MovementType.SALE_CONSUMPTION,
    MovementType.COUNT_CONSUMPTION,
    MovementType.COUNT_SURPLUS,
    MovementType.LABEL_USE,
    MovementType.LABEL_RETURN,
)


async def get_summary(session: AsyncSession, ctx: SecurityContext, query: MovementsSummaryQuery) -> MovementsSummaryOut:
    """Only the period applies: the other filters of the history do not exist here (decision 27)."""
    totals, reversals = await repository.summary_totals(
        session, company_id=ctx.company_id, created_from=query.created_from, created_to=query.created_to
    )

    def card(movement_type: MovementType, sign: int) -> Decimal:
        # Outgoing lines are negative in the ledger; their cards show the positive amount.
        # "+ 0" turns a "-0.00" (sign × zero) into "0.00"
        return (sign * Decimal(totals.get(movement_type, 0))).quantize(MONEY_PLACES) + 0

    return MovementsSummaryOut(
        purchases_value=card(MovementType.PURCHASE, 1),
        # Sales consumption, counts and labels leave the stock like a Saída: one card, net of reversals
        # and of what comes back (Transactions 16 D1; Inventory 28 D7)
        production_use_value=sum((card(outgoing, -1) for outgoing in _OUTGOING_CARD), Decimal("0.00")),
        waste_value=card(MovementType.WASTE, -1),
        reversals_count=reversals,
    )


# --- reversal (Transactions 04) ---------------------------------------------------------------

_REVERSAL_UNIQUE_INDEX = "uq_stock_movements_reversal_of_id"


async def reverse_movement(
    session: AsyncSession, ctx: SecurityContext, movement_id: uuid.UUID, payload: ReversalRequest
) -> MovementOut:
    """A new line with the opposite sign that points to the original; the original never
    changes (decision 11). The average after it is the one as if the original had never
    existed (decision 13). Order: 404, password, rules with the item locked, balance."""
    original = await repository.get_movement(session, company_id=ctx.company_id, movement_id=movement_id)
    if original is None:
        raise errors.movement_not_found()
    # Before the lock: Argon2 is slow and must not hold the item (D1)
    if not await verify_user_password(
        session, user_id=ctx.user_id, company_id=ctx.company_id, password=payload.password
    ):
        logger.warning(
            "inventory_reversal_password_rejected",
            extra={"company_id": str(ctx.company_id), "movement_id": str(movement_id), "actor_id": str(ctx.user_id)},
        )
        raise errors.invalid_password()
    item = await lock_item(session, ctx, original.item_id)
    await _check_reversible(session, ctx, item, original)
    reversal = await stage_reversal(session, ctx, item, original, reason=payload.reason)
    await session.commit()  # the transparent password rehash (Auth 16) goes in this commit too
    logger.info(
        "inventory_movement_reversed",
        extra={
            "company_id": str(ctx.company_id),
            "item_id": str(item.id),
            "movement_id": str(original.id),
            "reversal_id": str(reversal.id),
            "actor_id": str(ctx.user_id),
        },
    )
    return await get_movement_out(session, ctx, reversal.id)


async def _check_reversible(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, original: StockMovement
) -> None:
    """The refusals of a manual reversal that need neither the password nor the balance."""
    if original.origin == StockOrigin.PURCHASING:
        raise errors.purchase_movement_not_reversible()  # only the order reverses it (purchasing decision 5)
    if original.origin == StockOrigin.SALES:
        raise errors.sale_movement_not_reversible()  # only the posting is reversed (sales decision 8)
    if original.origin == StockOrigin.STOCK_COUNT:
        raise errors.count_movement_not_reversible()  # only the whole count is reversed (count decision 114)
    if original.origin is not None:
        raise errors.production_movement_not_reversible()  # zero edits (production decision 25)
    if original.movement_type not in REVERSIBLE_TYPES:
        raise errors.movement_not_reversible()
    if original.movement_type == MovementType.WASTE and original.reason == EXPIRED_LOSS_REASON:
        raise errors.movement_not_reversible()  # the lot expired: giving the balance back only leads to another discard (D3)
    if await repository.is_reversed(session, company_id=ctx.company_id, movement_id=original.id):
        raise errors.movement_already_reversed()
    if not item.is_active:
        raise errors.item_inactive()


async def preview_reversal(session: AsyncSession, ctx: SecurityContext, movement_id: uuid.UUID) -> ReversalPreviewOut:
    """What the reversal would leave, without writing or locking (Transactions 25 §4.1). The lots of a
    semi-prepared item are checked only by the reversal itself: its cost is never adjusted by hand."""
    original = await repository.get_movement(session, company_id=ctx.company_id, movement_id=movement_id)
    if original is None:
        raise errors.movement_not_found()
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=original.item_id)
    assert item is not None  # RESTRICT: the item of a line exists
    await refuse_replaced(session, item)
    await _check_reversible(session, ctx, item, original)
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    assert latest is not None
    unit = Unit(item.unit)
    balance = latest.balance_after - original.quantity
    if balance < 0:
        raise errors.insufficient_stock(to_display(latest.balance_after, unit), unit, field=None)
    lines = await repository.ledger_for_replay(session, company_id=ctx.company_id, item_id=item.id)
    average = replay_average(lines, skip=original.id)
    adjusted_at = await repository.last_cost_adjustment_after(
        session, company_id=ctx.company_id, item_id=item.id, entry_number=original.entry_number
    )
    return ReversalPreviewOut(
        cost_adjusted=adjusted_at is not None,
        unit=unit,
        stock_after=to_display(balance, unit),
        average_cost_after=(
            round_half_up(average * factor_to_base(unit), DISPLAY_COST_PLACES) if average is not None else None
        ),
        stock_value_after=stock_value(balance, average),
    )


async def stage_reversal(
    session: AsyncSession, ctx: SecurityContext, item: InventoryItem, original: StockMovement, *, reason: str
) -> StockMovement:
    """The reversal line of `original`, with the item locked and the rules of the caller already checked:
    balance, lots, the date of the fact (count decision 148), the unique index race (D4 of Transactions 04)
    the supplier price back (Inventory 54, Q2) and, when a person adjusted the cost after `original`, the
    compensation line (Transactions 25). The reversal keeps the origin and the reference of the original.
    No commit."""
    labels = await lots.loss_labels_to_restore(session, ctx, original)  # LOSS_REVERSAL_NOT_ALLOWED (Inventory 39)
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item.id)
    assert latest is not None  # the original itself is a line of the item
    if latest.balance_after - original.quantity < 0:
        unit = Unit(item.unit)
        raise errors.insufficient_stock(to_display(latest.balance_after, unit), unit, field=None)
    # Back to the same lots (decision 71); a lot whose balance already left refuses it
    parts = await lots.plan_reversal(session, ctx, item, original, latest.balance_after)
    if parts is None:
        unit = Unit(item.unit)
        raise errors.insufficient_stock(to_display(latest.balance_after, unit), unit, field=None)
    lines = await repository.ledger_for_replay(session, company_id=ctx.company_id, item_id=item.id)
    reversal = StockMovement(
        item_id=item.id,
        movement_type=MovementType.REVERSAL,
        reversal_of_id=original.id,
        input_quantity=-original.input_quantity,
        input_unit=original.input_unit,
        package_id=original.package_id,
        applied_factor=original.applied_factor,
        quantity=-original.quantity,
        total_value=-original.total_value if original.total_value is not None else None,
        unit_cost=original.unit_cost,  # an outgoing line comes back at the cost it left with
        average_cost_after=replay_average(lines, skip=original.id),
        reason=reason,
    )
    if original.origin is not None:  # a purchasing line keeps the order of its Entrada (Inventory 54 D7)
        reversal.origin, reversal.reference_id, reversal.reference_code = (
            original.origin, original.reference_id, original.reference_code,
        )  # fmt: skip
    try:
        async with session.begin_nested():
            # Count decision 148: the date of the line, or now when a count measured the item after it
            effective_at = ledger.reversal_effective_at(item, original, datetime.now(UTC))
            await ledger.append(session, ctx, reversal, effective_at=effective_at)
            await lots.write_parts(session, ctx, reversal, parts)
            await lots.restore_loss_labels(session, ctx, labels)
            await supplier_bridge.revert_entry_price(session, ctx, original, reversal)  # Q2
            await stage_compensation(
                session,
                ctx,
                item,
                original_entry=original.entry_number,
                reversal=reversal,
                reversed_value=reversal.total_value or Decimal(0),
                before=CostState(latest.balance_after, latest.average_cost_after),
            )
    except IntegrityError as exc:
        # A race lost on the unique index: same answer as without the race (D4)
        if constraint_name(exc) == _REVERSAL_UNIQUE_INDEX:
            raise errors.movement_already_reversed() from None
        raise
    return reversal
