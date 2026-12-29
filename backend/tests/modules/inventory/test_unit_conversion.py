"""The exact ratio of a change of unit (Inventory 62 §10, cases 1 to 5)."""

import random
import uuid
from decimal import Decimal
from fractions import Fraction

import pytest

from src.modules.inventory.conversion import ItemLineage, ReplacementLink, UnitConversion, smallest_step
from src.modules.inventory.schemas.items import BaseUnit
from src.modules.inventory.valuation import stock_value, unit_cost

G, ML, UN = BaseUnit.G, BaseUnit.ML, BaseUnit.UN


def conversion(old_base: BaseUnit, new_base: BaseUnit, old: str | int, new: str | int) -> UnitConversion:
    return UnitConversion(old_base, new_base, Decimal(old), Decimal(new))


@pytest.mark.parametrize(
    ("units", "grams", "expected"),
    [
        (50, "200", "1.000"),  # case 1
        (30, "1000", "3.000"),  # case 2: 333.33... g per unit, never rounded
        (30, "10000", "30.000"),
        (2, "3", "0.001"),  # case 3
        (2, "7", "0.001"),
        (2, "1", "0.000"),
    ],
)
def test_ten_kilos_into_units(units, grams, expected):
    assert str(conversion(G, UN, 10000, units).quantity(Decimal(grams))) == expected


def test_a_document_line_never_vanishes():
    two = conversion(G, UN, 10000, 2)
    assert two.quantity_above_zero(Decimal(1)) == smallest_step(UN) == Decimal("0.001")
    assert smallest_step(G) == smallest_step(ML) == Decimal(1)


def test_grams_and_millilitres_are_whole_and_a_chain_is_the_direct_account():
    """Case 4."""
    oil = conversion(ML, G, 1000, 915)
    assert str(oil.quantity(Decimal(500))) == "458"  # 457.5, half up
    to_units, to_litres = conversion(G, UN, 10000, 30), conversion(UN, ML, 7, 5000)
    chained = to_units.then(to_litres)
    assert (chained.old_base, chained.new_base) == (G, ML)
    assert chained.ratio == Fraction(30, 10000) * Fraction(5000, 7)
    with pytest.raises(ValueError, match="follow"):
        to_litres.then(to_litres)


def test_long_chains_stay_exact():
    ratio, found = Fraction(1), None
    for step in range(12):
        link = conversion(G, ML, "9999999.9999", "3333333.3333") if step % 2 == 0 else conversion(ML, G, "7.0001", "13")
        ratio *= link.ratio
        found = link if found is None else found.then(link)
    assert found.ratio == ratio


def test_random_conversions_round_once():
    """Case 5: 10 thousand of them."""
    rng = random.Random(62)
    for _ in range(10_000):
        old_base, new_base = rng.sample([G, ML, UN], 2)
        old = Decimal(rng.randint(1, 1_000_000))
        new = Decimal(rng.randint(1, 1_000_000)) / (1000 if new_base == UN else 1)
        found = conversion(old_base, new_base, old, new)
        quantity = Decimal(rng.randint(0, 1_000_000))
        error = abs(Fraction(found.quantity(quantity)) - found.exact(quantity))
        assert error <= Fraction(smallest_step(new_base)) / 2
        # The whole balance closes with its value, to the cent
        value = Decimal(rng.randint(1, 10_000_000)) / 100
        assert found.quantity(old) == new
        assert abs(stock_value(new, unit_cost(value, new)) - value) <= Decimal("0.01")
        # And the cost of the new unit is the old one through the ratio
        cost = Decimal(rng.randint(1, 10**9)) / 10**8
        assert abs(Fraction(found.unit_cost(cost)) * found.ratio - Fraction(cost)) <= found.ratio / (2 * 10**8)


@pytest.mark.parametrize(("old", "new"), [("0", "1"), ("1", "0"), ("-1", "1")])
def test_a_conversion_needs_two_quantities(old, new):
    with pytest.raises(ValueError, match="above zero"):
        conversion(G, UN, old, new)


def test_the_lineage_reads_the_chain_from_any_of_its_items():
    first, second, third, other = (uuid.uuid4() for _ in range(4))
    lineage = ItemLineage(
        [
            ReplacementLink(second, third, conversion(UN, ML, 50, 5000)),
            ReplacementLink(first, second, conversion(G, UN, 10000, 50)),
        ]
    )
    assert [lineage.newest(each) for each in (first, second, third, other)] == [third, third, third, other]
    assert lineage.family(first) == lineage.family(third) == [third, second, first]
    assert lineage.family(other) == [other]
    assert lineage.older(third) == [second, first]
    assert lineage.conversion(first, third).quantity(Decimal(1000)) == Decimal(500)
    assert lineage.conversion(third, third) is None
    with pytest.raises(KeyError):
        lineage.conversion(third, first)
    assert not ItemLineage()
