"""Ledger lines of a validated stock count, written only through public.py (Inventory 28; count
decisions 81, 82, 87, 109, 111, 112, 120, 121, 129 and 130).

The inventory does not know the count: it receives the differences ready (D1), with the instant of
the cut, and writes one line per part (an item, the pot of a whole lot or a label, D4), all or
nothing. Nothing here commits: the caller's use case owns the transaction. Errors are the
contract's own exceptions, never the API's.
"""

import logging
import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import MONEY_PLACES, MOVEMENT_REASON_MAX_LENGTH, REFERENCE_CODE_MAX_LENGTH
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    MovementType,
    PortioningKind,
    PortionStatus,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    StockMovement,
    StockOrigin,
)
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.services.compensation import CostState, stage_compensation
from src.modules.inventory.services.contract import InventoryContractError, StockReference, StockShortage
from src.modules.inventory.units import factor_to_base, is_exact_in_base, to_display
from src.modules.inventory.valuation import replay_average, round_half_up

logger = logging.getLogger(__name__)

_REVERSAL_UNIQUE_INDEX = "uq_stock_movements_reversal_of_id"
_ZERO = Decimal(0)
_IN_STOCK = (PortionStatus.STORED, PortionStatus.LABEL_PENDING)
DISCARD_JUSTIFICATION_MIN_LENGTH = 10


@dataclass(frozen=True, slots=True)
class CountLotLine:
    """The pot of a whole lot: weight − balance of the lot at the marker (decision 120)."""

    lot_id: uuid.UUID
    quantity: Decimal  # base unit, signed
    reissue_label: bool = False  # the pot gets a new label, waiting for its print (count decision 153)


@dataclass(frozen=True, slots=True)
class CountLine:
    """What a validated count changes in one item. Quantities in the base unit, signed: negative
    leaves, positive comes back, zero only records that the item was counted."""

    item_id: uuid.UUID
    measured_at: datetime  # the marker of the item: becomes last_counted_at (D10)
    quantity: Decimal = _ZERO  # a raw item, or the "Sem lote" of a semi-prepared one
    lots: tuple[CountLotLine, ...] = ()  # whole lots
    missing_portions: tuple[uuid.UUID, ...] = ()  # labels that leave without a reading (decision 111)
    found_portions: tuple[uuid.UUID, ...] = ()  # used labels found in the fridge (decision 112)


@dataclass(frozen=True, slots=True)
class CountDiscard:
    """A label or pot not found that the admin discards (count decisions 171 and D4): a WASTE line of the
    count. `cause`: the label of the unified list (Estragou, Queda ou quebra...); `justification`:
    free text of at least DISCARD_JUSTIFICATION_MIN_LENGTH characters."""

    portion_id: uuid.UUID
    cause: str
    justification: str


@dataclass(frozen=True, slots=True)
class PostedCountLine:
    movement_id: uuid.UUID
    item_id: uuid.UUID
    lot_id: uuid.UUID | None
    portion_id: uuid.UUID | None
    quantity: Decimal  # base unit, signed
    total_value: Decimal  # 2 places, sign of the quantity
    unit_cost: Decimal  # average cost of the moment, 8 places
    balance_after: Decimal


@dataclass(frozen=True, slots=True)
class CountPosting:
    lines: list[PostedCountLine]  # in the order written
    consumption_value: Decimal  # positive
    surplus_value: Decimal  # positive


@dataclass(frozen=True, slots=True)
class ReversedCountLine:
    movement_id: uuid.UUID
    reversal_of_id: uuid.UUID
    item_id: uuid.UUID
    lot_id: uuid.UUID | None
    portion_id: uuid.UUID | None
    quantity: Decimal
    total_value: Decimal
    average_cost_after: Decimal | None


@dataclass(frozen=True, slots=True)
class CountReversal:
    lines: list[ReversedCountLine]


class CountBalanceNegativeError(InventoryContractError):
    """Writing would leave an item, its "Sem lote" or a lot below zero: the item is counted again."""

    def __init__(self, shortages: list[StockShortage]) -> None:
        super().__init__("the count would leave a negative balance")
        self.shortages = shortages


