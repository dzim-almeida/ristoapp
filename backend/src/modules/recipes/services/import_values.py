"""Numbers, units, names and the division of the import (Tech-spec 26 §6.3 and §6.4): pure functions.

A cell that can't be read raises CellError with the message for the person, in PT-BR."""

import re
from decimal import Decimal

from src.core.tabular import Cell
from src.modules.inventory.public import ShelfLifeUnit, Unit, normalize_name
from src.modules.recipes.constants import MONEY_PLACES, QUANTITY_PLACES
from src.modules.recipes.costing import round_half_up
from src.modules.recipes.services.import_layout import Column

QUANTITY_MAX = Decimal("999999.999")
_ROUND = {2: MONEY_PLACES, 3: QUANTITY_PLACES}
_HUGE = Decimal(10) ** 15  # far above every limit: refused by the limit, not worth rounding

UNITS: dict[str, Unit] = {
    **dict.fromkeys(("kg", "quilo", "quilos", "kilo", "kilos"), Unit.KG),
    **dict.fromkeys(("g", "gr", "grs", "grama", "gramas"), Unit.G),
    **dict.fromkeys(("l", "lt", "litro", "litros"), Unit.L),
    "ml": Unit.ML,
    **dict.fromkeys(("un", "und", "unid", "unidade", "unidades"), Unit.UN),
}
PERIOD_UNITS: dict[str, ShelfLifeUnit] = {
    **dict.fromkeys(("h", "hora", "horas"), ShelfLifeUnit.HOURS),
    **dict.fromkeys(("d", "dia", "dias"), ShelfLifeUnit.DAYS),
}

_INTEGER = re.compile(r"-?\d+")
_COMMA = re.compile(r"-?(\d+|\d{1,3}(\.\d{3})+),\d+")
_AMBIGUOUS = re.compile(r"-?[1-9]\d{0,2}\.\d{3}")
_THOUSANDS = re.compile(r"-?\d{1,3}(\.\d{3}){2,}")
_POINT = re.compile(r"-?\d+\.\d+")


class CellError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def unit_label(unit: Unit) -> str:
    """"L" for liters, as in the list of units of the sheet."""
    return "L" if unit is Unit.L else unit.value


def format_number(value: Decimal, *, thousands: bool = True) -> str:
    """PT-BR, without trailing zeros: 1500 -> "1.500", 1.50 -> "1,5"."""
    whole, _, fraction = f"{value:f}".partition(".")
    fraction = fraction.rstrip("0")
    if thousands:
        whole = f"{int(whole):,}".replace(",", ".")
    return whole + (f",{fraction}" if fraction else "")


def text_of(cell: Cell) -> str:
    """The cell as typed; a number without decimals has none in the text (7.0 -> "7")."""
    if cell is None:
        return ""
    if isinstance(cell, str):
        return cell.strip()
    value = _exact(cell)
    return f"{value:f}" if value != value.to_integral_value() else f"{value.to_integral_value():f}"


def _exact(cell: float | int | Decimal) -> Decimal:
    return cell if isinstance(cell, Decimal) else Decimal(format(cell, ".15g"))


def _number_in_text(text: str) -> Decimal:
    typed = re.sub(r"\s", "", text.replace("R$", ""))
    if _INTEGER.fullmatch(typed):
        return Decimal(typed)
    if _COMMA.fullmatch(typed):
        return Decimal(typed.replace(".", "").replace(",", "."))
    if _AMBIGUOUS.fullmatch(typed):
        whole = format_number(Decimal(typed.replace(".", "")), thousands=False)
        raise CellError(
            f"“{text}” foi digitado como texto e pode ser {whole} ou {format_number(Decimal(typed))}. "
            "Digite o número outra vez."
        )
    if _THOUSANDS.fullmatch(typed):
        return Decimal(typed.replace(".", ""))
    if _POINT.fullmatch(typed):
        return Decimal(typed)
    raise CellError(f"“{text}” não é um número. Digite só o número.")


def parse_number(cell: Cell, column: Column) -> Decimal | None:
    """The number of a cell, rounded and within the limits of its column; None when blank. A typed
    correction factor isn't rounded: the net quantity is (Tech-spec 26 §6.3)."""
    if cell is None:
        return None
    value = _number_in_text(cell) if isinstance(cell, str) else _exact(cell)
    if column.places == 0:
        if value != value.to_integral_value():
            raise CellError("Digite um número inteiro.")
        value = value.to_integral_value()
    elif column.field != "correction_factor" and abs(value) < _HUGE:
        value = round_half_up(value, _ROUND[column.places])
    assert column.minimum is not None and column.maximum is not None  # every number column has both
    if value <= 0 < column.minimum:
        raise CellError("Digite um valor maior que zero.")
    if not column.minimum <= value <= column.maximum:
        raise out_of_range(column.minimum, column.maximum)
    return value


def out_of_range(minimum: Decimal, maximum: Decimal) -> CellError:
    return CellError(f"Digite um valor de {format_number(minimum)} a {format_number(maximum)}.")


def parse_unit(cell: Cell) -> Unit | None:
    return UNITS.get(normalize_name(text_of(cell)))


def parse_period_unit(cell: Cell) -> ShelfLifeUnit | None:
    return PERIOD_UNITS.get(normalize_name(text_of(cell)))


# The first rule that fits, on words of more than 3 letters
_PLURALS = (("oes", "ao"), ("aes", "ao"), ("ais", "al"), ("eis", "el"), ("ois", "ol"), ("ns", "m"), ("res", "r"), ("zes", "z"), ("s", ""))


def _singular(match: re.Match[str]) -> str:
    word = match[0]
    if len(word) > 3:
        for plural, singular in _PLURALS:
            if word.endswith(plural):
                return word[: -len(plural)] + singular
    return word


def singular_key(name: str) -> str:
    """Key that makes "Massas" and "Massa" the same (import decision 31)."""
    return re.sub(r"\w+", _singular, normalize_name(name))


_SMALLER = {Unit.KG: Unit.G, Unit.L: Unit.ML}


def split_line(gross: Decimal, net: Decimal, unit: Unit, count: int) -> tuple[Unit, Decimal, Decimal]:
    """Quantities of one dish, 3 places. In kg or L, a division that would lose precision goes to g or ml."""
    if count > 1:
        smaller = _SMALLER.get(unit)
        exact = gross / count == round_half_up(gross / count, QUANTITY_PLACES)
        if smaller is not None and not exact and gross * 1000 / count <= QUANTITY_MAX:
            unit, gross, net = smaller, gross * 1000, net * 1000
        gross, net = gross / count, net / count
    return unit, round_half_up(gross, QUANTITY_PLACES), round_half_up(net, QUANTITY_PLACES)


def split_money(value: Decimal, count: int) -> Decimal:
    return round_half_up(value / count, MONEY_PLACES)
