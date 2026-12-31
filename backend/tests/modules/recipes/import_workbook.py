"""Fills the generated import workbook from dictionaries (Tech-spec 26 §3): the tests use the real
template, so a change of its layout breaks them."""

import io
from collections.abc import Mapping, Sequence

from openpyxl import Workbook, load_workbook

from src.modules.recipes.services.import_layout import DISHES, FIRST_ROW, LINES, PRODUCTIONS, SHELF_LIVES, STEPS, Sheet
from src.modules.recipes.services.import_template import TemplateLists, build_template

Rows = Sequence[Mapping[str, object]]

_BLANK = build_template(TemplateLists(items=[], dish_categories=[], production_categories=[], modes=[]))


def blank_book() -> Workbook:
    return load_workbook(io.BytesIO(_BLANK))


def save(book: Workbook) -> bytes:
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def _put(book: Workbook, sheet: Sheet, rows: Rows) -> None:
    letters = {column.field: index for index, column in enumerate(sheet.columns, 1)}
    for line, row in enumerate(rows, FIRST_ROW):
        for name, value in row.items():
            book[sheet.title].cell(line, letters[name]).value = value


def fill(
    book: Workbook, *, productions: Rows = (), dishes: Rows = (), lines: Rows = (), shelf_lives: Rows = (), steps: Rows = ()
) -> Workbook:
    """Rows from line 5 on, in order. An empty dictionary leaves a blank line."""
    for sheet, rows in (
        (PRODUCTIONS, productions), (DISHES, dishes), (LINES, lines), (SHELF_LIVES, shelf_lives), (STEPS, steps),
    ):
        _put(book, sheet, rows)
    return book


def workbook(**rows: Rows) -> bytes:
    return save(fill(blank_book(), **rows))


def production(name: str = "Molho", **fields: object) -> dict[str, object]:
    return {"name": name, "category": "Bases", "control_unit": "kg", "yield_quantity": 8} | fields


def dish(name: str = "Lasanha", **fields: object) -> dict[str, object]:
    return {"name": name, "category": "Massas", "menu_price": 49.9, "markup": 3} | fields


def line(recipe: str, item: str, gross: object = 1, unit: str = "kg", **fields: object) -> dict[str, object]:
    return {"recipe": recipe, "item": item, "unit": unit, "gross": gross} | fields


def kept(recipe: str = "Molho", mode: str = "Refrigerado", value: object = 3, unit: object = "dias") -> dict[str, object]:
    return {"recipe": recipe, "mode": mode, "value": value, "unit": unit}
