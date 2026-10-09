from decimal import Decimal
from typing import Annotated

import pytest
from pydantic import BaseModel, Field, ValidationError

from src.core.validators import DecimalText
from src.core.validators.decimal import parse_decimal_text


@pytest.mark.parametrize(
    ("raw", "expected"), [("12.500", Decimal("12.500")), (" 3 ", Decimal("3")), ("-1.5", Decimal("-1.5"))]
)
def test_parse_decimal_text_accepts_fixed_point_strings(raw, expected):
    """Inventory 02 · case 01."""
    result = parse_decimal_text(raw)

    assert result == expected
    assert str(result) == str(expected)


@pytest.mark.parametrize("raw", [12.5, 12])
def test_parse_decimal_text_refuses_json_numbers(raw):
    """Inventory 02 · case 02."""
    with pytest.raises(ValueError, match="como texto"):
        parse_decimal_text(raw)


@pytest.mark.parametrize("raw", ["1e3", "1,5", "1.2.3", "", "NaN"])
def test_parse_decimal_text_refuses_other_formats(raw):
    """Inventory 02 · case 03."""
    with pytest.raises(ValueError):
        parse_decimal_text(raw)


def test_decimal_text_keeps_the_field_constraints():
    """Inventory 02 · case 04."""

    class Model(BaseModel):
        value: Annotated[Decimal, DecimalText, Field(decimal_places=3)]

    with pytest.raises(ValidationError) as exc_info:
        Model(value="1.2345")

    assert exc_info.value.errors()[0]["type"] == "decimal_max_places"
