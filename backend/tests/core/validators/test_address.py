from src.core.validators.address import BRAZIL_STATES, is_valid_zip_code, normalize_zip_code


def test_normalize_zip_code_removes_hyphen():
    """Auth 18 · case 1."""
    assert normalize_zip_code("63500-000") == "63500000"


def test_is_valid_zip_code_accepts_eight_digits():
    """Auth 18 · case 2."""
    assert is_valid_zip_code("63500000")


def test_is_valid_zip_code_rejects_short_and_all_zeros():
    """Auth 18 · case 3."""
    assert not is_valid_zip_code("6350000")
    assert not is_valid_zip_code("00000000")


def test_brazil_states_contains_valid_codes_only():
    """Auth 18 · case 4."""
    assert "SP" in BRAZIL_STATES
    assert "CE" in BRAZIL_STATES
    assert "XX" not in BRAZIL_STATES


def test_brazil_states_has_27_codes():
    """Auth 18 · case 5."""
    assert len(BRAZIL_STATES) == 27


def test_normalize_zip_code_removes_dots():
    """Auth 18 · case 6."""
    assert normalize_zip_code("63.500-000") == "63500000"
