"""Units of measure and conversion to the base unit (decision 9, plan §4).

There is no conversion between quantities (kg to ml, kg to un): it only exists through
a package with an explicit factor.
"""

from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.constants import BASE_PLACES, QUANTITY_PLACES
from src.modules.inventory.schemas.items import BaseUnit, Unit

# unit -> (base unit, factor to the base)
UNIT_TO_BASE: dict[Unit, tuple[BaseUnit, Decimal]] = {
    Unit.KG: (BaseUnit.G, Decimal(1000)),
    Unit.G: (BaseUnit.G, Decimal(1)),
    Unit.L: (BaseUnit.ML, Decimal(1000)),
    Unit.ML: (BaseUnit.ML, Decimal(1)),
    Unit.UN: (BaseUnit.UN, Decimal(1)),
}


def base_unit_of(unit: Unit) -> BaseUnit:
    return UNIT_TO_BASE[unit][0]


def is_compatible(unit: Unit, base: BaseUnit) -> bool:
    return base_unit_of(unit) is base


def factor_to_base(unit: Unit) -> Decimal:
    return UNIT_TO_BASE[unit][1]


def to_base(quantity: Decimal, factor: Decimal) -> Decimal:
    """quantity × factor, rounded half up to 4 places (decision 10)."""
    return (quantity * factor).quantize(BASE_PLACES, rounding=ROUND_HALF_UP)


def to_display(base_quantity: Decimal, unit: Unit) -> Decimal:
    """base ÷ unit factor, rounded half up to 3 places."""
    return (base_quantity / factor_to_base(unit)).quantize(QUANTITY_PLACES, rounding=ROUND_HALF_UP)


def is_exact_in_base(base_quantity: Decimal, base: BaseUnit) -> bool:
    """Whole grams and milliliters; units with up to 3 places (decisions 22 and 41)."""
    if base is BaseUnit.UN:
        return base_quantity == base_quantity.quantize(QUANTITY_PLACES)
    return base_quantity == base_quantity.to_integral_value()


def round_to_base(quantity: Decimal, base: BaseUnit) -> Decimal:
    """Half up to what the stock accepts: a whole g or ml, or up to 3 places in un (sales decision 16, F6)."""
    places = QUANTITY_PLACES if base is BaseUnit.UN else Decimal(1)
    return quantity.quantize(places, rounding=ROUND_HALF_UP)


def unit_label(unit: Unit) -> str:
    """Label shown next to a quantity: "L" for liters, the code itself for the others."""
    return "L" if unit is Unit.L else unit.value


def format_quantity(value: Decimal, unit: Unit) -> str:
    """Decimal(45.500) + kg -> "45,5 kg"; Decimal(12000.000) + g -> "12.000 g" (pt-BR, no trailing
    zeros). For messages shown to the end user."""
    quantized = value.quantize(QUANTITY_PLACES, rounding=ROUND_HALF_UP)
    whole, _, fraction = f"{abs(quantized):f}".partition(".")
    fraction = fraction.rstrip("0")
    text = f"{int(whole):,}".replace(",", ".") + (f",{fraction}" if fraction else "")
    return f"{'-' if quantized < 0 else ''}{text} {unit_label(unit)}"
