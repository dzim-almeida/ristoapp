import pytest

from src.core.validators.cnpj import format_cnpj, is_valid_cnpj, normalize_cnpj


@pytest.mark.parametrize(
    ("raw", "normalized"),
    [
        ("11.222.333/0001-81", "11222333000181"),  # case 23: numeric
        ("12.ABC.345/01DE-35", "12ABC34501DE35"),  # case 24: alphanumeric (RFB example)
        ("12.abc.345/01de-35", "12ABC34501DE35"),  # case 25: lowercase
    ],
)
def test_valid_cnpj_is_normalized_and_accepted(raw, normalized):
    """Spec 03 · cases 23, 24, 25."""
    value = normalize_cnpj(raw)

    assert value == normalized
    assert is_valid_cnpj(value) is True


@pytest.mark.parametrize(
    "raw",
    [
        "11.222.333/0001-82",  # case 26: wrong check digit
        "00.000.000/0000-00",  # case 27: repeated digits
        "12ABC34501DEAB",  # case 28: letter in check digits
        "1122233300018",  # case 29: 13 characters
    ],
)
def test_invalid_cnpj_is_rejected(raw):
    """Spec 03 · cases 26, 27, 28, 29."""
    assert is_valid_cnpj(normalize_cnpj(raw)) is False


def test_format_cnpj_adds_punctuation():
    """Spec 03 · case 30."""
    assert format_cnpj("12ABC34501DE35") == "12.ABC.345/01DE-35"
