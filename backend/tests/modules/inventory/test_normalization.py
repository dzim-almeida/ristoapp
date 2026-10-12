import pytest

from src.modules.inventory.normalization import clean_name, normalize_name


def test_clean_name_trims_and_collapses_inner_whitespace():
    """Inventory 01 · case 01."""
    assert clean_name("  Carnes\t  Bovinas ") == "Carnes Bovinas"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("  Laticínios  ", "laticinios"),
        ("HORTIFRÚTI", "hortifruti"),
        ("Muçarela", "mucarela"),
        ("Carnes\t  Bovinas", "carnes bovinas"),
    ],
)
def test_normalize_name_removes_accents_case_and_extra_spaces(raw, expected):
    """Inventory 01 · case 02."""
    assert normalize_name(raw) == expected


def test_normalize_name_matches_accented_and_unaccented_spellings():
    """Inventory 01 · case 03."""
    assert normalize_name("Ação") == normalize_name("ACAO") == "acao"


def test_clean_name_returns_non_strings_unchanged():
    """Inventory 01 · case 04: the type validation reports it afterwards."""
    assert clean_name(123) == 123