class CountItemReplacedError(InventoryContractError):
    """The unit of an item changed: nothing is written in the old one anymore (Inventory 62 §6.6)."""

    def __init__(self, item_ids: list[uuid.UUID]) -> None:
        super().__init__("an item of the count was replaced")
        self.item_ids = item_ids


class CountSurplusWithoutCostError(InventoryContractError):
    """A surplus of an item without average cost needs an Entrada (decision 87)."""

    def __init__(self, item_ids: list[uuid.UUID]) -> None:
        super().__init__("a surplus needs an average cost")
        self.item_ids = item_ids


class CountLabelStateError(InventoryContractError):
    """A missing label is not in stock any more, or a found label is not used any more."""

    def __init__(self, portion_ids: list[uuid.UUID]) -> None:
        super().__init__("a label changed since it was counted")
        self.portion_ids = portion_ids


class CountReversalConflictError(InventoryContractError):
    """The count is already reversed."""


class CountSupersededError(InventoryContractError):
    """A later count, not reversed, wrote for some item (write-off decision 57)."""

    def __init__(self, item_ids: list[uuid.UUID]) -> None:
        super().__init__("a later count wrote for the item")
        self.item_ids = item_ids


class CountReversalBalanceError(InventoryContractError):
    """Undoing a surplus would leave an item or a lot below zero (decisions 57 and 129)."""

    def __init__(self, item_ids: list[uuid.UUID], lot_ids: list[uuid.UUID]) -> None:
        super().__init__("undoing the count would leave a negative balance")
        self.item_ids = item_ids
        self.lot_ids = lot_ids


class CountReversalLabelError(InventoryContractError):
    """A label the count put back was read again, discarded or replaced (decision 129)."""

    def __init__(self, portion_ids: list[uuid.UUID]) -> None:
        super().__init__("a label of the count changed after it")
        self.portion_ids = portion_ids


# --- locks and stock of the items ----------------------------------------------------------------


async def lock_rows(
    session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, InventoryItem]:
    """One at a time in id order, as every writer does."""
    items = {}
    for item_id in sorted(set(item_ids)):
        item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
        if item is None:
            raise InventoryContractError("unknown item")
        items[item_id] = item
    return items


async def lock_items(
    session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, InventoryItem]:
    """To write in the ledger: refuses an item whose unit changed (Inventory 62 §6.6)."""
    items = await lock_rows(session, ctx, item_ids)
    if replaced := [item.id for item in items.values() if item.replaced_by_id is not None]:
        raise CountItemReplacedError(replaced)
    return items


@dataclass(slots=True)
class _Stock:
    """What is locked, as it stands now."""

    items: dict[uuid.UUID, InventoryItem]
    balances: dict[uuid.UUID, Decimal]
    averages: dict[uuid.UUID, Decimal | None]
    lots: dict[uuid.UUID, StockLot]
    portions: dict[uuid.UUID, StockLotPortion]
    unlotted: dict[uuid.UUID, Decimal] = field(default_factory=dict)

    def portions_of(self, lot: StockLot) -> list[StockLotPortion]:
        return [p for p in self.portions.values() if p.lot_id == lot.id]


async def _lock_stock(
    session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID], lot_ids: Collection[uuid.UUID]
) -> _Stock:
    """Items, then lots, then labels: the order of every write of the module."""
    items = await lock_items(session, ctx, item_ids)
    found: dict[uuid.UUID, StockLot] = {}
    portions: dict[uuid.UUID, StockLotPortion] = {}
    for lot_id in sorted(set(lot_ids)):
        lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id, for_update=True)
        if lot is None or lot.item_id not in items:
            raise InventoryContractError("unknown lot")
        found[lot_id] = lot
        for portion in await repository.portions_for_update(session, company_id=ctx.company_id, lot_id=lot_id):
            portions[portion.id] = portion
    stock = _Stock(items=items, balances={}, averages={}, lots=found, portions=portions)
    for item_id, item in items.items():
        latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item_id)
        stock.balances[item_id] = latest.balance_after if latest else _ZERO
        stock.averages[item_id] = latest.average_cost_after if latest else None
        if item.kind == ItemKind.SEMI_PREPARED:
            lotted = await repository.lots_with_balance(session, company_id=ctx.company_id, item_id=item_id)
            stock.unlotted[item_id] = stock.balances[item_id] - sum((lot.balance for lot in lotted), _ZERO)
    return stock


