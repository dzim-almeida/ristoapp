"""POST /api/v1/sales/imports (Sales 02 §10, cases 18 to 33)."""

import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from src.modules.sales.constants import IMPORT_MAX_BYTES
from src.modules.sales.database.model import SaleColumnProfile
from tests.modules.sales.conftest import SALES_URL
from tests.modules.sales.test_sales_import_reading import CSV_SAMPLE, XLSX_SAMPLE, xlsx_of

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/imports"
CSV_NAME = "amostra-curva-abc-2026-11-17.csv"
XLSX_NAME = "amostra-curva-abc-2026-11-17.xlsx"
SAMPLE_HASH = hashlib.sha256(CSV_SAMPLE).hexdigest()


def upload(client, headers, data: bytes = CSV_SAMPLE, name: str = CSV_NAME, **fields):
    return client.post(URL, files={"file": (name, data, "application/octet-stream")}, data=fields, headers=headers)


def error(response) -> dict:
    return response.json()["error"]


async def _profiles(db_session, company) -> list[SaleColumnProfile]:
    return list(await db_session.scalars(select(SaleColumnProfile).where(SaleColumnProfile.company_id == company.id)))


async def test_the_csv_sample(client, as_admin):
    """Case 18."""
    response = await upload(client, as_admin)

    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    data = response.json()["data"]
    assert (data["file"]["sha256"], data["file"]["format"], data["file"]["name"]) == (SAMPLE_HASH, "csv", CSV_NAME)
    assert data["file"]["size"] == len(CSV_SAMPLE)
    assert datetime.now(UTC) - datetime.fromisoformat(data["file"]["uploaded_at"]) < timedelta(minutes=1)
    assert len(data["rows"]) == 169
    assert data["columns"]["source"] == "detected"
    assert data["rows"][0]["line"] == 2
    assert (data["total_units"], data["reversed_postings"], data["skipped"]) == ("499.000", [], [])
    # The register brings "valor" and "total": nothing to ask (Sales 30)
    assert (data["value_question"], data["columns"]["value_confirmed"], data["total_revenue"]) == (None, False, "9266.92")
    assert all(row["unread_value"] is None for row in data["rows"])
    keys = {row["code"]: row["key"] for row in data["rows"]}
    assert keys["394O"] == "394O"
    assert any(code.startswith("0") and keys[code] == code.lstrip("0") for code in keys)


async def test_the_xlsx_sample_gives_the_same_rows(client, as_admin):
    """Case 19."""
    from_csv = (await upload(client, as_admin)).json()["data"]
    response = await upload(client, as_admin, XLSX_SAMPLE, XLSX_NAME)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["file"]["format"] == "xlsx"
    assert data["rows"] == from_csv["rows"]
    assert (data["total_units"], data["total_revenue"]) == (from_csv["total_units"], from_csv["total_revenue"])


async def test_the_second_import_uses_the_profile(client, as_admin, db_session, company_a):
    """Case 20."""
    await upload(client, as_admin)
    response = await upload(client, as_admin)

    assert response.json()["data"]["columns"]["source"] == "profile"
    assert len(await _profiles(db_session, company_a)) == 1


async def test_form_columns_win_and_update_the_profile(client, as_admin, db_session, company_a):
    """Case 21."""
    response = await upload(client, as_admin, quantity_column="percentual")

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["columns"]["source"], data["columns"]["quantity"]) == ("form", "percentual")
    [profile] = await _profiles(db_session, company_a)
    assert profile.quantity_column == "percentual"


async def test_an_unknown_form_column(client, as_admin, db_session, company_a):
    """Case 22."""
    await upload(client, as_admin)

    response = await upload(client, as_admin, code_column="nao_existe")

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("IMPORT_COLUMNS_NOT_FOUND", "code_column")
    [profile] = await _profiles(db_session, company_a)
    assert profile.code_column == "codigo"


