"""CSV and .xlsx into raw rows for upload modules. Pure functions, no database; the first row is
the header. The file is read in memory and never stored (ADR-002)."""

import csv
import io
import zipfile
from datetime import date, datetime, time
from decimal import Decimal
from collections.abc import Callable
from typing import Literal, Protocol

from openpyxl import load_workbook

IMPORT_ENCODINGS = ("utf-8-sig", "cp1252")
IMPORT_MAX_ROWS = 5000
IMPORT_MAX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024


class FileErrors(Protocol):
    def import_too_many_rows(self) -> Exception: ...
    def import_file_unsupported(self) -> Exception: ...
    def import_file_too_large(self) -> Exception: ...


Cell = str | float | int | Decimal | None
Table = list[list[Cell]]

_ZIP_SIGNATURE = b"PK\x03\x04"
_NOT_CSV = (b"PK", b"%PDF", b"\xd0\xcf\x11\xe0")  # zip (.xlsx), PDF and the old .xls


def _is_empty(row: list[Cell]) -> bool:
    return all(cell is None or (isinstance(cell, str) and not cell.strip()) for cell in row)


def _check_rows(table: Table, errors: FileErrors) -> None:
    if len(table) - 1 > IMPORT_MAX_ROWS:
        raise errors.import_too_many_rows()


def _decode(data: bytes, errors: FileErrors) -> str:
    for encoding in IMPORT_ENCODINGS:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise errors.import_file_unsupported()


def _read_csv(data: bytes, errors: FileErrors) -> Table:
    if data.startswith(_NOT_CSV):
        raise errors.import_file_unsupported()
    text = _decode(data, errors)
    first = text.split("\n", 1)[0]
    delimiter = ";" if first.count(";") > first.count(",") else ","
    table: Table = []
    try:
        for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter):
            if _is_empty(row):
                continue
            table.append(list(row))
            if len(table) - 1 > IMPORT_MAX_ROWS:
                break
    except csv.Error:
        raise errors.import_file_unsupported() from None
    _check_rows(table, errors)
    return table


def _cell(value: object) -> Cell:
    """Numbers stay numbers (the parser reads them with repr); dates and the rest become text."""
    if value is None or isinstance(value, (str, int, float, Decimal)) and not isinstance(value, bool):
        return value  # type: ignore[return-value]
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    return str(value)


def _read_xlsx(data: bytes, errors: FileErrors, workbook_loader: Callable = load_workbook, *, all_sheets: bool = False) -> Table:
    if not data.startswith(_ZIP_SIGNATURE):
        raise errors.import_file_unsupported()
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            # The inflated size is checked before opening (a zip bomb never reaches openpyxl)
            if sum(info.file_size for info in archive.infolist()) > IMPORT_MAX_UNCOMPRESSED_BYTES:
                raise errors.import_file_too_large()
    except zipfile.BadZipFile:
        raise errors.import_file_unsupported() from None
    try:
        workbook = workbook_loader(io.BytesIO(data), read_only=True, data_only=True)
    except Exception:  # noqa: BLE001 - any failure to open the workbook is a file we cannot read
        raise errors.import_file_unsupported() from None
    table: Table = []
    populated_rows = 0
    try:
        sheets = workbook.worksheets if all_sheets else workbook.worksheets[:1]
        for sheet in sheets:
            start = len(table)
            if all_sheets and table and table[-1]:
                table.append([])
            for row in sheet.iter_rows(values_only=True, **({"max_col": min(sheet.max_column or 128, 128)} if all_sheets else {})):
                cells = [_cell(value) for value in row]
                if _is_empty(cells):
                    continue
                table.append(cells)
                populated_rows += 1
                if populated_rows - 1 > IMPORT_MAX_ROWS:
                    break
            if len(table) == start + 1 and not table[-1]:
                table.pop()
            if populated_rows - 1 > IMPORT_MAX_ROWS:
                break
    except Exception:  # noqa: BLE001 - a malformed sheet (bad XML, entity expansion refused)
        raise errors.import_file_unsupported() from None
    finally:
        workbook.close()
    if populated_rows - 1 > IMPORT_MAX_ROWS:
        raise errors.import_too_many_rows()
    return table


def read_rows(
    data: bytes, extension: str, errors: FileErrors, *, workbook_loader: Callable = load_workbook, all_sheets: bool = False
) -> tuple[Literal["csv", "xlsx"], Table]:
    """Read the table. With all_sheets, an empty row separates populated XLSX worksheets."""
    if extension == ".csv":
        return "csv", _read_csv(data, errors)
    if extension == ".xlsx":
        return "xlsx", _read_xlsx(data, errors, workbook_loader, all_sheets=all_sheets)
    raise errors.import_file_unsupported()
