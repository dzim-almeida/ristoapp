"""One number of the cash register report and the decimal mark of the file (Sales 30 §6.1;
decisions 229 and 230): pure functions.

The rules are the ones of the recipes import, plus the evidence of the file: an ambiguous text
("1.200") is read only when another cell shows which mark is the decimal one.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from enum import StrEnum

_INTEGER = re.compile(r"-?\d+")
_COMMA = re.compile(r"-?(\d+|\d{1,3}(\.\d{3})+),\d+")
_AMBIGUOUS = re.compile(r"-?[1-9]\d{0,2}\.\d{3}")
_THOUSANDS = re.compile(r"-?\d{1,3}(\.\d{3}){2,}")
_POINT = re.compile(r"-?\d+\.\d+")


class DecimalMark(StrEnum):
    COMMA = ","
    POINT = "."


@dataclass(frozen=True, slots=True)
class Unread:
    """A filled cell that could not be read; `ambiguous` = it could be two numbers."""

    text: str
    ambiguous: bool


def _bare(text: str) -> str:
    """Without "R$" and without spaces, the non-breaking one included."""
    return re.sub(r"\s", "", text.replace("R$", ""))


def decimal_mark(cells: Iterable[object]) -> DecimalMark | None:
    """What the text cells of the quantity and value columns say about the decimal mark. None without evidence,
    or with evidence of both."""
    found: set[DecimalMark] = set()
    for cell in cells:
        if not isinstance(cell, str):
            continue
        typed = _bare(cell)
        if _INTEGER.fullmatch(typed):
            continue
        if _COMMA.fullmatch(typed):
            found.add(DecimalMark.COMMA)
        elif _AMBIGUOUS.fullmatch(typed):
            continue
        elif _THOUSANDS.fullmatch(typed):
            found.add(DecimalMark.COMMA)
        elif _POINT.fullmatch(typed):
            found.add(DecimalMark.POINT)
    return found.pop() if len(found) == 1 else None


def _number_in_text(text: str, mark: DecimalMark | None) -> Decimal | Unread:
    typed = _bare(text)
    if _INTEGER.fullmatch(typed):
        return Decimal(typed)
    if _COMMA.fullmatch(typed):
        return Decimal(typed.replace(".", "").replace(",", "."))
    if _AMBIGUOUS.fullmatch(typed):
        if mark is None:
            return Unread(text.strip(), ambiguous=True)
        return Decimal(typed.replace(".", "") if mark is DecimalMark.COMMA else typed)
    if _THOUSANDS.fullmatch(typed):
        return Decimal(typed.replace(".", ""))
    if _POINT.fullmatch(typed):
        return Decimal(typed)
    return Unread(text.strip(), ambiguous=False)


def read_number(value: object, places: int, mark: DecimalMark | None) -> Decimal | Unread | None:
    """A number of the file, half up to `places`. None = blank. Text loses "R$" and spaces first.
    Excel numbers go through repr."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if isinstance(value, bool):
        return Unread(str(value), ambiguous=False)
    if isinstance(value, (int, float, Decimal)):
        number: Decimal | Unread = Decimal(repr(value)) if isinstance(value, float) else Decimal(value)
    else:
        number = _number_in_text(str(value), mark)
    if isinstance(number, Unread):
        return number
    try:
        if number.is_finite():
            return number.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    except InvalidOperation:  # too large to hold `places` decimals
        pass
    return Unread(str(value).strip(), ambiguous=False)
