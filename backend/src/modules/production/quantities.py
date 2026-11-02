"""Quantities of a production order (decision 38) and the stock status of a requirement."""

from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.public import BaseUnit
from src.modules.production.constants import PARTIAL_RATIO, QUANTITY_PLACES
from src.modules.production.schemas.orders import StockStatus


def required_base(gross_base: Decimal, planned_base: Decimal, yield_base: Decimal, base_unit: BaseUnit) -> Decimal:
    """Gross quantity of one recipe yield scaled to the order (decision 38): whole g and ml,
    3 places in un, half up, never below the smallest step."""
    raw = gross_base * planned_base / yield_base
    step = Decimal(1) if base_unit is not BaseUnit.UN else QUANTITY_PLACES
    rounded = raw.quantize(step, rounding=ROUND_HALF_UP)
    return max(rounded, step)


def stock_status(available: Decimal, required: Decimal) -> StockStatus:
    """Available at 100%, partial from 50% (Production 01 D5), missing below."""
    if available >= required:
        return StockStatus.AVAILABLE
    if available >= required * PARTIAL_RATIO:
        return StockStatus.PARTIAL
    return StockStatus.MISSING
