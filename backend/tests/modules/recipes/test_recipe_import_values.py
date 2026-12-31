"""Numbers, units, names and the division of the import (Tech-spec 26 §6.3 and §6.4)."""

from decimal import Decimal

import pytest

from src.modules.inventory.public import ShelfLifeUnit, Unit
from src.modules.recipes.services.import_layout import DISHES, LINES
from src.modules.recipes.services.import_values import (
    CellError,
    parse_number,
    parse_period_unit,
    parse_unit,
    singular_key,
    split_line,
    split_money,
    text_of,
)

D = Decimal
GROSS, FACTOR, PRICE, COUNT = (
    LINES.column("gross"), LINES.column("correction_factor"), DISHES.column("menu_price"), DISHES.column("batch_dishes"),
)


def _message(cell, column) -> str:
    with pytest.raises(CellError) as raised:
        parse_number(cell, column)
    return raised.value.message


@pytest.mark.parametrize(
    ("typed", "value"),
    [
        ("12", 12), ("1,5", "1.5"), ("1.500,25", "1500.25"), ("1.234.567", 1234567), ("1.5", "1.5"),
        ("0.500", "0.5"), ("1500.5", "1500.5"), ("R$ 12,90", "12.9"), (" 1 200 ", 1200), ("010.500", "10.5"),
    ],
)
def test_numbers_typed_as_text(typed, value):
    """Tech-spec 26 · case 06."""
    assert parse_number(typed, PRICE) == D(value)


@pytest.mark.parametrize("typed", ["abc", "1,234.50", "8 kg", "1.500.25", "-", "2026-02-01T00:00:00"])
def test_texts_that_are_not_numbers(typed):
    """Case 06."""
    assert _message(typed, GROSS) == f"“{typed}” não é um número. Digite só o número."


def test_an_ambiguous_number_is_refused():
    """Case 07."""
    assert _message("1.500", GROSS) == (
        "“1.500” foi digitado como texto e pode ser 1500 ou 1,5. Digite o número outra vez."
    )
    assert parse_number(1500, GROSS) == 1500
    assert parse_number(1.5, GROSS) == D("1.5")


def test_a_numeric_cell_loses_the_binary_noise():
    """Case 08."""
    assert str(parse_number(0.1 + 0.2, GROSS)) == "0.300"


def test_rounding_comes_before_the_limit():
    """Case 09."""
    assert parse_number(10.005, PRICE) == D("10.01")
    assert _message(0.0004, GROSS) == "Digite um valor maior que zero."
    assert _message(-1, GROSS) == "Digite um valor maior que zero."
    assert _message(-1, DISHES.column("labor_cost")) == "Digite um valor de 0 a 9.999.999."
    assert _message(1e300, GROSS) == "Digite um valor de 0,001 a 999.999,999."
    assert _message(2.5, COUNT) == "Digite um número inteiro."
    assert parse_number(8.0, COUNT) == 8
    assert _message(0.9, FACTOR) == "Digite um valor de 1 a 99,99."
    assert parse_number(1.123456, FACTOR) == D("1.123456")
    assert parse_number(None, GROSS) is None


def test_units():
    """Case 10."""
    expected = {
        Unit.KG: ["kg", "KG", "quilo", "Quilos", "kilo", "kilos"],
        Unit.G: ["g", "gr", "grs", "grama", "Gramas"],
        Unit.L: ["L", "l", "lt", "litro", "litros"],
        Unit.ML: ["ml", "ML"],
        Unit.UN: ["un", "und", "unid", "unidade", "unidades"],
    }
    for unit, texts in expected.items():
        assert {parse_unit(text) for text in texts} == {unit}
    assert parse_unit("cx") is None
    assert [parse_period_unit(text) for text in ("h", "Hora", "horas")] == [ShelfLifeUnit.HOURS] * 3
    assert [parse_period_unit(text) for text in ("d", "dia", "Dias")] == [ShelfLifeUnit.DAYS] * 3
    assert parse_period_unit("semana") is None


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Massas", "Massa"), ("Prato Principal", "Pratos Principais"), ("Porções", "Porção"), ("Pães", "Pão"),
        ("Pastéis", "Pastel"), ("Lençóis", "Lençol"), ("Acompanhamentos Bons", "Acompanhamento Bom"),
        ("Sabores", "Sabor"), ("Bases, Molhos & Caldos", "Base, Molho & Caldo"),
    ],
)
def test_singular_and_plural_have_the_same_key(one, other):
    """Case 11."""
    assert singular_key(one) == singular_key(other)


def test_split_line_keeps_the_precision():
    """Case 12."""
    assert split_line(D("1.2"), D("1.2"), Unit.KG, 8) == (Unit.KG, D("0.150"), D("0.150"))
    assert split_line(D("0.05"), D("0.04"), Unit.KG, 8) == (Unit.G, D("6.250"), D("5.000"))
    assert split_line(D("0.05"), D("0.05"), Unit.L, 8) == (Unit.ML, D("6.250"), D("6.250"))
    assert split_line(D(1), D(1), Unit.UN, 3) == (Unit.UN, D("0.333"), D("0.333"))
    # In grams it would pass 999,999.999: stays in kg
    assert split_line(D(10000), D(10000), Unit.KG, 3) == (Unit.KG, D("3333.333"), D("3333.333"))
    assert split_line(D("0.001"), D("0.001"), Unit.UN, 9)[1] == 0


def test_split_line_edges():
    """Case 13."""
    for count in range(1, 40):
        _, gross, net = split_line(D("0.733"), D("0.7329999"), Unit.KG, count)
        assert net <= gross
    assert split_line(D("0.0504"), D("0.05"), Unit.KG, 1) == (Unit.KG, D("0.050"), D("0.050"))
    assert split_money(D("40.00"), 3) == D("13.33")


def test_text_of_a_number():
    assert [text_of(cell) for cell in (7.0, 7, 2.5, " x ", None)] == ["7", "7", "2.5", "x", ""]
