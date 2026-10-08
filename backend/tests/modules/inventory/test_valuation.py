from decimal import Decimal

import pytest

from src.modules.inventory.schemas.items import InitialCostRequest, StockLevel
from src.modules.inventory.valuation import (
    entry_total,
    moving_average_after,
    stock_level,
    stock_value,
    unit_cost,
)

D = Decimal


def test_moving_average_follows_the_plan_example():
    """Inventory 02 · case 08: 20 kg at 0.045/g, 9 kg out, 4 kg in for R$ 200."""
    initial = moving_average_after(D(0), None, D(20000), D("900.00"))
    after_entry = moving_average_after(D(11000), initial, D(4000), D("200.00"))

    assert str(initial) == "0.04500000"
    assert str(after_entry) == "0.04633333"
    assert str(stock_value(D(15000), after_entry)) == "695.00"


def test_entry_total_from_unit_price_or_total_value():
    """Inventory 02 · case 09."""
    by_price = entry_total(InitialCostRequest(unit_price="45.00"), D("1.537"))
    by_total = entry_total(InitialCostRequest(total_value="129.00"), D("10"))

    assert (str(by_price), str(by_total)) == ("69.17", "129.00")


def test_unit_cost_has_eight_places():
    """Inventory 02 · case 10."""
    assert str(unit_cost(D("129.00"), D(12000))) == "0.01075000"


@pytest.mark.parametrize(("balance", "average"), [(D(0), D("0.05")), (D(500), None)])
def test_moving_average_without_stock_or_cost_is_the_entry_cost(balance, average):
    """Inventory 02 · case 11."""
    assert moving_average_after(balance, average, D(4000), D("200.00")) == unit_cost(D("200.00"), D(4000))


@pytest.mark.parametrize(
    ("balance", "expected"),
    [
        (0, StockLevel.OUT_OF_STOCK),
        (1500, StockLevel.CRITICAL),
        (2500, StockLevel.CRITICAL),
        (2501, StockLevel.LOW),
        (4999, StockLevel.LOW),
        (5000, StockLevel.IDEAL),
        (30000, StockLevel.IDEAL),
        (30001, StockLevel.EXCESS),
    ],
)
def test_stock_level_bands(balance, expected):
    """Inventory 02 · case 12."""
    assert stock_level(D(balance), D(5000), D(30000)) is expected


def test_stock_level_with_zero_minimum_is_ideal():
    """Inventory 02 · case 13."""
    assert stock_level(D("0.5"), D(0), D(10)) is StockLevel.IDEAL


@pytest.mark.parametrize(("balance", "cost"), [(D(0), D("0.05")), (D(100), None)])
def test_stock_value_without_stock_or_cost_is_zero(balance, cost):
    """Inventory 02 · case 14."""
    assert str(stock_value(balance, cost)) == "0.00"
