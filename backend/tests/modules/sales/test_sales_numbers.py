"""Numbers of the cash register report, pure functions (Sales 30 §10, cases 01 to 06)."""

from decimal import Decimal

import pytest

from src.modules.sales.services.numbers import DecimalMark, Unread, decimal_mark, read_number


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1200", Decimal("1200.000")),
        ("-3", Decimal("-3.000")),
        ("49,00", Decimal("49.000")),
        ("2.058,00", Decimal("2058.000")),
        ("1.234.567", Decimal("1234567.000")),
        ("6.5", Decimal("6.500")),
        ("3180.3199999999997", Decimal("3180.320")),
        ("0.500", Decimal("0.500")),
        ("1.200", Unread("1.200", ambiguous=True)),
        ("12.500", Unread("12.500", ambiguous=True)),
        ("1,234.50", Unread("1,234.50", ambiguous=False)),
        ("abc", Unread("abc", ambiguous=False)),
        ("R$", Unread("R$", ambiguous=False)),
        ("", None),
        ("   ", None),
        (None, None),
    ],
)
def test_each_format_without_evidence(text, expected):
    """Case 01."""
    assert read_number(text, 3, None) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [("R$ 49,00", "49.00"), ("R$2.058,00", "2058.00"), ("R$ 2.058,00", "2058.00"), ("R$\xa02.058,00", "2058.00")],
)
def test_the_currency_and_the_spaces_are_dropped(text, expected):
    """Case 02."""
    assert read_number(text, 2, None) == Decimal(expected)


@pytest.mark.parametrize(
    ("mark", "expected"),
    [
        (DecimalMark.COMMA, Decimal("1200.000")),
        (DecimalMark.POINT, Decimal("1.200")),
        (None, Unread("1.200", ambiguous=True)),
    ],
)
def test_an_ambiguous_number_follows_the_file(mark, expected):
    """Case 03."""
    assert read_number("1.200", 3, mark) == expected


@pytest.mark.parametrize(
    ("cells", "expected"),
    [
        (["1", "6.5"], DecimalMark.POINT),
        (["R$ 49,00", "3"], DecimalMark.COMMA),
        (["1.234.567"], DecimalMark.COMMA),
        (["6.5", "49,00"], None),
        (["1", "12", "abc", ""], None),
        (["1.200"], None),
        ([6.5, 49, None], None),  # only text cells are evidence
    ],
)
def test_the_decimal_mark_of_the_file(cells, expected):
    """Case 04."""
    assert decimal_mark(cells) == expected


def test_a_leading_zero_is_never_ambiguous_and_is_evidence_of_a_point():
    """Case 05."""
    assert read_number("0.500", 3, DecimalMark.COMMA) == Decimal("0.500")
    assert decimal_mark(["0.500"]) == DecimalMark.POINT


@pytest.mark.parametrize(
    ("value", "places", "expected"),
    [
        (1.2, 3, Decimal("1.200")),
        (3180.3199999999997, 3, Decimal("3180.320")),
        (3180.3199999999997, 2, Decimal("3180.32")),
        (5, 3, Decimal("5.000")),
        (True, 3, Unread("True", ambiguous=False)),
        (float("inf"), 3, Unread("inf", ambiguous=False)),
        (1e40, 2, Unread("1e+40", ambiguous=False)),
    ],
)
def test_excel_numbers(value, places, expected):
    """Case 06."""
    assert read_number(value, places, DecimalMark.COMMA) == expected
