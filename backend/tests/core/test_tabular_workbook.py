"""read_workbook: named sheets with their real line numbers (Tech-spec 26 §6.1)."""

import io
import zipfile

import pytest
from openpyxl import Workbook

from src.core import tabular
from src.core.tabular import read_workbook


class _Errors:
    def import_too_many_rows(self) -> Exception:
        return ValueError("too_many_rows")

    def import_file_unsupported(self) -> Exception:
        return ValueError("unsupported")

    def import_file_too_large(self) -> Exception:
        return ValueError("too_large")


def _file(**sheets: dict[str, object]) -> bytes:
    book = Workbook()
    book.remove(book.active)
    for title, cells in sheets.items():
        page = book.create_sheet(title)
        for cell, value in cells.items():
            page[cell].value = value
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def test_rows_keep_their_real_number():
    """Tech-spec 26 · case 01."""
    data = _file(A={"A1": "x", "B4": 2.5, "A5": "   ", "A9": 7})

    assert read_workbook(data, _Errors(), ["A"]) == {"A": [(1, ["x"]), (4, [None, 2.5]), (9, [7])]}


def test_only_the_asked_sheets():
    """Case 02: a missing sheet stays out; one that wasn't asked isn't read nor counted."""
    data = _file(A={"A1": 1}, Notes={f"A{row}": row for row in range(1, 5100)})

    assert read_workbook(data, _Errors(), ["A", "Missing"]) == {"A": [(1, [1])]}


def test_the_limit_counts_every_asked_sheet():
    """Case 03."""
    half = {f"A{row}": row for row in range(1, 2501)}

    assert sum(len(rows) for rows in read_workbook(_file(A=half, B=half), _Errors(), ["A", "B"]).values()) == 5000
    with pytest.raises(ValueError, match="too_many_rows"):
        read_workbook(_file(A=half, B=half | {"A2501": 1}), _Errors(), ["A", "B"])


def test_files_that_cannot_be_read(monkeypatch):
    """Case 04."""
    broken = io.BytesIO()
    with zipfile.ZipFile(broken, "w") as archive:
        archive.writestr("a.txt", "nothing")
    for data in (b"%PDF-1.7", b"PK\x03\x04 broken", broken.getvalue(), b"a;b\n1;2"):
        with pytest.raises(ValueError, match="unsupported"):
            read_workbook(data, _Errors(), ["A"])
    monkeypatch.setattr(tabular, "IMPORT_MAX_UNCOMPRESSED_BYTES", 100)
    with pytest.raises(ValueError, match="too_large"):
        read_workbook(_file(A={"A1": 1}), _Errors(), ["A"])


def test_a_formula_without_a_saved_result_is_blank():
    """Case 05."""
    assert read_workbook(_file(A={"A1": "x", "B1": "=1+1"}), _Errors(), ["A"]) == {"A": [(1, ["x", None])]}
