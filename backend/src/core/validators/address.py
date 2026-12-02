# Brazilian address parts: zip code (CEP) with 8 digits and the 27 state codes (UF).
import re

_DIGITS = re.compile(r"\D")

BRAZIL_STATES = frozenset({
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
})


def normalize_zip_code(value: str) -> str:
    return _DIGITS.sub("", value)


def is_valid_zip_code(value: str) -> bool:
    """Expects normalized digits. Format check only, not the postal service list."""
    return len(value) == 8 and value != "00000000"