def _settle_whole_label(stock: _Stock, lot: StockLot, *, reissue: bool = False, undo: bool = False) -> None:
    """The label of a whole lot follows its balance: used at zero, stored above it (decision 120).
    `reissue`: a pot with balance gets its new label, waiting for the print (decision 153). `undo`:
    the reversal of a count puts a label waiting for its print back to stored."""
    labels = [p for p in stock.portions_of(lot) if p.status != PortionStatus.REPLACED]
    if not labels:
        return
    label = labels[-1]
    if lot.balance == 0:
        label.status = PortionStatus.USED
    elif reissue:
        label.status = PortionStatus.LABEL_PENDING
    elif label.status == PortionStatus.USED or (undo and label.status == PortionStatus.LABEL_PENDING):
        label.status = PortionStatus.STORED


def _check_portioned_lots(stock: _Stock) -> None:
    for lot in stock.lots.values():
        lots.check_portioned_lot(lot, stock.portions_of(lot))


# --- post (§6.5) ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Part:
    """One ledger line to write."""

    item_id: uuid.UUID
    lot: StockLot | None
    portion: StockLotPortion | None
    quantity: Decimal
    reissue_label: bool = False  # the pot of this whole lot gets a new label (count decision 153)


def _check_text(reference: StockReference, reason: str) -> None:
    if reference.origin != StockOrigin.STOCK_COUNT:
        raise InventoryContractError("a count carries the stock_count origin")
    if not 1 <= len(reference.code) <= REFERENCE_CODE_MAX_LENGTH:
        raise InventoryContractError(f"the reference code must have 1 to {REFERENCE_CODE_MAX_LENGTH} characters")
    if not 1 <= len(reason) <= MOVEMENT_REASON_MAX_LENGTH:
        raise InventoryContractError(f"the reason must have 1 to {MOVEMENT_REASON_MAX_LENGTH} characters")


def _check_request(lines: Sequence[CountLine], cut_at: datetime) -> None:
    now = datetime.now(UTC)
    if not lines:
        raise InventoryContractError("the count needs at least one item")
    if any(moment.tzinfo is None or moment > now for moment in (cut_at, *(line.measured_at for line in lines))):
        raise InventoryContractError("the cut and the markers need a time zone and are never in the future")
    for ids in (
        [line.item_id for line in lines],
        [lot.lot_id for line in lines for lot in line.lots],
        [portion_id for line in lines for portion_id in (*line.missing_portions, *line.found_portions)],
    ):
        if len(set(ids)) != len(ids):
            raise InventoryContractError("an item, a lot or a label appears more than once")


def _parts_of(stock: _Stock, line: CountLine) -> list[_Part]:
    """The lines of one item, in the order they are written; nothing is checked against balances."""
    item = stock.items[line.item_id]
    parts = [_Part(item.id, None, None, line.quantity)]
    if item.kind != ItemKind.SEMI_PREPARED and (line.lots or line.missing_portions or line.found_portions):
        raise InventoryContractError("a raw item has no lots nor labels")
    for lot_line in line.lots:
        lot = stock.lots[lot_line.lot_id]
        if lot.item_id != item.id or lot.portioning != PortioningKind.WHOLE:
            raise InventoryContractError("only a whole lot of the item is weighed")
        parts.append(_Part(item.id, lot, None, lot_line.quantity, lot_line.reissue_label))
    for portion_ids, sign in ((line.missing_portions, -1), (line.found_portions, 1)):
        for portion_id in portion_ids:
            portion = stock.portions[portion_id]
            lot = stock.lots[portion.lot_id]
            if lot.item_id != item.id or lot.portioning != PortioningKind.PORTIONS:
                raise InventoryContractError("only the labels of a portioned lot of the item are conferred")
            parts.append(_Part(item.id, lot, portion, sign * portion.quantity))
    base = BaseUnit(item.base_unit)
    if any(not is_exact_in_base(abs(part.quantity), base) for part in parts):
        raise InventoryContractError("a counted quantity must be exact in the base unit")
    return [part for part in parts if part.quantity != 0]


