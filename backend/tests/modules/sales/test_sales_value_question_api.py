"""The "Valor" question and the unread numbers on POST /sales/imports (Sales 30 §10, cases 13 to 23)."""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.sales.database import repository
from src.modules.sales.database.model import SaleColumnProfile
from tests.modules.sales.conftest import SALES_URL
from tests.modules.sales.test_sales_import_api import error, upload

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/imports"

# 42 sold and a "Valor" that is the total; a second product sold once
FILE = "codigo;nome;quantidade;Valor\n1;Pizza Grande;42;2058,00\n2;Agua;1;5,00\n3;Suco;2;R$ 10,00\n".encode()
COLUMNS = {"code_column": "codigo", "name_column": "nome", "quantity_column": "quantidade"}
PER_UNIT = COLUMNS | {"price_column": "Valor", "total_column": "", "value_confirmed": "true"}
AS_TOTAL = COLUMNS | {"price_column": "", "total_column": "Valor", "value_confirmed": "true"}


async def read(client, headers, data: bytes = FILE, **fields) -> dict:
    response = await upload(client, headers, data, "vendas.csv", **fields)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def profile_of(db_session, company) -> SaleColumnProfile | None:
    stmt = select(SaleColumnProfile).where(SaleColumnProfile.company_id == company.id)
    return await db_session.scalar(stmt.execution_options(populate_existing=True))


async def test_a_value_column_without_a_total_is_asked(client, as_admin, db_session, company_a):
    """Case 13."""
    data = await read(client, as_admin)

    assert data["value_question"] == {
        "column": "Valor",
        "code": "1",
        "name": "Pizza Grande",
        "quantity": "42.000",
        "value": "2058.00",
        "example_as_unit": "86436.00",
        "revenue_as_unit": "86461.00",
        "revenue_as_total": "2073.00",
    }
    assert [(row["unit_price"], row["total"], row["revenue"]) for row in data["rows"]] == [(None, None, None)] * 3
    assert data["total_revenue"] is None
    assert data["columns"]["value_confirmed"] is False
    assert (await profile_of(db_session, company_a)).value_confirmed is False


async def test_the_answer_per_unit_is_remembered(client, as_admin, db_session, company_a):
    """Case 14."""
    await read(client, as_admin)

    answered = await read(client, as_admin, **PER_UNIT)
    again = await read(client, as_admin)

    for data in (answered, again):
        assert data["value_question"] is None
        assert data["total_revenue"] == "86461.00"
        assert data["columns"]["value_confirmed"] is True
    assert again["columns"]["source"] == "profile"
    assert (await profile_of(db_session, company_a)).value_confirmed is True


async def test_the_answer_total_is_remembered(client, as_admin, db_session, company_a):
    """Case 15."""
    answered = await read(client, as_admin, **AS_TOTAL)
    again = await read(client, as_admin)

    for data in (answered, again):
        assert data["value_question"] is None
        assert data["total_revenue"] == "2073.00"
        assert (data["columns"]["price"], data["columns"]["total"]) == (None, "Valor")
    profile = await profile_of(db_session, company_a)
    assert (profile.price_column, profile.total_column, profile.value_confirmed) == (None, "Valor", True)


@pytest.mark.parametrize(
    "data",
    [
        b"codigo;nome;quantidade;valor;total\n1;A;3;10,00;30,00\n",
        "codigo;nome;quantidade;Preço unitário\n1;A;3;10,00\n".encode(),
        b"codigo;nome;quantidade;valor\n1;A;1;10,00\n2;B;1;5,00\n",
        b"codigo;nome;quantidade;valor\n1;A;3;\n",
    ],
    ids=["with-total", "unit-price-header", "all-quantities-one", "no-value-read"],
)
async def test_no_doubt_no_question(client, as_admin, data):
    """Case 16."""
    assert (await read(client, as_admin, data))["value_question"] is None


async def _old_profile(db_session, company, admin, **columns) -> None:
    values = {"code_column": "codigo", "name_column": "nome", "quantity_column": "quantidade", "price_column": "Valor"}
    db_session.add(SaleColumnProfile(company_id=company.id, created_by=admin.id, **(values | columns)))
    await db_session.flush()


async def test_an_old_profile_without_a_total_asks_once(client, as_admin, db_session, company_a, admin_a):
    """Case 17: a file without a total asks."""
    await _old_profile(db_session, company_a, admin_a[0])

    data = await read(client, as_admin)

    assert data["value_question"] is not None
    assert data["columns"]["source"] == "profile"


async def test_an_old_profile_takes_a_total_that_appears(client, as_admin, db_session, company_a, admin_a):
    """Case 17: a file with a total uses it, without asking."""
    await _old_profile(db_session, company_a, admin_a[0])

    data = await read(client, as_admin, b"codigo;nome;quantidade;Valor;Total\n1;A;3;10,00;30,00\n")

    assert data["value_question"] is None
    assert (data["columns"]["price"], data["columns"]["total"], data["total_revenue"]) == ("Valor", "Total", "30.00")


