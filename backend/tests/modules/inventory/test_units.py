from decimal import Decimal

import pytest

from src.modules.inventory.schemas.items import BaseUnit, Unit
from src.modules.inventory.units import base_unit_of, is_compatible, is_exact_in_base, round_to_base, to_base, to_display


@pytest.mark.parametrize(
    ("unit", "base"),
    [(Unit.KG, BaseUnit.G), (Unit.G, BaseUnit.G), (Unit.L, BaseUnit.ML), (Unit.ML, BaseUnit.ML), (Unit.UN, BaseUnit.UN)],
)
def test_base_unit_of_each_unit(unit, base):
    """Inventory 02 · case 05."""
    assert base_unit_of(unit) is base


@pytest.mark.parametrize(
    ("unit", "base", "expected"),
    [(Unit.KG, BaseUnit.ML, False), (Unit.UN, BaseUnit.G, False), (Unit.L, BaseUnit.ML, True)],
)
def test_is_compatible_only_within_the_same_quantity(unit, base, expected):
    """Inventory 02 · case 06."""
    assert is_compatible(unit, base) is expected


def test_conversions_round_half_up_to_fixed_places():
    """Inventory 02 · case 07."""
    assert str(to_base(Decimal("1.2"), Decimal("1000"))) == "1200.0000"
    assert str(to_base(Decimal("2.333"), Decimal("1200.5"))) == "2800.7665"
    assert str(to_display(Decimal("45500"), Unit.KG)) == "45.500"
    assert str(to_display(Decimal("1234.5678"), Unit.KG)) == "1.235"


@pytest.mark.parametrize(
    ("quantity", "base", "expected"),
    [
        ("999.9999", BaseUnit.G, False),
        ("1000.0000", BaseUnit.G, True),
        ("5.0010", BaseUnit.UN, True),
        ("2.5005", BaseUnit.UN, False),
        ("500", BaseUnit.ML, True),
    ],
)
def test_exact_base_quantity_is_whole_grams_or_three_places_of_units(quantity, base, expected):
    """Transactions 08 · units case."""
    assert is_exact_in_base(Decimal(quantity), base) is expected


@pytest.mark.parametrize(
    ("quantity", "base", "expected"),
    [
        ("1250.5", BaseUnit.G, "1251"),
        ("1250.4", BaseUnit.ML, "1250"),
        ("12.3455", BaseUnit.UN, "12.346"),
        ("0.4", BaseUnit.G, "0"),
    ],
)
def test_round_to_base_rounds_half_up_to_what_the_stock_accepts(quantity, base, expected):
    """Inventory 23 · case 22."""
    assert round_to_base(Decimal(quantity), base) == Decimal(expected)