def _check_labels(stock: _Stock, lines: Sequence[CountLine]) -> None:
    wrong = [
        portion_id
        for line in lines
        for portion_ids, expected in (
            (line.missing_portions, _IN_STOCK),
            (line.found_portions, (PortionStatus.USED,)),
        )
        for portion_id in portion_ids
        if stock.portions[portion_id].status not in expected
    ]
    if wrong:
        raise CountLabelStateError(wrong)


def _check_balances(stock: _Stock, parts: list[_Part]) -> None:
    """Item, "Sem lote" and each lot after every line of the request, not one by one."""
    by_item: dict[uuid.UUID, Decimal] = {}
    by_lot: dict[uuid.UUID, Decimal] = {}
    unlotted: dict[uuid.UUID, Decimal] = {}
    for part in parts:
        by_item[part.item_id] = by_item.get(part.item_id, _ZERO) + part.quantity
        if part.lot is not None:
            by_lot[part.lot.id] = by_lot.get(part.lot.id, _ZERO) + part.quantity
        elif part.item_id in stock.unlotted:
            unlotted[part.item_id] = unlotted.get(part.item_id, _ZERO) + part.quantity
    shortages: dict[uuid.UUID, StockShortage] = {}

    def check(item_id: uuid.UUID, available: Decimal, change: Decimal) -> None:
        if available + change < 0:
            shortages.setdefault(item_id, StockShortage(item_id=item_id, required=-change, available=available))

    for item_id, change in by_item.items():
        check(item_id, stock.balances[item_id], change)
    for item_id, change in unlotted.items():
        check(item_id, stock.unlotted[item_id], change)
    for lot_id, change in by_lot.items():
        check(stock.lots[lot_id].item_id, stock.lots[lot_id].balance, change)
    if shortages:
        raise CountBalanceNegativeError([shortages[item_id] for item_id in sorted(shortages)])
    costless = sorted({part.item_id for part in parts if part.quantity > 0 and stock.averages[part.item_id] is None})
    if costless:
        raise CountSurplusWithoutCostError(costless)


async def _write_part(
    session: AsyncSession,
    ctx: SecurityContext,
    stock: _Stock,
    part: _Part,
    *,
    reference: StockReference,
    reason: str,
    cut_at: datetime,
    waste: bool = False,
) -> PostedCountLine:
    """One line of the count at the average cost of the moment; `waste`: a discarded label (171)."""
    average = stock.averages[part.item_id]
    assert average is not None  # a positive balance always has one; a surplus was checked above
    unit = Unit(stock.items[part.item_id].unit)
    if waste:
        movement_type = MovementType.WASTE
    else:
        movement_type = MovementType.COUNT_CONSUMPTION if part.quantity < 0 else MovementType.COUNT_SURPLUS
    movement = await ledger.append(
        session,
        ctx,
        StockMovement(
            item_id=part.item_id,
            movement_type=movement_type,
            input_quantity=to_display(part.quantity, unit),
            input_unit=unit,
            applied_factor=factor_to_base(unit),
            quantity=part.quantity,
            total_value=round_half_up(part.quantity * average, MONEY_PLACES),
            unit_cost=average,
            average_cost_after=average,
            reason=reason,
            origin=reference.origin,
            reference_id=reference.id,
            reference_code=reference.code,
        ),
        effective_at=cut_at,
    )
    if part.item_id in stock.unlotted:
        await lots.write_parts(
            session, ctx, movement, [(part.lot, part.quantity)], portion_id=part.portion.id if part.portion else None
        )
    if part.portion is not None:
        part.portion.status = PortionStatus.USED if part.quantity < 0 else PortionStatus.STORED
    elif part.lot is not None:
        _settle_whole_label(stock, part.lot, reissue=part.reissue_label)
    return PostedCountLine(
        movement_id=movement.id,
        item_id=part.item_id,
        lot_id=part.lot.id if part.lot else None,
        portion_id=part.portion.id if part.portion else None,
        quantity=part.quantity,
        total_value=movement.total_value,
        unit_cost=average,
        balance_after=movement.balance_after,
    )


