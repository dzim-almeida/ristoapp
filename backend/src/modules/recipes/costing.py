"""Pure costing arithmetic of the recipes (Tech-spec 02 §6.4): no database, no float.

Every rounding is half up. Values shown per portion are rounded to 2 places before they
enter the next formula: what the screen shows is what the math uses.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from src.modules.recipes.constants import (
    CODE_MIN_DIGITS,
    CODE_PREFIX,
    DISPLAY_COST_PLACES,
    FACTOR_PLACES,
    HEALTH_ALERT_ABOVE,
    HEALTH_PROFITABLE_BELOW,
    MARGIN_CRITICAL_BELOW,
    MARGIN_TARGET_ABOVE,
    MONEY_PLACES,
    PERCENT_PLACES,
    QUANTITY_PLACES,
    UNIT_COST_PLACES,
)

_HUNDRED = Decimal(100)


class Health(StrEnum):
    PROFITABLE = "profitable"  # Lucrativo
    BALANCED = "balanced"  # Equilibrado
    ALERT = "alert"  # Alerta CMV


class MarginBand(StrEnum):
    CRITICAL = "critical"
    REGULAR = "regular"
    TARGET = "target"


@dataclass(frozen=True, slots=True)
class FinalDishFinancials:
    ingredients_cost: Decimal  # 2 places, sum of the rounded line costs
    cost_per_portion: Decimal  # ingredients / portions
    labor_cost: Decimal
    additional_costs: Decimal
    other_fees: Decimal
    consolidated_cost: Decimal  # ingredients + labor + additional + fees
    consolidated_cost_per_portion: Decimal
    markup: Decimal
    suggested_price: Decimal  # consolidated per portion × markup (decision 17), no rounding rule (19)
    menu_price: Decimal
    profit: Decimal  # menu price − consolidated per portion
    margin_percent: Decimal  # profit / menu price × 100, 1 place
    margin_band: MarginBand
    cmv_percent: Decimal  # cost per portion (ingredients) / menu price × 100, 1 place (decision 18)
    health: Health


@dataclass(frozen=True, slots=True)
class SubRecipeFinancials:
    ingredients_cost: Decimal
    cost_per_portion: Decimal  # ingredients / portions (doses)
    ingredients_cost_per_unit: Decimal  # ingredients / yield, per control unit, 4 places ("R$ 10,36 / KG")
    labor_cost: Decimal
    losses_cost: Decimal
    consolidated_cost: Decimal  # ingredients + labor + losses (decision 20)
    cost_per_unit: Decimal  # consolidated / yield, per control unit, 4 places ("Custo total por kg")
    cost_per_dose: Decimal  # consolidated / doses
    unit_cost_base: Decimal  # consolidated / yield_base, 8 places: what it passes on (decision 21)


def round_half_up(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_UP)


def line_cost(gross_base: Decimal, unit_cost_base: Decimal | None) -> Decimal:
    """Cost of a composition line; an item without average cost counts as zero (decision 21)."""
    if unit_cost_base is None:
        return Decimal("0.00")
    return round_half_up(gross_base * unit_cost_base, MONEY_PLACES)


def health_of(cmv_percent: Decimal) -> Health:
    """On the 1-place value the screen shows (Tech-spec 02 D2)."""
    if cmv_percent < HEALTH_PROFITABLE_BELOW:
        return Health.PROFITABLE
    if cmv_percent > HEALTH_ALERT_ABOVE:
        return Health.ALERT
    return Health.BALANCED


def margin_band_of(margin_percent: Decimal) -> MarginBand:
    if margin_percent < MARGIN_CRITICAL_BELOW:
        return MarginBand.CRITICAL
    if margin_percent > MARGIN_TARGET_ABOVE:
        return MarginBand.TARGET
    return MarginBand.REGULAR


def percent_of(part: Decimal, whole: Decimal) -> Decimal:
    return round_half_up(part / whole * _HUNDRED, PERCENT_PLACES)


@dataclass(frozen=True, slots=True)
class DishCmv:
    percent: Decimal  # cost / price x 100, 1 place
    health: Health


def dish_cmv(cost: Decimal, price: Decimal) -> DishCmv:
    """The CMV % and the band of any cost and price, as the recipe screen gives them (Tech-spec 39)."""
    if price <= 0:
        raise ValueError("a CMV needs a price above zero")
    percent = percent_of(cost, price)
    return DishCmv(percent, health_of(percent))


def final_dish_financials(
    ingredients: Decimal,
    *,
    portions: int,
    labor: Decimal,
    additional: Decimal,
    fees: Decimal,
    markup: Decimal,
    menu_price: Decimal,
) -> FinalDishFinancials:
    """Extra costs are for the whole recipe and split by the portions (decision 17)."""
    cost_per_portion = round_half_up(ingredients / portions, MONEY_PLACES)
    consolidated = ingredients + labor + additional + fees
    consolidated_per_portion = round_half_up(consolidated / portions, MONEY_PLACES)
    profit = menu_price - consolidated_per_portion
    margin = percent_of(profit, menu_price)
    cmv = percent_of(cost_per_portion, menu_price)
    return FinalDishFinancials(
        ingredients_cost=ingredients,
        cost_per_portion=cost_per_portion,
        labor_cost=labor,
        additional_costs=additional,
        other_fees=fees,
        consolidated_cost=consolidated,
        consolidated_cost_per_portion=consolidated_per_portion,
        markup=markup,
        suggested_price=round_half_up(consolidated_per_portion * markup, MONEY_PLACES),
        menu_price=menu_price,
        profit=profit,
        margin_percent=margin,
        margin_band=margin_band_of(margin),
        cmv_percent=cmv,
        health=health_of(cmv),
    )


def sub_recipe_financials(
    ingredients: Decimal,
    *,
    portions: int,
    yield_quantity: Decimal,
    yield_base: Decimal,
    labor: Decimal,
    losses: Decimal,
) -> SubRecipeFinancials:
    """`yield_quantity` in the unit of control (kg, l or un); `yield_base` in g, ml or un."""
    consolidated = ingredients + labor + losses
    return SubRecipeFinancials(
        ingredients_cost=ingredients,
        cost_per_portion=round_half_up(ingredients / portions, MONEY_PLACES),
        ingredients_cost_per_unit=round_half_up(ingredients / yield_quantity, DISPLAY_COST_PLACES),
        labor_cost=labor,
        losses_cost=losses,
        consolidated_cost=consolidated,
        cost_per_unit=round_half_up(consolidated / yield_quantity, DISPLAY_COST_PLACES),
        cost_per_dose=round_half_up(consolidated / portions, MONEY_PLACES),
        unit_cost_base=round_half_up(consolidated / yield_base, UNIT_COST_PLACES),
    )


def format_code(number: int) -> str:
    return f"{CODE_PREFIX}{number:0{CODE_MIN_DIGITS}d}"


def correction_factor_of(gross: Decimal, net: Decimal) -> Decimal:
    return round_half_up(gross / net, FACTOR_PLACES)


def net_from_factor(gross: Decimal, factor: Decimal) -> Decimal:
    return round_half_up(gross / factor, QUANTITY_PLACES)
