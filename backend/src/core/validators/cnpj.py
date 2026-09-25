# CNPJ validation, numeric and alphanumeric (IN RFB 2.229/2024).
import re

_FORMAT = re.compile(r"^[0-9A-Z]{12}[0-9]{2}$")
_STRIP = re.compile(r"[.\-/\s]")
_W1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_W2 = (6, *_W1)


def normalize_cnpj(value: str) -> str:
    """Remove punctuation and spaces and convert to uppercase."""
    return _STRIP.sub("", value).upper()


def _dv(base: str, weights: tuple[int, ...]) -> str:
    # Each character is worth its ASCII code minus 48 ('0' -> 0, 'A' -> 17), which
    # keeps the classic result for numeric-only CNPJs.
    remainder = sum((ord(c) - 48) * w for c, w in zip(base, weights)) % 11
    return "0" if remainder < 2 else str(11 - remainder)


def is_valid_cnpj(value: str) -> bool:
    """Expects an already normalized value."""
    if not _FORMAT.fullmatch(value):
        return False
    if len(set(value)) == 1:  # 00000000000000, 11111111111111...
        return False
    first = _dv(value[:12], _W1)
    second = _dv(value[:12] + first, _W2)
    return value[12:] == first + second


def format_cnpj(value: str) -> str:
    """12ABC34501DE35 -> 12.ABC.345/01DE-35 (for display)."""
    return f"{value[:2]}.{value[2:5]}.{value[5:8]}/{value[8:12]}-{value[12:]}"