async def post_stock_count(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    lines: Sequence[CountLine],
    *,
    reason: str,
    cut_at: datetime,
) -> CountPosting:
    """Writes a validated count, all or nothing (count decisions 81, 82, 87, 109, 111, 112 and 120).
    Every line belongs to the cut (decision 130), leaves or enters at the average cost of the moment
    and never changes it. Inactive items are counted too. Never commits."""
    _check_text(reference, reason)
    _check_request(lines, cut_at)
    if await repository.count_lines_of(session, company_id=ctx.company_id, reference_id=reference.id):
        raise InventoryContractError("the count was already posted")
    portion_ids = [pid for line in lines for pid in (*line.missing_portions, *line.found_portions)]
    portions = await repository.portions_by_ids(session, company_id=ctx.company_id, portion_ids=portion_ids)
    if len(portions) != len(portion_ids):
        raise InventoryContractError("unknown label")
    stock = await _lock_stock(
        session,
        ctx,
        [line.item_id for line in lines],
        {lot.lot_id for line in lines for lot in line.lots} | {portion.lot_id for portion in portions},
    )
    ordered = sorted(lines, key=lambda line: line.item_id)
    parts = [part for line in ordered for part in _parts_of(stock, line)]
    _check_labels(stock, ordered)
    _check_balances(stock, parts)

    posted = [
        await _write_part(session, ctx, stock, part, reference=reference, reason=reason, cut_at=cut_at) for part in parts
    ]
    counted = {
        line.item_id: line.measured_at
        for line in ordered
        if (last := stock.items[line.item_id].last_counted_at) is None or last < line.measured_at
    }
    _check_portioned_lots(stock)
    await session.flush()
    await repository.set_last_counted(session, company_id=ctx.company_id, values=counted)
    # No values, as the other logs of the module
    logger.info(
        "inventory_stock_count_posted",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "reference_id": str(reference.id),
            "lines": len(posted),
            "surpluses": sum(1 for line in posted if line.quantity > 0),
        },
    )
    return CountPosting(
        lines=posted,
        consumption_value=-sum((line.total_value for line in posted if line.quantity < 0), Decimal("0.00")),
        surplus_value=sum((line.total_value for line in posted if line.quantity > 0), Decimal("0.00")),
    )


async def post_count_discards(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    discards: Sequence[CountDiscard],
    *,
    cut_at: datetime,
) -> CountPosting:
    """The labels and pots not found that the validation discards (count decision 171): one WASTE line
    each, at the average cost of the moment, with the reference of the count so that its reversal undoes
    them. A portion leaves by its quantity; the label of a whole lot takes what the lot holds now.
    No PIN. All or nothing, and never commits: it runs in the transaction of `post_stock_count`, which
    writes the rest of the count first. The reason of each line is "<cause>: <justification>"."""
    if not discards:
        raise InventoryContractError("the discard needs at least one label")
    _check_text(reference, "-")  # the reason of each line is built below
    if cut_at.tzinfo is None or cut_at > datetime.now(UTC):
        raise InventoryContractError("the cut needs a time zone and is never in the future")
    portion_ids = [discard.portion_id for discard in discards]
    if len(set(portion_ids)) != len(portion_ids):
        raise InventoryContractError("a label appears more than once")
    reasons = {}
    for discard in discards:
        cause, justification = discard.cause.strip(), discard.justification.strip()
        if not cause or len(justification) < DISCARD_JUSTIFICATION_MIN_LENGTH:
            raise InventoryContractError(
                f"a discard needs a cause and a justification of {DISCARD_JUSTIFICATION_MIN_LENGTH} characters or more"
            )
        reasons[discard.portion_id] = f"{cause}: {justification}"
        if len(reasons[discard.portion_id]) > MOVEMENT_REASON_MAX_LENGTH:
            raise InventoryContractError(f"the reason must have at most {MOVEMENT_REASON_MAX_LENGTH} characters")
    portions = await repository.portions_by_ids(session, company_id=ctx.company_id, portion_ids=portion_ids)
    if len(portions) != len(portion_ids):
        raise InventoryContractError("unknown label")
    lot_ids = {portion.lot_id for portion in portions}
    items = {}
    for lot_id in lot_ids:
        lot = await repository.get_lot(session, company_id=ctx.company_id, lot_id=lot_id)
        if lot is None:
            raise InventoryContractError("unknown lot")
        items[lot_id] = lot.item_id
    stock = await _lock_stock(session, ctx, set(items.values()), lot_ids)
    wrong = [pid for pid in portion_ids if stock.portions[pid].status not in _IN_STOCK]
    if wrong:
        raise CountLabelStateError(wrong)
    planned: list[tuple[_Part, str]] = []
    for portion_id in sorted(portion_ids, key=lambda pid: (stock.portions[pid].lot_id, pid)):
        portion = stock.portions[portion_id]
        lot = stock.lots[portion.lot_id]
        # The line of a pot carries the lot only, as its count does: the label follows the balance
        whole = lot.portioning == PortioningKind.WHOLE
        quantity = lot.balance if whole else portion.quantity
        if quantity != 0:
            planned.append((_Part(lot.item_id, lot, None if whole else portion, -quantity), reasons[portion_id]))
    _check_balances(stock, [part for part, _ in planned])
    posted = [
        await _write_part(session, ctx, stock, part, reference=reference, reason=reason, cut_at=cut_at, waste=True)
        for part, reason in planned
    ]
    _check_portioned_lots(stock)
    await session.flush()
    logger.info(
        "inventory_stock_count_discarded",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "reference_id": str(reference.id),
            "lines": len(posted),
        },
    )
    return CountPosting(
        lines=posted,
        consumption_value=-sum((line.total_value for line in posted), Decimal("0.00")),
        surplus_value=Decimal("0.00"),
    )


