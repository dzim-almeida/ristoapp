"""Quantities of a production order (decision 38)."""

from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.public import BaseUnit
from src.modules.production.constants import QUANTITY_PLACES


def required_base(gross_base: Decimal, planned_base: Decimal, yield_base: Decimal, base_unit: BaseUnit) -> Decimal:
    """Gross quantity of one recipe yield scaled to the order (decision 38): whole g and ml,
    3 places in un, half up, never below the smallest step."""
    raw = gross_base * planned_base / yield_base
    step = Decimal(1) if base_unit is not BaseUnit.UN else QUANTITY_PLACES
    rounded = raw.quantize(step, rounding=ROUND_HALF_UP)
    return max(rounded, step)
