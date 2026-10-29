"""Quantities of a production order and the stock status (Production 01 §10, cases 01 to 04)."""

from decimal import Decimal

import pytest

from src.modules.inventory.public import BaseUnit
from src.modules.production.quantities import required_base, stock_status
from src.modules.production.schemas.orders import StockStatus


@pytest.mark.parametrize(
    ("gross", "planned", "expected"),
    [("9000", "15000", "45000"), ("600", "4000", "800"), ("7", "1000", "2")],
)
def test_required_base_scales_and_rounds_to_whole_grams(gross, planned, expected):
    """Case 01: 7 × 1000 ÷ 3000 = 2.333 rounds down."""
    assert required_base(Decimal(gross), Decimal(planned), Decimal(3000), BaseUnit.G) == Decimal(expected)


def test_required_base_never_goes_below_the_smallest_step():
    """Case 02: 0.233 g becomes 1 g."""
    assert required_base(Decimal(7), Decimal(100), Decimal(3000), BaseUnit.G) == Decimal(1)


@pytest.mark.parametrize(("planned", "expected"), [("1000", "1.667"), ("1", "0.002")])
def test_required_base_in_units_keeps_three_places(planned, expected):
    """Case 03: 5 × 1 ÷ 3000 = 0.0017 rounds up to 0.002."""
    assert required_base(Decimal(5), Decimal(planned), Decimal(3000), BaseUnit.UN) == Decimal(expected)


@pytest.mark.parametrize(
    ("available", "expected"),
    [
        ("12", StockStatus.AVAILABLE),
        ("6", StockStatus.PARTIAL),
        ("5.999", StockStatus.MISSING),
        ("0", StockStatus.MISSING),
        ("-1", StockStatus.MISSING),
    ],
)
def test_stock_status_by_coverage(available, expected):
    """Case 04."""
    assert stock_status(Decimal(available), Decimal(12)) == expected
