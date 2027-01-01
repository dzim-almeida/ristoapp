"""The cost and the CMV % of each dish (Dashboard 04 §10, cases 01 to 07). Pure."""

import uuid
from dataclasses import replace
from decimal import Decimal as D

import pytest

from src.modules.dashboard.constants import CHART_DISHES_MAX
from src.modules.dashboard.services.dish_rows import Sold, chart_dishes, dish_rows, sum_sales
from src.modules.inventory.public import BaseUnit, ItemKind, StockItemInfo, StockLevel, Unit
from src.modules.recipes.public import DishFinancials, Health, dish_cmv
from src.modules.sales.public import DishSales


def dish(name: str = "Filé", cost: str = "12.00", price: str = "40.00", *, missing: bool = False) -> DishFinancials:
    now = dish_cmv(D(cost), D(price))
    return DishFinancials(
        recipe_id=uuid.uuid4(), code="REC-001", name=name, is_active=True, unit_cost=D(cost), menu_price=D(price),
        cmv_percent=None if missing else now.percent, health=None if missing else now.health, missing_cost=missing,
    )  # fmt: skip


SODA = StockItemInfo(
    id=uuid.uuid4(), name="Refrigerante", kind=ItemKind.RAW, unit=Unit.UN, base_unit=BaseUnit.UN, is_active=True, is_resale=True,
    category="Bebidas", correction_factor=D(1), balance=D(10), stock_level=StockLevel.IDEAL, min_stock=None, max_stock=None,
    average_cost=D("3.00"), sku=None,
)  # fmt: skip


def sold(units, costed=0, cost=0, menu=0, priced=0, revenue=0) -> Sold:
    return Sold(*map(D, (units, costed, cost, menu, priced, revenue)))


def one(of: DishFinancials, sales: Sold) -> tuple:
    [row] = dish_rows([of], {of.recipe_id: sales}, {})
    return str(row.cost) if row.cost is not None else None, row.cmv_percent, row.estimated, row.issue


def resale(sales: Sold, item: StockItemInfo = SODA) -> tuple:
    [row] = dish_rows([], {item.id: sales}, {item.id: item})
    return str(row.cost) if row.cost is not None else None, row.cmv_percent, row.estimated, row.issue


def test_the_recorded_costs():
    """Case 01: 2 at R$ 10 and 3 at R$ 12, with menu prices of R$ 40 and R$ 50. Not the recipe of now."""
    assert one(dish(), sold(5, 5, 56, 230)) == ("11.20", D("24.3"), False, None)


def test_a_part_without_a_recorded_cost():
    """Case 02: 5 recorded at R$ 10 over R$ 50, and 5 with the recipe of now, R$ 12 over R$ 40."""
    assert one(dish(), sold(10, 5, 50, 250)) == ("11.00", D("24.4"), True, None)


def test_a_part_without_any_cost():
    """Case 03: only the recorded ones."""
    assert one(dish(missing=True), sold(10, 5, 50, 250)) == ("10.00", D("20.0"), True, None)


def test_no_cost_at_all():
    """Case 04."""
    assert one(dish(missing=True), sold(10)) == (None, None, False, "missing_cost")


def test_an_active_dish_that_did_not_sell():
    """Case 05: the recipe of now, zero sold; without sales, `sold` is unknown."""
    beef = dish()

    [with_sales], [without] = dish_rows([beef], {}, {}), dish_rows([beef], None, {})

    assert (with_sales.cost, with_sales.cmv_percent, with_sales.health, with_sales.sold) == (12, D("30.0"), beef.health, 0)
    assert without == with_sales.model_copy(update={"sold": None})


@pytest.mark.parametrize(
    ("sales", "expected"),
    [
        (sold(10, 10, 25, priced=4, revenue=20), ("2.50", D("50.0"), False, None)),  # R$ 5 charged
        (sold(10, 5, 10, priced=10, revenue=100), ("2.50", D("25.0"), True, None)),  # the other 5 at R$ 3 of now
        (sold(10, 10, 25), ("2.50", None, False, "no_price")),
        (sold(10, 10, 25, priced=10, revenue=0), ("2.50", None, False, "no_price")),  # given away
    ],
)
def test_a_resale_item(sales, expected):
    """Case 06."""
    assert resale(sales) == expected


def test_a_resale_item_no_longer_counted_in_units():
    """Case 06: the cost of now is of another unit."""
    weighed = replace(SODA, base_unit=BaseUnit.G)

    assert resale(sold(10, priced=10, revenue=100), weighed) == (None, None, False, "missing_cost")
    assert resale(sold(10, 5, 20, priced=10, revenue=100), weighed) == ("4.00", D("40.0"), True, None)


def test_the_windows_add_up_under_the_newest_item():
    old, new, recipe = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

    def sale(recipe_id, item_id, units: int) -> DishSales:
        return DishSales(recipe_id, item_id, *map(D, (units, units, units * 2, 0, units, units * 5)))

    found = sum_sales([sale(None, old, 3), sale(None, new, 4), sale(recipe, None, 1)], {old: new, new: new})

    assert found == {new: sold(7, 7, 14, 0, 7, 35), recipe: sold(1, 1, 2, 0, 1, 5)}


def test_the_limit_of_the_chart():
    """Case 07: the least sold is the one out; the answer goes from the lowest CMV % to the highest."""
    dishes = [dish(f"Prato {n:03d}", cost=str(5 + n % 30)) for n in range(CHART_DISHES_MAX + 1)]
    sales = {each.recipe_id: sold(n + 1) for n, each in enumerate(dishes)}

    shown, found = chart_dishes(dish_rows(dishes, sales, {}))
    by_cmv, _ = chart_dishes(dish_rows(dishes, None, {}))

    assert (len(shown), found, dishes[0].recipe_id in {row.id for row in shown}) == (300, 301, False)
    assert [row.cmv_percent for row in shown] == sorted(row.cmv_percent for row in shown)
    assert (len(by_cmv), min(row.cmv_percent for row in by_cmv)) == (300, D("12.5"))
    assert shown[-1].health is Health.ALERT
