"""The total sold in the manual entry (Sales 25 §10; decision 219)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.sales.database.model import SalePosting
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, recipe_line, sold

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"


def error(response) -> dict:
    return response.json()["error"]


async def confirm(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def posting_count(db_session) -> int:
    return await db_session.scalar(select(func.count()).select_from(SalePosting))


async def stored_revenue(db_session, posting_id: str) -> tuple[Decimal | None, Decimal | None]:
    posting = await db_session.get(SalePosting, uuid.UUID(posting_id))
    return posting.total_revenue, posting.covered_revenue


@pytest.fixture
def pizza_body(kitchen):
    """A manual entry of one pizza; keyword arguments go to manual_body."""

    def build(**kwargs) -> dict:
        return manual_body(recipe_line(kitchen["pizza"], "10"), **kwargs)

    return build


async def test_the_total_is_stored_and_fully_covered(client, as_admin, db_session, pizza_body):
    """Sales 25 · case 01."""
    data = await confirm(client, as_admin, pizza_body(revenue="2800.00"))

    assert data["coverage"]["revenue"] == {"covered": "2800.00", "total": "2800.00", "percent": "100.0"}
    assert await stored_revenue(db_session, data["id"]) == (Decimal("2800.00"), Decimal("2800.00"))


async def test_the_preview_shows_the_same_coverage_and_writes_nothing(client, as_admin, db_session, pizza_body):
    """Sales 25 · case 02."""
    response = await client.post(f"{URL}/preview", json=pizza_body(revenue="2800.00"), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["coverage"]["revenue"] == {
        "covered": "2800.00", "total": "2800.00", "percent": "100.0",
    }  # fmt: skip
    assert await posting_count(db_session) == 0


@pytest.mark.parametrize("extra", [{}, {"revenue": None}], ids=["absent", "null"])
async def test_without_a_total_the_posting_has_no_revenue(client, as_admin, db_session, pizza_body, extra):
    """Sales 25 · case 03."""
    data = await confirm(client, as_admin, pizza_body() | extra)

    assert data["coverage"]["revenue"]["percent"] is None
    assert await stored_revenue(db_session, data["id"]) == (None, None)


async def test_a_file_refuses_a_total(client, as_admin, db_session, kitchen, link_recipe):
    """Sales 25 · case 04: the file already carries its values."""
    await link_recipe("1577", kitchen["pizza"])

    response = await client.post(
        URL, json=file_body(sold("001577", "PIZZA GRANDE", "10")) | {"revenue": "10.00"}, headers=as_admin
    )

    assert response.status_code == 422, response.text
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert await posting_count(db_session) == 0


@pytest.mark.parametrize("revenue", ["0", "-1.00", "10.001", "1000000000000.00", 2800])
async def test_an_invalid_total_is_refused(client, as_admin, db_session, pizza_body, revenue):
    """Sales 25 · case 05."""
    response = await client.post(URL, json=pizza_body() | {"revenue": revenue}, headers=as_admin)

    assert response.status_code == 422, response.text
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert [detail["field"] for detail in error(response)["details"]] == ["revenue"]
    assert await posting_count(db_session) == 0


@pytest.mark.parametrize("revenue", ["0.01", "999999999999.99"])
async def test_the_limits_of_the_total_are_accepted(client, as_admin, db_session, pizza_body, revenue):
    """Sales 25 · case 06."""
    data = await confirm(client, as_admin, pizza_body(revenue=revenue))

    assert await stored_revenue(db_session, data["id"]) == (Decimal(revenue), Decimal(revenue))


async def test_the_history_and_the_detail_show_the_coverage(client, as_admin, pizza_body):
    """Sales 25 · case 07: the total is not split among the products."""
    data = await confirm(client, as_admin, pizza_body(revenue="2800.00"))

    [row] = (await client.get(URL, headers=as_admin)).json()["data"]
    detail = (await client.get(f"{URL}/{data['id']}", headers=as_admin)).json()["data"]

    assert row["revenue_percent"] == "100.0"
    assert detail["coverage"]["revenue"]["total"] == "2800.00"
    assert [product["revenue"] for product in detail["products"]] == [None]


@pytest.mark.parametrize("role", ["stockist", "cook"])
@pytest.mark.parametrize("path", ["", "/preview"])
async def test_only_the_admin_sends_a_total(client, headers_of, db_session, pizza_body, role, path):
    """Sales 25 · case 08."""
    response = await client.post(f"{URL}{path}", json=pizza_body(revenue="2800.00"), headers=headers_of[role])

    assert response.status_code == 403, response.text
    assert error(response)["code"] == "FORBIDDEN_ROLE"
    assert await posting_count(db_session) == 0


async def test_another_company_never_reads_the_posting(client, as_admin, as_admin_b, pizza_body):
    """Sales 25 · case 09."""
    data = await confirm(client, as_admin, pizza_body(revenue="2800.00"))

    response = await client.get(f"{URL}/{data['id']}", headers=as_admin_b)
    listed = (await client.get(URL, headers=as_admin_b)).json()["data"]

    assert (response.status_code, error(response)["code"]) == (404, "POSTING_NOT_FOUND")
    assert listed == []


async def test_a_wrong_total_is_fixed_by_cancelling_and_posting_again(client, as_admin, db_session, pizza_body):
    """Sales 25 · case 10: a posting is never edited."""
    wrong = await confirm(client, as_admin, pizza_body(revenue="2800.00"))
    reversal = await client.post(
        f"{URL}/{wrong['id']}/reversal", json={"reason": "Valor digitado errado"}, headers=as_admin
    )
    assert reversal.status_code == 200, reversal.text

    right = await confirm(client, as_admin, pizza_body(revenue="3100.00"))

    rows = {row["id"]: row["status"] for row in (await client.get(URL, headers=as_admin)).json()["data"]}
    assert rows == {wrong["id"]: "reversed", right["id"]: "confirmed"}
    assert await stored_revenue(db_session, right["id"]) == (Decimal("3100.00"), Decimal("3100.00"))