async def test_an_old_profile_keeps_a_price_header_the_detection_does_not_know(
    client, as_admin, db_session, company_a, admin_a
):
    """Sales 30 §6.4: detecting again never drops the chosen price column."""
    await _old_profile(db_session, company_a, admin_a[0], price_column="Praticado")

    data = await read(client, as_admin, b"codigo;nome;quantidade;Praticado\n1;A;3;10,00\n")

    assert (data["columns"]["price"], data["columns"]["total"], data["total_revenue"]) == ("Praticado", None, "30.00")


async def test_changing_only_the_name_column_keeps_asking(client, as_admin, db_session, company_a):
    """Case 18."""
    data = "codigo;nome;apelido;quantidade;Valor\n1;Pizza;Pz;3;10,00\n".encode()
    await read(client, as_admin, data)

    changed = await read(client, as_admin, data, name_column="apelido")

    assert changed["value_question"] is not None
    assert (await profile_of(db_session, company_a)).value_confirmed is False


async def test_changing_a_value_column_drops_the_saved_answer(client, as_admin, db_session, company_a):
    """Sales 30 §6.4: the answer holds for the columns it answered for."""
    data = b"codigo;nome;quantidade;Valor;vlr\n1;A;3;10,00;30,00\n"
    await read(client, as_admin, data, **(COLUMNS | {"price_column": "Valor", "value_confirmed": "true"}))

    changed = await read(client, as_admin, data, price_column="vlr")

    assert changed["value_question"] is not None
    assert (await profile_of(db_session, company_a)).value_confirmed is False


async def test_only_ambiguous_quantities_refuse_the_file(client, as_admin, db_session, company_a):
    """Case 19."""
    await read(client, as_admin, b"codigo;nome;quantidade\n1;A;2\n")

    response = await upload(client, as_admin, b"codigo;nome;quantidade;percentual\n1;A;1.200;x\n2;B;3.500;x\n", "v.csv")

    assert response.status_code == 422, response.text
    body = error(response)
    assert (body["code"], body["field"]) == ("IMPORT_NUMBERS_AMBIGUOUS", "file")
    assert body["message"] == (
        "As quantidades estão como texto e podem ser lidas de dois jeitos (“1.200” é 1200 ou 1,2). "
        "Salve a coluna de quantidade como número e envie de novo."
    )
    assert (await profile_of(db_session, company_a)).quantity_column == "quantidade"


async def test_the_answer_of_a_company_does_not_reach_another(
    client, as_admin, as_admin_b, db_session, company_a, company_b
):
    """Case 20."""
    await read(client, as_admin, **AS_TOTAL)

    data = await read(client, as_admin_b)

    assert data["value_question"] is not None
    profile_a = await profile_of(db_session, company_a)
    assert (profile_a.total_column, profile_a.value_confirmed) == ("Valor", True)
    assert (await profile_of(db_session, company_b)).value_confirmed is False


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin_answers(client, headers_of, db_session, company_a, role):
    """Case 21."""
    response = await upload(client, headers_of[role], FILE, "v.csv", **AS_TOTAL)

    assert response.status_code == 403
    assert await profile_of(db_session, company_a) is None


@pytest.fixture
def both_read_the_profile_first(monkeypatch):
    """The two requests read the profile before either writes it: a real race."""
    original = repository.get_column_profile

    async def slow(*args, **kwargs):
        profile = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return profile

    monkeypatch.setattr(repository, "get_column_profile", slow)


async def test_two_uploads_at_once_keep_one_profile(committed_sales_company, both_read_the_profile_first):
    """Case 22."""
    company = committed_sales_company

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        responses = await asyncio.wait_for(
            asyncio.gather(
                upload(http, company["admin"], FILE, "v.csv", **PER_UNIT),
                upload(http, company["admin"], FILE, "v.csv", **AS_TOTAL),
            ),
            timeout=30,
        )

    assert [response.status_code for response in responses] == [200, 200], [r.text for r in responses]
    async with company["factory"]() as session:
        stmt = select(SaleColumnProfile).where(SaleColumnProfile.company_id == company["company"].id)
        profiles = list(await session.scalars(stmt))
    assert len(profiles) == 1
    assert (profiles[0].price_column, profiles[0].total_column) in {("Valor", None), (None, "Valor")}


async def test_the_current_frontend_gets_the_same_fields(client, as_admin):
    """Case 23: without value_confirmed the answer is 200, with every field it already read."""
    data = await read(client, as_admin, value_confirmed="yes")

    assert data["value_question"] is not None  # anything but "true" is absent
    assert set(data) >= {"file", "columns", "rows", "skipped", "total_units", "total_revenue", "reversed_postings"}
    assert set(data["columns"]) >= {"headers", "code", "name", "quantity", "price", "total", "source"}
    assert data["total_units"] == "45.000"


async def test_an_ambiguous_quantity_padded_with_spaces_still_refuses_the_file(client, as_admin):
    """Sales 30 · §4: the quoted text keeps the number whole after the cut at 40 characters."""
    data = f"codigo;nome;quantidade\n1;A;R${' ' * 45}1.200\n".encode()

    response = await upload(client, as_admin, data, "v.csv")

    assert (response.status_code, error(response)["code"]) == (422, "IMPORT_NUMBERS_AMBIGUOUS"), response.text
    assert "“R$ 1.200” é 1200 ou 1,2" in error(response)["message"]
