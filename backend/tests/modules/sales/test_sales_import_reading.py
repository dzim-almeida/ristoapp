"""Reading the cash register report, pure functions (Sales 02 §10, cases 01 to 17)."""

import io
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook

from src.core.errors import AppError
from src.modules.sales.services import importing, readers
from src.modules.sales.services.codes import normalize_product_code

ANEXOS = Path(__file__).resolve().parents[4] / ".agent" / "docs" / "sales" / "anexos"
CSV_SAMPLE = (ANEXOS / "amostra-curva-abc-2026-11-17.csv").read_bytes()
XLSX_SAMPLE = (ANEXOS / "amostra-curva-abc-2026-11-17.xlsx").read_bytes()


def xlsx_of(rows: list[list]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def _code(raised) -> str:
    return raised.value.code


def _parsed(data: bytes, extension: str):
    _, table = readers.read_rows(data, extension)
    columns = importing.detect_columns([str(cell or "") for cell in table[0]])
    return importing.parse_rows(table, columns)


def _cell(value) -> object:
    """The same cell, as text or Decimal, so the CSV and the .xlsx compare equal."""
    if value is None or value == "":
        return ""
    if isinstance(value, (int, float)):
        return Decimal(repr(value)).normalize()
    try:
        return Decimal(value).normalize()
    except ArithmeticError:
        return value


def test_the_csv_sample_has_169_rows():
    """Case 01."""
    file_format, table = readers.read_rows(CSV_SAMPLE, ".csv")

    assert (file_format, len(table)) == ("csv", 170)


def test_the_xlsx_sample_has_the_same_rows_as_the_csv():
    """Case 02."""
    file_format, table = readers.read_rows(XLSX_SAMPLE, ".xlsx")
    _, csv_table = readers.read_rows(CSV_SAMPLE, ".csv")

    assert (file_format, len(table)) == ("xlsx", 170)
    different = [
        (line, a, b)
        for line, (xlsx_row, csv_row) in enumerate(zip(table[1:], csv_table[1:]), start=2)
        for a, b in zip(xlsx_row, csv_row)
        if _cell(a) != _cell(b)
    ]
    assert different == []


@pytest.mark.parametrize(
    "data",
    ["codigo,nome,quantidade\r\n1,Açaí,2\r\n".encode("cp1252"), "codigo,nome,quantidade\r\n1,Açaí,2\r\n".encode("utf-8-sig")],
)
def test_cp1252_and_a_utf8_bom_are_read(data):
    """Case 03."""
    _, table = readers.read_rows(data, ".csv")

    assert table == [["codigo", "nome", "quantidade"], ["1", "Açaí", "2"]]


def test_a_semicolon_csv_with_decimal_comma():
    """Case 04."""
    rows, _ = _parsed("codigo;nome;quantidade\n1;Pizza;12,5\n".encode(), ".csv")

    assert rows[0].quantity == Decimal("12.500")


def test_the_sample_headers_are_detected():
    """Case 05."""
    _, table = readers.read_rows(CSV_SAMPLE, ".csv")

    columns = importing.detect_columns(table[0])

    assert (columns.code, columns.name, columns.quantity, columns.price, columns.total) == (
        "codigo",
        "nome",
        "quantidade",
        "valor",
        "total",
    )


def test_accented_and_short_headers_are_detected():
    """Case 06."""
    columns = importing.detect_columns(["Código", "Descrição", "Qtd", "Vlr Unit"])

    assert (columns.code, columns.name, columns.quantity, columns.price, columns.total) == (
        "Código",
        "Descrição",
        "Qtd",
        "Vlr Unit",
        None,
    )


@pytest.mark.parametrize(("code", "key"), [("001577", "1577"), (" 768 ", "768"), ("394o", "394O"), ("000", "0"), ("", "")])
def test_normalize_product_code(code, key):
    """Case 07."""
    assert normalize_product_code(code) == key


@pytest.mark.parametrize(
    ("value", "places", "expected"),
    [
        ("6.5", 3, Decimal("6.500")),
        ("6,5", 3, Decimal("6.500")),
        (6.5, 3, Decimal("6.500")),
        (3180.3199999999997, 3, Decimal("3180.320")),
        (3180.3199999999997, 2, Decimal("3180.32")),
        ("1.234,50", 3, importing.INVALID),
        ("abc", 3, importing.INVALID),
        ("", 3, None),
        (None, 3, None),
    ],
)
def test_numbers(value, places, expected):
    """Case 08."""
    assert importing.parse_number(value, places) == expected


def test_invalid_quantities_are_skipped():
    """Case 09."""
    rows, skipped = _parsed(b"codigo,nome,quantidade\n1,A,0\n2,B,-1\n3,C,x\n4,D,1\n", ".csv")

    assert [row.code for row in rows] == ["4"]
    assert [(row.line, row.reason) for row in skipped] == [(2, "INVALID_QUANTITY"), (3, "INVALID_QUANTITY"), (4, "INVALID_QUANTITY")]


def test_missing_code_and_name_are_skipped():
    """Case 09 (the other reasons)."""
    _, skipped = _parsed(b"codigo,nome,quantidade\n,A,1\n2,,1\n", ".csv")

    assert [row.reason for row in skipped] == ["MISSING_CODE", "MISSING_NAME"]


def test_revenue():
    """Case 10."""
    rows, _ = _parsed(b"codigo,nome,quantidade,valor,total\n1,A,2.5,10.00,\n2,B,2.5,10.00,30.00\n3,C,1,,\n", ".csv")

    assert [row.revenue for row in rows] == [Decimal("25.00"), Decimal("30.00"), None]


def test_the_sample_markers():
    """Case 11."""
    rows, skipped = _parsed(CSV_SAMPLE, ".csv")

    assert skipped == []
    assert sum(1 for row in rows if row.unit_price is None) == 17
    assert sum(1 for row in rows if row.unit_price == Decimal("0.01")) == 5
    assert sum(1 for row in rows if row.name.startswith("(") and row.name.endswith(")")) == 3


def test_the_sample_units():
    """Case 12."""
    rows, _ = _parsed(CSV_SAMPLE, ".csv")

    assert importing.total_units(rows) == Decimal("499.000")


@pytest.mark.parametrize("codes", [("001", "1"), ("ABC", "abc")])
def test_repeated_codes_refuse_the_file(codes):
    """Case 13."""
    rows, _ = _parsed(f"codigo,nome,quantidade\n{codes[0]},A,1\n{codes[1]},B,1\n".encode(), ".csv")

    with pytest.raises(AppError) as raised:
        importing.check_duplicates(rows)

    assert _code(raised) == "IMPORT_DUPLICATED_CODES"


def test_too_many_rows_in_csv_and_xlsx():
    """Case 14."""
    csv_data = ("codigo,nome,quantidade\n" + "".join(f"{n},P{n},1\n" for n in range(5001))).encode()
    xlsx_data = xlsx_of([["codigo", "nome", "quantidade"], *([n, f"P{n}", 1] for n in range(5001))])

    for data, extension in ((csv_data, ".csv"), (xlsx_data, ".xlsx")):
        with pytest.raises(AppError) as raised:
            readers.read_rows(data, extension)
        assert _code(raised) == "IMPORT_TOO_MANY_ROWS"


def test_an_xlsx_that_inflates_too_much_is_refused_before_opening(monkeypatch):
    """Case 15."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/zeros.bin", b"\0" * (51 * 1024 * 1024))

    def never(*args, **kwargs):
        raise AssertionError("openpyxl must not open it")

    monkeypatch.setattr(readers, "load_workbook", never)
    with pytest.raises(AppError) as raised:
        readers.read_rows(buffer.getvalue(), ".xlsx")

    assert _code(raised) == "IMPORT_FILE_TOO_LARGE"


def _zip_without_workbook() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("hello.txt", "hi")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("data", "extension"),
    [
        (b"%PDF-1.4\n...", ".csv"),
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 100, ".csv"),
        (b"%PDF-1.4\n...", ".xlsx"),
        (_zip_without_workbook(), ".xlsx"),
        (XLSX_SAMPLE[: len(XLSX_SAMPLE) // 2], ".xlsx"),
    ],
    # Short ids: the bytes as an id overflow PYTEST_CURRENT_TEST on Windows
    ids=["pdf-as-csv", "ole-as-csv", "pdf-as-xlsx", "zip-without-workbook", "truncated-xlsx"],
)
def test_contents_that_do_not_match_are_unsupported(data, extension):
    """Case 16."""
    with pytest.raises(AppError) as raised:
        readers.read_rows(data, extension)

    assert _code(raised) == "IMPORT_FILE_UNSUPPORTED"


@pytest.mark.parametrize("data", [b"codigo,nome,quantidade\n", b""])
def test_a_file_without_rows_is_empty(data):
    """Case 17: read_rows gives no data rows; the import refuses it."""
    _, table = readers.read_rows(data, ".csv")

    assert table[1:] == []
    with pytest.raises(AppError) as raised:
        importing.require_rows(table)
    assert _code(raised) == "IMPORT_EMPTY"
