"""Cancelling a whole posting (Sales 08 §10; Sales 20 §10, cases 09 to 13)."""

import asyncio
import hashlib
import logging

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import StockMovement
from src.modules.sales.database import repository
from tests.modules.sales.conftest import SALES_URL, committed_raw_item, file_body, manual_body, recipe_line, sold
from tests.modules.sales.test_sales_confirm_concurrency import _recipe

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"
REASON = "Arquivo do período errado"


def error(response) -> dict:
    return response.json()["error"]


async def confirm(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def reverse(client, headers, posting_id, **body):
    return client.post(f"{URL}/{posting_id}/reversal", json={"reason": REASON} | body, headers=headers)


@pytest.fixture
async def pizza_posting(client, as_admin, kitchen, link_recipe):
    await link_recipe("1577", kitchen["pizza"])
    return await confirm(client, as_admin, file_body(sold("001577", "PIZZA GRANDE", "10")))


async def test_cancel_the_posting(client, as_admin, db_session, pizza_posting):
    """Sales 20 · case 09."""
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    response = await reverse(client, as_admin, pizza_posting["id"])

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["reversal"]["reason"], data["reversal"]["reversed_by_name"]) == ("reversed", REASON, "Admin A")
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before


@pytest.mark.parametrize(
    "body", [{"password": "qualquer"}, {"reason": "x" * 9}, {"reason": "x" * 401}, {"reason": " " * 12}]
)
async def test_the_body(client, as_admin, pizza_posting, body):
    """Sales 20 · case 10: the password left the contract."""
    response = await reverse(client, as_admin, pizza_posting["id"], **body)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_a_repeated_cancellation(client, as_admin, pizza_posting):
    """Sales 20 · case 11."""
    await reverse(client, as_admin, pizza_posting["id"])

    response = await reverse(client, as_admin, pizza_posting["id"])

    assert (response.status_code, error(response)["code"]) == (409, "POSTING_ALREADY_REVERSED")


async def test_the_file_may_be_posted_again(client, as_admin, kitchen, link_recipe):
    """Case 28."""
    await link_recipe("1577", kitchen["pizza"])
    data = b"codigo,nome,quantidade\n001577,PIZZA GRANDE,1\n"
    sha = hashlib.sha256(data).hexdigest()
    body = file_body(sold("001577", "PIZZA GRANDE", "1"), sha=sha)
    posting = await confirm(client, as_admin, body)
    await reverse(client, as_admin, posting["id"])

    imported = await client.post(f"{SALES_URL}/imports", files={"file": ("vendas.csv", data, "text/csv")}, headers=as_admin)
    again = await client.post(URL, json=body, headers=as_admin)

    assert [n["code"] for n in imported.json()["data"]["reversed_postings"]] == [posting["code"]]
    assert again.status_code == 201, again.text


async def test_roles(client, as_stockist, as_cook, pizza_posting):
    """Sales 20 · case 12."""
    for headers in (as_stockist, as_cook):
        response = await reverse(client, headers, pizza_posting["id"])
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await reverse(client, {}, pizza_posting["id"])).status_code == 401


async def test_another_company_is_a_404(client, as_admin_b, pizza_posting):
    """Sales 20 · case 12."""
    response = await reverse(client, as_admin_b, pizza_posting["id"])

    assert (response.status_code, error(response)["code"]) == (404, "POSTING_NOT_FOUND")


async def test_the_shortfall_routes_are_gone(client, as_admin, kitchen):
    """Sales 20 · case 13."""
    responses = [
        await client.get(f"{SALES_URL}/shortfalls", headers=as_admin),
        await client.get(f"{SALES_URL}/shortfalls/summary", headers=as_admin),
        await client.post(f"{SALES_URL}/shortfalls/resolve", json={"item_id": str(kitchen["farinha"].id)}, headers=as_admin),
    ]

    assert [r.status_code for r in responses] == [404, 404, 404]


async def test_the_log_keeps_no_justification(client, as_admin, pizza_posting, caplog):
    """Case 35."""
    with caplog.at_level(logging.INFO, logger="src.modules.sales.services.reversing"):
        await reverse(client, as_admin, pizza_posting["id"])

    [record] = [r for r in caplog.records if r.getMessage() == "sales_posting_reversed"]
    assert record.posting_id == pizza_posting["id"]
    assert REASON not in repr(record.__dict__)


async def test_the_code_is_never_reused(client, as_admin, kitchen, pizza_posting):
    """Case 36."""
    await reverse(client, as_admin, pizza_posting["id"])

    again = await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1")))

    assert again["code"][-3:] == "002"


async def test_two_concurrent_cancellations(committed_sales_company, monkeypatch):
    """Sales 20 · case 11, under real concurrency: the posting is locked before its status is read."""
    original = repository.get_posting

    async def slow(*args, **kwargs):
        posting = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return posting

    company = committed_sales_company
    flour = await committed_raw_item(company, "Farinha")
    recipe = await _recipe(company, "Pizza", [(flour, 300)])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        posting = (await http.post(URL, json=manual_body(recipe_line(recipe, "10")), headers=company["admin"])).json()["data"]
        monkeypatch.setattr(repository, "get_posting", slow)
        responses = await asyncio.gather(
            *(http.post(f"{URL}/{posting['id']}/reversal", json={"reason": REASON}, headers=company["admin"]) for _ in range(2))
        )

    assert sorted(r.status_code for r in responses) == [200, 409], [r.text for r in responses]
