# Brazilian phone numbers, stored as digits only: area code (2) + number (8 or 9).
import re

_DIGITS = re.compile(r"\D")


def normalize_phone(value: str) -> str:
    digits = _DIGITS.sub("", value)
    if len(digits) in (12, 13) and digits.startswith("55"):  # +55 informed
        digits = digits[2:]
    return digits


def is_valid_phone(value: str) -> bool:
    """Expects an already normalized value."""
    if len(value) not in (10, 11):
        return False
    ddd, number = value[:2], value[2:]
    # Format check, not the official Anatel list: valid area codes have no zero
    if "0" in ddd:
        return False
    if len(number) == 9:
        return number[0] == "9"  # mobile
    return number[0] in "2345"  # landline
