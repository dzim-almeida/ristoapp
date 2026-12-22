"""Rounding, cost and stock level rules (decisions 4, 10 and 11). Pure functions, no database."""

import uuid
from collections.abc import Sequence, Set
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.constants import CRITICAL_RATIO, MONEY_PLACES, UNIT_COST_PLACES
from src.modules.inventory.database.model import MovementType
from src.modules.inventory.schemas.items import InitialCostRequest, StockLevel


def round_half_up(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_UP)


def entry_total(cost: InitialCostRequest, input_quantity: Decimal) -> Decimal:
    """total_value as typed, or unit_price × typed quantity, to 2 places (decision 10)."""
    if cost.total_value is not None:
        return round_half_up(cost.total_value, MONEY_PLACES)
    assert cost.unit_price is not None  # guaranteed by InitialCostRequest
    return round_half_up(cost.unit_price * input_quantity, MONEY_PLACES)


def unit_cost(total_value: Decimal, base_quantity: Decimal) -> Decimal:
    return round_half_up(total_value / base_quantity, UNIT_COST_PLACES)


def moving_average_after(
    balance: Decimal, average: Decimal | None, quantity: Decimal, total_value: Decimal
) -> Decimal:
    """Average cost after an entry with cost (decision 4). With no stock left, the entry sets it."""
    if balance <= 0 or average is None:
        return unit_cost(total_value, quantity)
    return round_half_up((balance * average + total_value) / (balance + quantity), UNIT_COST_PLACES)


@dataclass(frozen=True, slots=True)
class ReplayLine:
    """What the replay needs of a ledger line."""

    id: uuid.UUID
    movement_type: str
    quantity: Decimal  # base unit, signed
    total_value: Decimal | None
    reversal_of_id: uuid.UUID | None
    is_reversed: bool
    unit_cost: Decimal | None = None  # per base unit; a cost adjustment sets the average to it (Inventory 60)


def replay_average(lines: Sequence[ReplayLine], *, skip: uuid.UUID | Set[uuid.UUID]) -> Decimal | None:
    """Moving average of the item as if `skip` (one line, or the set of lines of a sale posting,
    Transactions 18) had never existed (Transactions decision 13). A set of outgoing lines leaves
    the replay together: each one changes the balance that weighs on the next entry.

    `lines` come in ledger order (entry_number). Reversal lines and every line already
    reversed are left out too: a pair original + reversal is the same as neither. Outgoing
    lines between the original and the reversal keep the cost recorded then (accepted, D5).

    A cost adjustment sets the average (Inventory 60 §6.3): what came before no longer weighs. With no
    stock left, the average is None, unless an adjustment set it after the last entry with cost (the
    cost an adjustment gives an item without stock, decision 7)."""
    skipped = {skip} if isinstance(skip, uuid.UUID) else skip
    balance, average, adjusted = Decimal(0), None, False
    for line in lines:
        if line.id in skipped or line.is_reversed or line.movement_type == MovementType.REVERSAL:
            continue
        if line.movement_type == MovementType.COST_ADJUSTMENT:
            average, adjusted = line.unit_cost, True  # the person set it: what came before no longer weighs
            continue
        if line.quantity > 0 and line.total_value is not None:  # entry with cost
            average, adjusted = moving_average_after(balance, average, line.quantity, line.total_value), False
        balance += line.quantity
    return average if balance > 0 or adjusted else None


def stock_value(balance: Decimal, cost: Decimal | None) -> Decimal:
    """Rounding the cost to 8 places may leave a cent of difference (accepted, §6.6)."""
    if balance <= 0 or cost is None:
        return Decimal("0.00")
    return round_half_up(balance * cost, MONEY_PLACES)


def stock_level(balance: Decimal, minimum: Decimal | None, maximum: Decimal | None) -> StockLevel:
    """Decision 11, evaluated in this order."""
    if minimum is None or maximum is None:
        return StockLevel.PENDING_LIMITS
    if balance <= 0:
        return StockLevel.OUT_OF_STOCK
    if balance <= minimum * CRITICAL_RATIO:
        return StockLevel.CRITICAL
    if balance < minimum:
        return StockLevel.LOW
    if balance > maximum:
        return StockLevel.EXCESS
    return StockLevel.IDEAL


# Order of GET /items?sort=stock_level and the "below minimum" card (decision 21)
STOCK_LEVEL_SEVERITY: dict[StockLevel, int] = {
    StockLevel.OUT_OF_STOCK: 0,
    StockLevel.CRITICAL: 1,
    StockLevel.LOW: 2,
    StockLevel.IDEAL: 3,
    StockLevel.EXCESS: 4,
    StockLevel.PENDING_LIMITS: 5,
}
BELOW_MINIMUM_LEVELS = frozenset({StockLevel.OUT_OF_STOCK, StockLevel.CRITICAL, StockLevel.LOW})


def is_below_minimum(balance: Decimal, minimum: Decimal | None, maximum: Decimal | None) -> bool:
    """The "below minimum" card and filter: an item without a minimum is never below it,
    even when it is out of stock (F12, 2026-12-04); neither is one with pending limits
    (Inventory 43)."""
    return minimum is not None and minimum > 0 and stock_level(balance, minimum, maximum) in BELOW_MINIMUM_LEVELS