async def test_a_file_without_the_columns(client, as_admin):
    """Case 23."""
    response = await upload(client, as_admin, b"a,b,c\n1,2,3\n", "x.csv")

    assert response.status_code == 422
    body = error(response)
    assert body["code"] == "IMPORT_COLUMNS_NOT_FOUND"
    assert body["message"] == "Não encontramos as colunas de código, nome e quantidade. Gere o relatório agrupado por Produto/Serviço."
    assert [(detail["field"], detail["message"]) for detail in body["details"]] == [("headers", "a"), ("headers", "b"), ("headers", "c")]


@pytest.mark.parametrize(
    ("header", "row", "message", "detected"),
    [
        (
            "codigo;nome;qtde_x;valor", "1;Pizza;2;10,00",
            "Não encontramos a coluna de quantidade.", {"code_column": "codigo", "name_column": "nome", "price_column": "valor"},
        ),
        (
            "cod_x;nome;qtde_x;total", "1;Pizza;2;10,00",
            "Não encontramos as colunas de código e quantidade.", {"name_column": "nome", "total_column": "total"},
        ),
    ],
)
async def test_the_missing_columns_and_the_recognized_ones(client, as_admin, header, row, message, detected):
    """Sales 35 · case 10."""
    response = await upload(client, as_admin, f"{header}\n{row}\n".encode(), "x.csv")

    body = error(response)
    assert body["message"] == f"{message} Gere o relatório agrupado por Produto/Serviço."
    found = {d["field"]: d["message"] for d in body["details"] if d["field"].startswith("detected.")}
    assert found == {f"detected.{key}": value for key, value in detected.items()}
    assert [d["message"] for d in body["details"] if d["field"] == "headers"] == header.split(";")


def _multipart(data: bytes, name: str = "big.csv") -> tuple[bytes, str]:
    boundary = "ristoapp-boundary"
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
        "Content-Type: text/csv\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


@pytest.mark.parametrize("size", [IMPORT_MAX_BYTES + 1, IMPORT_MAX_BYTES * 2])
async def test_a_file_above_5_mb(client, as_admin, size):
    """Case 24: with Content-Length and chunked; the larger body stops at the ceiling."""
    data = b"codigo,nome,quantidade\n" + b"x" * size
    body, content_type = _multipart(data)

    async def chunks():
        for start in range(0, len(body), 64 * 1024):
            yield body[start : start + 64 * 1024]

    plain = await client.post(URL, content=body, headers=as_admin | {"Content-Type": content_type})
    chunked = await client.post(URL, content=chunks(), headers=as_admin | {"Content-Type": content_type})

    for response in (plain, chunked):
        assert response.status_code == 422, response.text
        assert error(response)["code"] == "IMPORT_FILE_TOO_LARGE"


async def test_too_many_rows(client, as_admin):
    """Case 25."""
    data = ("codigo,nome,quantidade\n" + "".join(f"{n},P{n},1\n" for n in range(5001))).encode()

    response = await upload(client, as_admin, data, "big.csv")

    assert (response.status_code, error(response)["code"]) == (422, "IMPORT_TOO_MANY_ROWS")


async def test_unsupported_bodies(client, as_admin):
    """Case 26."""
    responses = [
        await upload(client, as_admin, b"%PDF-1.4 ...", "relatorio.pdf"),
        await upload(client, as_admin, b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 100, "relatorio.xls"),
        await upload(client, as_admin, b"codigo,nome,quantidade\n1,A,1\n", "relatorio.txt"),
        await client.post(URL, json={"file": "x"}, headers=as_admin),
        await client.post(URL, data={"code_column": "codigo"}, files={"other": ("a.csv", b"x")}, headers=as_admin),
    ]

    for response in responses:
        assert (response.status_code, error(response)["code"]) == (422, "IMPORT_FILE_UNSUPPORTED"), response.text


async def test_repeated_codes(client, as_admin):
    """Case 27."""
    response = await upload(client, as_admin, b"codigo,nome,quantidade\n001,A,1\n1,B,2\n", "x.csv")

    assert response.status_code == 422
    body = error(response)
    assert body["code"] == "IMPORT_DUPLICATED_CODES"
    assert [detail["message"] for detail in body["details"]] == ["1"]


