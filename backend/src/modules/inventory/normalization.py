"""Name normalization shared by categories and items (Inventory 01 §6.2)."""

import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")


def clean_name(value: object) -> object:
    """Trim and collapse inner whitespace: the name as stored and shown."""
    if not isinstance(value, str):
        return value  # let the type validation report it
    return _WHITESPACE.sub(" ", value).strip()


def normalize_name(value: str) -> str:
    """Key for uniqueness and search: no accents, case-folded, collapsed spaces."""
    decomposed = unicodedata.normalize("NFKD", str(clean_name(value)))
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return without_marks.casefold()
