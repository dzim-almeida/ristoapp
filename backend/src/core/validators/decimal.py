"""Decimals sent as fixed-point text (api-contract §3, Inventory 02 §6.1).

JSON numbers are refused: Pydantic reads them through float, and large values lose
precision (12345678901234567.123 becomes 12345678901234568). Messages are shown to
the end user (422 error.details), hence PT-BR.
"""

import re
from decimal import Decimal

_FIXED_POINT = re.compile(r"-?\d+(\.\d+)?")


def parse_decimal_text(value: object) -> Decimal:
    """Decimal from a fixed-point JSON string; JSON numbers are refused (float precision)."""
    if not isinstance(value, str):
        raise ValueError('Envie o número como texto, por exemplo "12.5".')
    text = value.strip()
    if not _FIXED_POINT.fullmatch(text):
        raise ValueError('Use apenas dígitos e ponto decimal, por exemplo "12.5".')
    return Decimal(text)
