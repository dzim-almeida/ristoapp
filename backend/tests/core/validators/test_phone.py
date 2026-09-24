import pytest

from src.core.validators.phone import is_valid_phone, normalize_phone


@pytest.mark.parametrize(
    ("raw", "normalized"),
    [
        ("(11) 98765-4321", "11987654321"),  # case 31: mobile
        ("(85) 3412-5678", "8534125678"),  # case 32: landline
        ("+55 85 98765-4321", "85987654321"),  # case 33: country code
    ],
)
def test_valid_phone_is_normalized_and_accepted(raw, normalized):
    """Spec 03 · cases 31, 32, 33."""
    value = normalize_phone(raw)

    assert value == normalized
    assert is_valid_phone(value) is True


@pytest.mark.parametrize(
    "raw",
    [
        "(11) 88765-4321",  # case 34: 9 digits not starting with 9
        "(01) 98765-4321",  # case 35: area code with zero
        "98765-4321",  # case 36: no area code
    ],
)
def test_invalid_phone_is_rejected(raw):
    """Spec 03 · cases 34, 35, 36."""
    assert is_valid_phone(normalize_phone(raw)) is False
