"""The CMV over the stock of the cycle, a pure function (Stock-Count 33 §10.4, cases 08 to 11)."""

from decimal import Decimal

import pytest

from src.modules.stock_count.services.cmv import stock_cmv_percent


def test_the_percent_of_the_frame_has_one_place():
    """Spec 33 · case 08."""
    assert stock_cmv_percent(Decimal("775.70"), Decimal("1007.70")) == Decimal("77.0")


@pytest.mark.parametrize(("total", "stock_value", "expected"), [("1", "16", "6.3"), ("1", "3", "33.3")])
def test_the_percent_rounds_half_up(total, stock_value, expected):
    """Spec 33 · case 09: 6.25 goes up."""
    assert stock_cmv_percent(Decimal(total), Decimal(stock_value)) == Decimal(expected)


@pytest.mark.parametrize("stock_value", ["0", "-10"])
def test_there_is_no_percent_without_stock_in_the_cycle(stock_value):
    """Spec 33 · case 10."""
    assert stock_cmv_percent(Decimal("5"), Decimal(stock_value)) is None


def test_a_negative_cmv_keeps_its_sign():
    """Spec 33 · case 11: a surplus bigger than what left."""
    assert stock_cmv_percent(Decimal("-30"), Decimal("100")) == Decimal("-30.0")