async def test_a_file_already_posted(client, as_admin, make_posting):
    """Case 28."""
    posting = await make_posting(
        source="file", file_name=CSV_NAME, file_size=len(CSV_SAMPLE), file_hash=SAMPLE_HASH,
        uploaded_at=datetime.now(UTC), code_year=2026, code_number=4,
        confirmed_at=datetime(2026, 11, 15, 15, tzinfo=UTC),
    )  # fmt: skip

    response = await upload(client, as_admin)

    assert response.status_code == 409
    body = error(response)
    assert (body["code"], body["message"]) == ("FILE_ALREADY_POSTED", "Este arquivo já foi lançado em 15/11/2026 (VD-2026-004).")
    assert body["details"][0]["field"] == str(posting.id)


async def test_a_reversed_file_is_a_notice(client, as_admin, make_posting, admin_a):
    """Case 29."""
    posting = await make_posting(
        source="file", file_name=CSV_NAME, file_size=len(CSV_SAMPLE), file_hash=SAMPLE_HASH,
        uploaded_at=datetime.now(UTC), code_year=2026, code_number=4, status="reversed",
        reversed_at=datetime(2026, 11, 16, 12, tzinfo=UTC), reversed_by=admin_a[0].id,
        reversed_by_name="Admin A", reversal_reason="Arquivo do período errado",
    )  # fmt: skip

    response = await upload(client, as_admin)

    assert response.status_code == 200, response.text
    [notice] = response.json()["data"]["reversed_postings"]
    assert (notice["posting_id"], notice["code"]) == (str(posting.id), "VD-2026-004")
    assert notice["reversed_at"].startswith("2026-11-16")


async def test_roles(client, as_stockist, as_cook):
    """Case 30."""
    for headers in (as_stockist, as_cook):
        response = await upload(client, headers)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await upload(client, {})).status_code == 401


async def test_another_company_s_posting_does_not_block(client, as_admin, make_posting, company_b, admin_b):
    """Case 31."""
    await make_posting(
        company_b, created_by=admin_b[0].id, source="file", file_name=CSV_NAME, file_size=10,
        file_hash=SAMPLE_HASH, uploaded_at=datetime.now(UTC),
    )  # fmt: skip

    response = await upload(client, as_admin)

    assert response.status_code == 200, response.text


async def test_the_profile_is_per_company(client, as_admin, as_admin_b):
    """Case 32."""
    await upload(client, as_admin, quantity_column="percentual")

    response = await upload(client, as_admin_b)

    assert response.json()["data"]["columns"]["source"] == "detected"


async def test_a_refused_file_keeps_the_profile(client, as_admin, db_session, company_a):
    """Case 33."""
    await upload(client, as_admin)

    refused = await upload(client, as_admin, b"codigo,nome,qtd\n001,A,1\n1,B,2\n", "x.csv")

    assert error(refused)["code"] == "IMPORT_DUPLICATED_CODES"
    [profile] = await _profiles(db_session, company_a)
    assert profile.quantity_column == "quantidade"
    assert await db_session.scalar(select(func.count()).select_from(SaleColumnProfile)) == 1


async def test_a_generated_xlsx_with_text_and_numbers(client, as_admin):
    """Case 19 complement: an .xlsx saved by openpyxl (codes as numbers and as text)."""
    data = xlsx_of([["Código", "Descrição", "Qtd"], [1577, "Pizza", 2], ["001578", "Suco", 1.5]])

    response = await upload(client, as_admin, data, "vendas.xlsx")

    assert response.status_code == 200, response.text
    rows = response.json()["data"]["rows"]
    assert [(row["code"], row["key"], row["quantity"]) for row in rows] == [("1577", "1577", "2.000"), ("001578", "1578", "1.500")]


async def test_the_body_above_the_ceiling_is_not_read_to_the_end():
    """Case 24 (criterion): the stream stops at the first chunk past the ceiling."""
    from src.core.errors import AppError
    from src.modules.sales.router import _bounded

    consumed = 0

    async def body():
        nonlocal consumed
        for _ in range(100):
            consumed += 1
            yield b"x" * 1024

    with pytest.raises(AppError) as raised:
        async for _ in _bounded(body(), 10 * 1024):
            pass

    assert raised.value.code == "IMPORT_FILE_TOO_LARGE"
    assert consumed == 11