# --- reverse (§6.6) ------------------------------------------------------------------------------


_CountRow = tuple[StockMovement, StockLotAllocation | None]


def _check_reversal_labels(stock: _Stock, rows: list[_CountRow]) -> None:
    wrong = []
    for movement, allocation in rows:
        if allocation is None or allocation.portion_id is None:
            continue
        expected = PortionStatus.USED if movement.quantity < 0 else PortionStatus.STORED
        if stock.portions[allocation.portion_id].status != expected:
            wrong.append(allocation.portion_id)
    if wrong:
        raise CountReversalLabelError(wrong)


def _check_reversal_balances(stock: _Stock, rows: list[_CountRow]) -> None:
    by_item: dict[uuid.UUID, Decimal] = {}
    by_lot: dict[uuid.UUID, Decimal] = {}
    unlotted: dict[uuid.UUID, Decimal] = {}
    for movement, allocation in rows:
        by_item[movement.item_id] = by_item.get(movement.item_id, _ZERO) - movement.quantity
        if allocation is not None and allocation.lot_id is not None:
            by_lot[allocation.lot_id] = by_lot.get(allocation.lot_id, _ZERO) - allocation.quantity
        elif movement.item_id in stock.unlotted:
            unlotted[movement.item_id] = unlotted.get(movement.item_id, _ZERO) - movement.quantity
    lot_ids = [lot_id for lot_id, change in by_lot.items() if stock.lots[lot_id].balance + change < 0]
    item_ids = {item_id for item_id, change in by_item.items() if stock.balances[item_id] + change < 0}
    item_ids |= {item_id for item_id, change in unlotted.items() if stock.unlotted[item_id] + change < 0}
    item_ids |= {stock.lots[lot_id].item_id for lot_id in lot_ids}
    if item_ids:
        raise CountReversalBalanceError(sorted(item_ids), sorted(lot_ids))


