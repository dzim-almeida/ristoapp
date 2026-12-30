"""The sheets of the import workbook as rows by field (Tech-spec 26 §6.2). The key of each column is
in the hidden line 3: the shown title and the position don't matter. Pure CPU, no database."""

from dataclasses import dataclass
from decimal import Decimal

from src.core.tabular import Cell, SheetRows, read_workbook
from src.modules.recipes import errors
from src.modules.recipes.services.import_layout import (
    FIRST_ROW,
    KEY_ROW,
    META_SHEET,
    SHEETS,
    TEMPLATE_ID,
    TEMPLATE_VERSION,
    Sheet,
)


@dataclass(frozen=True, slots=True)
class SheetRow:
    line: int  # of the spreadsheet
    values: dict[str, Cell]  # key without the sheet prefix ("gross"); a blank cell is None


def _blank_to_none(cell: Cell) -> Cell:
    if isinstance(cell, str):
        return cell.strip() or None
    return cell


def _check_meta(rows: SheetRows) -> None:
    meta = {str(cells[0]).strip(): cells[1] for _, cells in rows if len(cells) > 1 and cells[0] is not None}
    version = meta.get("version")
    if isinstance(version, (float, Decimal)) and version == int(version):
        version = int(version)
    if meta.get("template") != TEMPLATE_ID or str(version).strip() != str(TEMPLATE_VERSION):
        raise errors.import_template_invalid()


def _positions(sheet: Sheet, rows: SheetRows) -> dict[str, int]:
    keys = next((cells for line, cells in rows if line == KEY_ROW), [])
    positions: dict[str, int] = {}
    fields = {column.key: column.field for column in sheet.columns if column.kind != "auto"}
    for index, cell in enumerate(keys):
        field = fields.get(str(cell).strip())
        if field is None:  # calculated, or a column the person added
            continue
        if field in positions:
            raise errors.import_template_invalid()
        positions[field] = index
    if len(positions) != len(fields):
        raise errors.import_template_invalid()
    return positions


def read_import(data: bytes) -> dict[str, list[SheetRow]]:
    """The filled rows of each sheet, by its title. A line with only calculated cells doesn't count."""
    book = read_workbook(data, errors, [META_SHEET, *(sheet.title for sheet in SHEETS)])
    if len(book) != len(SHEETS) + 1:
        raise errors.import_template_invalid()
    _check_meta(book[META_SHEET])
    content: dict[str, list[SheetRow]] = {}
    for sheet in SHEETS:
        positions = _positions(sheet, book[sheet.title])
        rows: list[SheetRow] = []
        for line, cells in book[sheet.title]:
            if line < FIRST_ROW:
                continue
            values = {
                field: _blank_to_none(cells[index]) if index < len(cells) else None
                for field, index in positions.items()
            }
            if any(value is not None for value in values.values()):
                rows.append(SheetRow(line=line, values=values))
        content[sheet.title] = rows
    return content
