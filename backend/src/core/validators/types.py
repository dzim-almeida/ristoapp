# Pydantic types that normalize and validate in a single step, for the API schemas.
# Error messages are shown to the end user (422 error.details), hence PT-BR.
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, EmailStr, StringConstraints

from src.core.validators.address import BRAZIL_STATES, is_valid_zip_code, normalize_zip_code
from src.core.validators.cnpj import is_valid_cnpj, normalize_cnpj
from src.core.validators.decimal import parse_decimal_text
from src.core.validators.password import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH
from src.core.validators.phone import is_valid_phone, normalize_phone


def _cnpj(value: str) -> str:
    value = normalize_cnpj(value)
    if not is_valid_cnpj(value):
        raise ValueError("CNPJ inválido.")
    return value


def _phone(value: str) -> str:
    value = normalize_phone(value)
    if not is_valid_phone(value):
        raise ValueError("Telefone inválido. Informe DDD e número.")
    return value


def _password(value: str) -> str:
    # No strip(): leading and trailing spaces are part of the password
    if not value.strip():
        raise ValueError("A senha não pode ser composta só de espaços.")
    return value


def _zip_code(value: str) -> str:
    value = normalize_zip_code(value)
    if not is_valid_zip_code(value):
        raise ValueError("CEP inválido.")
    return value


def _state(value: str) -> str:
    value = value.strip().upper()
    if value not in BRAZIL_STATES:
        raise ValueError("UF inválida.")
    return value


def blank_to_none(value: object) -> object:
    """Empty or blank text of an optional form field means "no value" (e.g. no phone)."""
    return None if isinstance(value, str) and not value.strip() else value


def _email(value: str) -> str:
    # Lowercase matches the CHECK (email = lower(email)) of the users table
    return value.strip().lower()


CNPJ = Annotated[str, AfterValidator(_cnpj)]
BRPhone = Annotated[str, AfterValidator(_phone)]
Password = Annotated[
    str,
    StringConstraints(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH),
    AfterValidator(_password),
]
NormalizedEmail = Annotated[EmailStr, AfterValidator(_email)]
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=150)]
TradeName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
CorporateName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
ZipCode = Annotated[str, AfterValidator(_zip_code)]  # "63500-000" -> "63500000"
StateCode = Annotated[str, AfterValidator(_state)]  # "ce" -> "CE"
# Usage: Annotated[Decimal, DecimalText, Field(...)]. Runs before the Decimal validation,
# so decimal_places and the bounds of Field still apply.
DecimalText = BeforeValidator(parse_decimal_text)
