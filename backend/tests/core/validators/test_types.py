import pytest
from pydantic import TypeAdapter, ValidationError

from src.core.validators import CNPJ, BRPhone, NormalizedEmail, Password, PersonName, TradeName


def validate(annotation, value):
    return TypeAdapter(annotation).validate_python(value)


def test_normalized_email_is_trimmed_and_lowercased():
    """Spec 03 · case 37."""
    assert validate(NormalizedEmail, " Carlos@X.com ") == "carlos@x.com"


def test_normalized_email_rejects_invalid_address():
    with pytest.raises(ValidationError):
        validate(NormalizedEmail, "not-an-email")


@pytest.mark.parametrize(
    "password",
    [
        "x" * 7,  # case 38: too short
        "x" * 129,  # case 39: too long
        " " * 8,  # case 40: only spaces
    ],
)
def test_password_policy_rejects_invalid_passwords(password):
    """Spec 03 · cases 38, 39, 40."""
    with pytest.raises(ValidationError):
        validate(Password, password)


def test_password_keeps_surrounding_spaces():
    """Spec 03 · case 41."""
    assert validate(Password, "  senha com espaços  ") == "  senha com espaços  "


@pytest.mark.parametrize("length", [8, 128])
def test_password_accepts_length_limits(length):
    assert validate(Password, "x" * length) == "x" * length


def test_person_name_is_trimmed():
    """Spec 03 · case 42."""
    assert validate(PersonName, "  Carlos  ") == "Carlos"


@pytest.mark.parametrize("annotation", [PersonName, TradeName])
def test_names_reject_values_longer_than_the_column(annotation):
    with pytest.raises(ValidationError):
        validate(annotation, "x" * 151)


def test_cnpj_type_normalizes_valid_value():
    assert validate(CNPJ, "12.abc.345/01de-35") == "12ABC34501DE35"


def test_cnpj_type_rejects_invalid_value_with_user_message():
    with pytest.raises(ValidationError, match="CNPJ inválido."):
        validate(CNPJ, "11.222.333/0001-82")


def test_phone_type_normalizes_valid_value():
    assert validate(BRPhone, "(11) 98765-4321") == "11987654321"


def test_phone_type_rejects_invalid_value_with_user_message():
    with pytest.raises(ValidationError, match="Telefone inválido"):
        validate(BRPhone, "98765-4321")
