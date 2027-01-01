"""The cost and the price of what was sold, and the rows of the dishes (Dashboard 04 §6.2 to §6.4). Pure.

A sale recorded with its cost uses it; the rest of the units, from before the cost was recorded (Sales 23), use the
cost of today, and the row says it is estimated. Quantities and values are added up and divided once.
"""

import uuid
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, fields
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from src.modules.dashboard.constants import CHART_DISHES_MAX
from src.modules.dashboard.schemas.dishes import DishIssue, DishRowOut
from src.modules.dashboard.services.numbers import ZERO, money
from src.modules.inventory.public import BaseUnit, StockItemInfo
from src.modules.recipes.public import DishFinancials, dish_cmv
from src.modules.sales.public import DishSales

_UNITS = Decimal("0.001")


@dataclass(frozen=True, slots=True)
class Sold:
    """What a dish or a resale item sold over the windows used."""

    units: Decimal = ZERO
    costed_units: Decimal = ZERO
    cost_value: Decimal = ZERO
    menu_value: Decimal = ZERO
    priced_units: Decimal = ZERO
    revenue: Decimal = ZERO

    def __add__(self, other: "Sold") -> "Sold":
        return Sold(*(getattr(self, part.name) + getattr(other, part.name) for part in fields(Sold)))


def sum_sales(sales: Iterable[DishSales], newest: Mapping[uuid.UUID, uuid.UUID]) -> dict[uuid.UUID, Sold]:
    """By recipe or stock item; an item that changed its unit goes under the one that took its place."""
    found: dict[uuid.UUID, Sold] = {}
    for each in sales:
        key = each.recipe_id if each.recipe_id is not None else newest.get(each.item_id, each.item_id)
        one = Sold(each.sold, each.costed_units, each.cost_value, each.menu_value, each.priced_units, each.revenue)
        found[key] = found.get(key, Sold()) + one
    return found


@dataclass(frozen=True, slots=True)
class _Unit:
    """The mean of one unit, not rounded."""

    cost: Decimal | None
    price: Decimal | None
    estimated: bool = False


def _of_dish(dish: DishFinancials, sold: Sold) -> _Unit:
    """The price is the one of the menu on the day of the sale, not the one charged (D2)."""
    today = _Unit(None if dish.missing_cost else dish.unit_cost, dish.menu_price)
    if sold.units == 0:
        return today
    rest = sold.units - sold.costed_units
    if rest == 0:
        return _Unit(sold.cost_value / sold.units, sold.menu_value / sold.units)
    if today.cost is not None:
        cost = (sold.cost_value + rest * today.cost) / sold.units
        return _Unit(cost, (sold.menu_value + rest * dish.menu_price) / sold.units, estimated=True)
    if sold.costed_units > 0:
        return _Unit(sold.cost_value / sold.costed_units, sold.menu_value / sold.costed_units, estimated=True)
    return today


def _of_resale(item: StockItemInfo, sold: Sold) -> _Unit:
    """The price is the mean one charged: the system has no menu price for a stock item (D3)."""
    price = sold.revenue / sold.priced_units if sold.priced_units > 0 else None
    rest = sold.units - sold.costed_units
    today = item.average_cost if item.base_unit == BaseUnit.UN else None
    if rest == 0:
        return _Unit(sold.cost_value / sold.units, price)
    if today is not None:
        return _Unit((sold.cost_value + rest * today) / sold.units, price, estimated=True)
    return _Unit(sold.cost_value / sold.costed_units if sold.costed_units > 0 else None, price, estimated=sold.costed_units > 0)


def _row(kind: Literal["dish", "resale"], row_id: uuid.UUID, name: str, unit: _Unit, sold: Decimal | None) -> DishRowOut:
    issue = None
    if unit.cost is None:
        issue = DishIssue.MISSING_COST
    elif not unit.price:
        issue = DishIssue.NO_PRICE
    cmv = dish_cmv(unit.cost, unit.price) if issue is None else None
    return DishRowOut(
        kind=kind, id=row_id, name=name, cost=money(unit.cost) if unit.cost is not None else None,
        cmv_percent=cmv.percent if cmv else None, health=cmv.health if cmv else None,
        sold=sold.quantize(_UNITS, rounding=ROUND_HALF_UP) if sold is not None else None, estimated=unit.estimated, issue=issue,
    )  # fmt: skip


def dish_rows(
    dishes: Iterable[DishFinancials], sold: Mapping[uuid.UUID, Sold] | None, items: Mapping[uuid.UUID, StockItemInfo]
) -> list[DishRowOut]:
    """The active dishes and, with sales, the resale items sold (`items`). `sold` None: the recipes of today."""
    if sold is None:
        return [_row("dish", dish.recipe_id, dish.name, _of_dish(dish, Sold()), None) for dish in dishes]
    nothing = Sold()
    rows = [
        _row("dish", dish.recipe_id, dish.name, _of_dish(dish, each), each.units)
        for dish in dishes
        for each in (sold.get(dish.recipe_id, nothing),)
    ]
    resale = [_row("resale", item.id, item.name, _of_resale(item, sold[item.id]), sold[item.id].units) for item in items.values()]
    return rows + resale


def chart_dishes(rows: Collection[DishRowOut]) -> tuple[list[DishRowOut], int]:
    """The ones with a CMV %, and how many they are. Past the limit stay the most sold ones or, without sales,
    the ones with the highest CMV %."""
    found = [row for row in rows if row.cmv_percent is not None]
    kept = sorted(found, key=lambda row: (-(row.sold or ZERO), -row.cmv_percent, row.name, row.id))[:CHART_DISHES_MAX]
    return sorted(kept, key=lambda row: (row.cmv_percent, row.name, row.id)), len(found)
