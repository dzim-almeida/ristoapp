"""Rounding, cost and stock level rules (decisions 4, 10 and 11). Pure functions, no database."""

from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.constants import CRITICAL_RATIO, MONEY_PLACES, UNIT_COST_PLACES
from src.modules.inventory.database.repository import StockSnapshot
from src.modules.inventory.schemas.items import InitialCostRequest, StockLevel, ValuationMethod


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


def current_cost(method: ValuationMethod, snapshot: StockSnapshot) -> Decimal | None:
    """Cost per base unit under the item's rule."""
    if method is ValuationMethod.MOVING_AVERAGE:
        return snapshot.average_cost
    return snapshot.last_purchase_cost


def stock_value(balance: Decimal, cost: Decimal | None) -> Decimal:
    """Rounding the cost to 8 places may leave a cent of difference (accepted, §6.6)."""
    if balance <= 0 or cost is None:
        return Decimal("0.00")
    return round_half_up(balance * cost, MONEY_PLACES)


def stock_level(balance: Decimal, minimum: Decimal, maximum: Decimal) -> StockLevel:
    """Decision 11, evaluated in this order."""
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
}
BELOW_MINIMUM_LEVELS = frozenset({StockLevel.OUT_OF_STOCK, StockLevel.CRITICAL, StockLevel.LOW})
