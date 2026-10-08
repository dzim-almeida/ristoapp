from decimal import Decimal

import pytest

from src.modules.inventory.schemas.items import BaseUnit, Unit
from src.modules.inventory.units import base_unit_of, is_compatible, to_base, to_display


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