async def reverse_stock_count(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    *,
    reason: str,
    previous_counted_at: Mapping[uuid.UUID, datetime | None],
) -> CountReversal:
    """Reverses every line of a count and its labels, as a whole or not at all (write-off decisions
    56 and 57; count decision 129). `previous_counted_at`: the last count before this one of every
    item it counted, found by the caller. A count without lines only moves that back. Never commits."""
    _check_text(reference, reason)
    rows = await repository.count_lines_of(session, company_id=ctx.company_id, reference_id=reference.id)
    if any(movement.reference_code != reference.code for movement, _ in rows):
        raise InventoryContractError("the reference does not match its lines")
    stock = await _lock_stock(
        session,
        ctx,
        {movement.item_id for movement, _ in rows} | set(previous_counted_at),
        {allocation.lot_id for _, allocation in rows if allocation is not None and allocation.lot_id is not None},
    )
    originals = [movement for movement, _ in rows]
    if await repository.reversal_links(
        session, company_id=ctx.company_id, movement_ids=[movement.id for movement in originals]
    ):
        raise CountReversalConflictError("the count is already reversed")
    last_entry = {movement.item_id: movement.entry_number for movement in originals}  # in ledger order
    superseded = await repository.later_count_items(
        session, company_id=ctx.company_id, after=last_entry, exclude_reference_id=reference.id
    )
    if superseded:
        raise CountSupersededError(superseded)
    _check_reversal_labels(stock, rows)
    _check_reversal_balances(stock, rows)

    averages: dict[uuid.UUID, Decimal | None] = {}
    for item_id in last_entry:
        history = await repository.ledger_for_replay(session, company_id=ctx.company_id, item_id=item_id)
        replayed = replay_average(history, skip={m.id for m in originals if m.item_id == item_id})
        # A replay that ends at zero has no average: the known one stays, for the cost of the recipes (D6)
        averages[item_id] = replayed if replayed is not None else stock.averages[item_id]

    reversed_lines = []
    last_reversal: dict[uuid.UUID, StockMovement] = {}
    for original, allocation in rows:
        lot = stock.lots[allocation.lot_id] if allocation is not None and allocation.lot_id is not None else None
        portion = stock.portions[allocation.portion_id] if allocation is not None and allocation.portion_id else None
        reversal = StockMovement(
            item_id=original.item_id,
            movement_type=MovementType.REVERSAL,
            reversal_of_id=original.id,
            input_quantity=-original.input_quantity,
            input_unit=original.input_unit,
            applied_factor=original.applied_factor,
            quantity=-original.quantity,
            total_value=-original.total_value,
            unit_cost=original.unit_cost,
            average_cost_after=averages[original.item_id],
            reason=reason,
            origin=original.origin,
            reference_id=original.reference_id,
            reference_code=original.reference_code,
        )
        try:
            async with session.begin_nested():
                await ledger.append(session, ctx, reversal, effective_at=original.effective_at)
                if original.item_id in stock.unlotted:
                    await lots.write_parts(
                        session,
                        ctx,
                        reversal,
                        [(lot, -original.quantity)],
                        portion_id=portion.id if portion else None,
                    )
        except IntegrityError as exc:
            # A race lost on the unique index: the caller rolls the whole transaction back
            if constraint_name(exc) == _REVERSAL_UNIQUE_INDEX:
                raise CountReversalConflictError("the count is already reversed") from None
            raise
        if portion is not None:
            portion.status = PortionStatus.STORED if original.quantity < 0 else PortionStatus.USED
        elif lot is not None:
            _settle_whole_label(stock, lot, undo=True)
        last_reversal[original.item_id] = reversal
        reversed_lines.append(
            ReversedCountLine(
                movement_id=reversal.id,
                reversal_of_id=original.id,
                item_id=original.item_id,
                lot_id=lot.id if lot else None,
                portion_id=portion.id if portion else None,
                quantity=reversal.quantity,
                total_value=reversal.total_value,
                average_cost_after=reversal.average_cost_after,
            )
        )
    # One compensation per item whose cost a person adjusted after the count (Transactions 25 §6.3)
    for item_id, reversal in last_reversal.items():
        mine = [movement for movement in originals if movement.item_id == item_id]
        await stage_compensation(
            session,
            ctx,
            stock.items[item_id],
            original_entry=min(movement.entry_number for movement in mine),
            reversal=reversal,
            reversed_value=-sum((movement.total_value for movement in mine), _ZERO),
            before=CostState(stock.balances[item_id], stock.averages[item_id]),
        )
    _check_portioned_lots(stock)
    await session.flush()
    await repository.set_last_counted(session, company_id=ctx.company_id, values=dict(previous_counted_at))
    logger.info(
        "inventory_stock_count_reversed",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "reference_id": str(reference.id),
            "lines": len(reversed_lines),
        },
    )
    return CountReversal(lines=reversed_lines)
