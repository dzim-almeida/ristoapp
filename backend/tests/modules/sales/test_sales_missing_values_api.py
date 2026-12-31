"""Revenue of part of the products (Sales 31 §10, cases 01 to 20; decisions 234 to 238)."""

import asyncio
import uuid
from datetime import datetime

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.sales.database import repository
from src.modules.sales.database.model import SalePosting, SaleProductLink
from tests.modules.inventory.conftest import bearer, create_member
from tests.modules.sales.conftest import SALES_URL, committed_raw_item, file_body, manual_body, recipe_line, sold
from tests.modules.sales.test_sales_confirm_concurrency import _recipe

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"


def error(response) -> dict:
    return response.json()["error"]


@pytest.fixture
async def linked(kitchen, link_recipe, make_link):
    """Codes 1, 2, 4 and 5 are dishes; code 3 is ignored."""
    await link_recipe("1", kitchen["pizza"])
    await link_recipe("2", kitchen["half"])
    await link_recipe("4", kitchen["pizza"])
    await link_recipe("5", kitchen["half"])
    await make_link(key="3", code="3", name="RODIZIO")
    return kitchen


PIZZA = sold("1", "PIZZA", "2", "40.00")
BLANK = sold("2", "MEIA", "4.000", None)


def body(*rows: dict, confirmed: bool | None = None, sha: str = "a" * 64) -> dict:
    value = file_body(*(rows or (PIZZA, BLANK)), sha=sha)
    return value if confirmed is None else value | {"value_confirmed": confirmed}


def unread(row: dict) -> dict:
    return row | {"value_unread": True}


async def preview(client, headers, payload: dict) -> dict:
    response = await client.post(f"{URL}/preview", json=payload, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]["missing_value"]


async def confirm(client, headers, payload: dict) -> str:
    response = await client.post(URL, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


async def detail(client, headers, posting_id: str) -> dict:
    response = await client.get(f"{URL}/{posting_id}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def confirm_value(client, headers, posting_id):
    return client.post(f"{URL}/{posting_id}/value-confirmation", headers=headers)


async def mark_of(db_session, company, key: str) -> bool:
    stmt = select(SaleProductLink).where(SaleProductLink.company_id == company.id, SaleProductLink.product_key == key)
    return (await db_session.scalar(stmt.execution_options(populate_existing=True))).sold_without_value


async def test_the_preview_counts_the_products_without_value(client, as_admin, linked):
    """Case 01."""
    missing = await preview(client, as_admin, body())

    assert missing == {
        "count": 1,
        "accepted": 0,
        "products": [{"code": "2", "name": "MEIA", "quantity": "4.000", "unread": False}],
    }


async def test_the_unread_come_first_then_the_larger_quantity(client, as_admin, linked):
    """Case 01 (order of the list)."""
    rows = (PIZZA, sold("2", "B", "1", None), sold("4", "C", "9", None), unread(sold("5", "D", "1", None)))

    missing = await preview(client, as_admin, body(*rows))

    assert [(product["code"], product["unread"]) for product in missing["products"]] == [
        ("5", True), ("4", False), ("2", False),
    ]  # fmt: skip


async def test_the_list_stops_at_twenty(client, as_admin, linked, make_link):
    """§5.2: up to 20, the count is whole."""
    for code in range(100, 121):
        await make_link(key=str(code), code=str(code), name=f"P{code}")

    missing = await preview(client, as_admin, body(PIZZA, *(sold(str(c), f"P{c}", "1", None) for c in range(100, 121))))

    assert (missing["count"], len(missing["products"])) == (21, 20)


async def test_posting_without_confirming_leaves_it_pending(client, as_admin, linked, db_session, company_a):
    """Case 02."""
    posting = await detail(client, as_admin, await confirm(client, as_admin, body()))

    assert (posting["missing_value_products"], posting["value_pending"]) == (1, True)
    assert (posting["value_confirmed_at"], posting["value_confirmed_by_name"]) == (None, None)
    stored = await db_session.get(SalePosting, uuid.UUID(posting["id"]))
    assert str(stored.total_revenue) == "40.00"
    assert await mark_of(db_session, company_a, "2") is False


async def test_confirming_at_the_posting_records_who_and_when(client, as_admin, linked, db_session, company_a):
    """Case 03."""
    posting = await detail(client, as_admin, await confirm(client, as_admin, body(confirmed=True)))

    assert (posting["missing_value_products"], posting["value_pending"]) == (1, False)
    assert posting["value_confirmed_by_name"] == "Admin A"
    assert datetime.fromisoformat(posting["value_confirmed_at"]) == datetime.fromisoformat(posting["confirmed_at"])
    assert await mark_of(db_session, company_a, "2") is True
    assert await mark_of(db_session, company_a, "1") is False


async def test_a_product_accepted_before_asks_nothing(client, as_admin, linked):
    """Case 04."""
    await confirm(client, as_admin, body(confirmed=True))

    assert await preview(client, as_admin, body(sha="b" * 64)) == {"count": 0, "accepted": 1, "products": []}
    posting = await detail(client, as_admin, await confirm(client, as_admin, body(sha="b" * 64)))
    assert (posting["missing_value_products"], posting["value_pending"]) == (0, False)


async def test_an_unread_value_asks_even_when_accepted(client, as_admin, linked, db_session, company_a):
    """Case 05: and confirming it never marks an unread one."""
    await confirm(client, as_admin, body(confirmed=True))

    missing = await preview(client, as_admin, body(PIZZA, unread(BLANK), sha="b" * 64))

    assert (missing["count"], missing["accepted"], missing["products"][0]["unread"]) == (1, 0, True)


async def test_confirming_an_unread_value_does_not_mark_the_link(client, as_admin, linked, db_session, company_a):
    """§6.2."""
    await confirm(client, as_admin, body(PIZZA, unread(BLANK), confirmed=True))

    assert await mark_of(db_session, company_a, "2") is False


async def test_only_the_new_product_asks(client, as_admin, linked):
    """Case 06."""
    await confirm(client, as_admin, body(confirmed=True))

    missing = await preview(client, as_admin, body(PIZZA, BLANK, sold("4", "NOVO", "1", None), sha="b" * 64))

    assert (missing["count"], missing["accepted"]) == (1, 1)
    assert [product["code"] for product in missing["products"]] == ["4"]


async def test_zero_and_one_cent_are_values(client, as_admin, linked):
    """Case 07."""
    rows = (PIZZA, sold("2", "B", "1", "0.00"), sold("4", "C", "1", "0.01"))

    assert (await preview(client, as_admin, body(*rows)))["count"] == 0


async def test_an_ignored_product_without_value_counts(client, as_admin, linked, db_session, company_a):
    """Case 08: the revenue is the one of the whole report."""
    rows = (PIZZA, sold("3", "RODIZIO", "1", None))

    assert (await preview(client, as_admin, body(*rows)))["count"] == 1
    await confirm(client, as_admin, body(*rows, confirmed=True))
    assert await mark_of(db_session, company_a, "3") is True


@pytest.mark.parametrize("revenue", [None, "0.00"])
async def test_without_any_value_there_is_nothing_to_confirm(client, as_admin, linked, db_session, company_a, revenue):
    """Case 09: no value at all, or a sum of zero."""
    rows = (sold("1", "A", "1", revenue), sold("2", "B", "1", None))

    assert (await preview(client, as_admin, body(*rows)))["count"] == 0
    posting = await detail(client, as_admin, await confirm(client, as_admin, body(*rows, confirmed=True)))
    assert (posting["missing_value_products"], posting["value_pending"], posting["value_confirmed_at"]) == (0, False, None)
    stored = await db_session.get(SalePosting, uuid.UUID(posting["id"]))
    assert stored.total_revenue is None
    assert await mark_of(db_session, company_a, "2") is False


async def test_undoing_the_link_asks_again(client, as_admin, linked, db_session, company_a):
    """Case 10."""
    await confirm(client, as_admin, body(confirmed=True))
    link = await db_session.scalar(
        select(SaleProductLink).where(SaleProductLink.company_id == company_a.id, SaleProductLink.product_key == "2")
    )

    assert (await client.delete(f"{SALES_URL}/links/{link.id}", headers=as_admin)).status_code == 204
    payload = {"code": "2", "name": "MEIA", "target_kind": "recipe", "recipe_id": str(linked["half"].id)}
    assert (await client.post(f"{SALES_URL}/links", json=payload, headers=as_admin)).status_code == 200

    assert (await preview(client, as_admin, body(sha="b" * 64)))["count"] == 1


async def test_changing_the_recipe_keeps_the_mark(client, as_admin, linked, db_session, company_a):
    """Case 11."""
    await confirm(client, as_admin, body(confirmed=True))
    payload = {"code": "2", "name": "MEIA", "target_kind": "recipe", "recipe_id": str(linked["pizza"].id)}

    assert (await client.post(f"{SALES_URL}/links", json=payload, headers=as_admin)).status_code == 200

    assert await mark_of(db_session, company_a, "2") is True


async def test_the_manual_entry_has_nothing_to_confirm(client, as_admin, linked):
    """Case 12."""
    payload = manual_body(recipe_line(linked["pizza"], "1")) | {"value_confirmed": True}

    for url in (URL, f"{URL}/preview"):
        response = await client.post(url, json=payload, headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR"), response.text
    assert (await preview(client, as_admin, payload | {"value_confirmed": False}))["count"] == 0


async def test_confirming_later_keeps_the_first_author(client, as_admin, linked, db_session, company_a):
    """Case 13."""
    posting_id = await confirm(client, as_admin, body())
    other, _ = await create_member(db_session, company_a, name="Outra Admin", role="admin")

    first = await confirm_value(client, as_admin, posting_id)
    second = await confirm_value(client, bearer(other, company_a, "admin"), posting_id)

    assert (first.status_code, second.status_code) == (200, 200), (first.text, second.text)
    for response in (first, second):
        data = response.json()["data"]
        assert (data["value_pending"], data["value_confirmed_by_name"]) == (False, "Admin A")
    assert first.json()["data"]["value_confirmed_at"] == second.json()["data"]["value_confirmed_at"]
    assert await mark_of(db_session, company_a, "2") is False  # §6.4: the later confirmation marks no link


async def test_nothing_to_confirm_and_a_cancelled_posting(client, as_admin, linked):
    """Case 14."""
    complete = await confirm(client, as_admin, body(PIZZA, sha="b" * 64))
    cancelled = await confirm(client, as_admin, body(sha="c" * 64))
    reversal = {"reason": "Arquivo do período errado"}
    assert (await client.post(f"{URL}/{cancelled}/reversal", json=reversal, headers=as_admin)).status_code == 200

    unchanged = await confirm_value(client, as_admin, complete)
    refused = await confirm_value(client, as_admin, cancelled)

    assert unchanged.status_code == 200, unchanged.text
    assert (unchanged.json()["data"]["value_confirmed_at"], unchanged.json()["data"]["value_pending"]) == (None, False)
    assert (refused.status_code, error(refused)["code"]) == (409, "POSTING_ALREADY_REVERSED")


async def test_a_posting_of_another_company(client, as_admin, as_admin_b, linked):
    """Case 15."""
    posting_id = await confirm(client, as_admin, body())

    response = await confirm_value(client, as_admin_b, posting_id)
    unknown = await confirm_value(client, as_admin, uuid.uuid4())

    for refused in (response, unknown):
        assert (refused.status_code, error(refused)["code"]) == (404, "POSTING_NOT_FOUND")
    assert (await detail(client, as_admin, posting_id))["value_pending"] is True


async def test_the_acceptance_of_a_company_does_not_reach_another(
    client, as_admin, as_admin_b, linked, company_b, make_item, make_recipe, make_link, admin_b
):
    """Case 16."""
    await confirm(client, as_admin, body(confirmed=True))
    flour = await make_item(company_b, name="Farinha B")
    dish = await make_recipe("Prato B", lines=[(flour, 100)], company=company_b)
    for code in ("1", "2"):
        await make_link(
            company_b, key=code, code=code, created_by=admin_b[0].id, target_kind="recipe", recipe_id=dish.id
        )

    missing = await preview(client, as_admin_b, body(sha="b" * 64))

    assert (missing["count"], missing["accepted"]) == (1, 0)


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, linked, role):
    """Case 17."""
    posting_id = await confirm(client, headers_of["admin"], body())

    responses = [
        await client.post(f"{URL}/preview", json=body(sha="b" * 64), headers=headers_of[role]),
        await client.post(URL, json=body(sha="b" * 64), headers=headers_of[role]),
        await confirm_value(client, headers_of[role], posting_id),
    ]

    assert [response.status_code for response in responses] == [403, 403, 403]
    assert (await detail(client, headers_of["admin"], posting_id))["value_pending"] is True


@pytest.fixture
def slow_locked_read(monkeypatch):
    """Whoever reads the posting first keeps it for a while: the other request must wait."""
    original = repository.get_posting

    async def slow(*args, **kwargs):
        posting = await original(*args, **kwargs)
        await asyncio.sleep(0.3)
        return posting

    monkeypatch.setattr(repository, "get_posting", slow)


@pytest.mark.parametrize("first", ["reversal", "confirmation"])
async def test_confirming_and_cancelling_at_once(
    committed_sales_company, make_link_committed, slow_locked_read, first
):
    """Case 18: never a cancelled posting with a confirmation made after it."""
    company = committed_sales_company
    flour = await committed_raw_item(company, "Farinha")
    recipe = await _recipe(company, "Pizza", [(flour, 300)])
    await make_link_committed(company, "1", recipe)
    await make_link_committed(company, "2", recipe)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        posting_id = await confirm(http, company["admin"], body())
        calls = {
            "reversal": lambda: http.post(
                f"{URL}/{posting_id}/reversal", json={"reason": "Arquivo do período errado"}, headers=company["admin"]
            ),
            "confirmation": lambda: confirm_value(http, company["admin"], posting_id),
        }

        async def later():
            await asyncio.sleep(0.1)
            return await calls["confirmation" if first == "reversal" else "reversal"]()

        leader, follower = await asyncio.wait_for(asyncio.gather(calls[first](), later()), timeout=30)

    async with company["factory"]() as session:
        posting = await session.scalar(select(SalePosting).where(SalePosting.id == uuid.UUID(posting_id)))
    assert posting.status == "reversed"
    if first == "reversal":
        assert (leader.status_code, follower.status_code) == (200, 409), follower.text
        assert posting.value_confirmed_at is None
    else:
        assert (leader.status_code, follower.status_code) == (200, 200), follower.text
        assert posting.value_confirmed_at is not None and posting.value_confirmed_at <= posting.reversed_at


async def test_a_failure_after_the_marks_saves_nothing(client, as_admin, linked, db_session, company_a, monkeypatch):
    """Case 19."""
    original = repository.mark_sold_without_value

    async def marks_then_fails(*args, **kwargs):
        await original(*args, **kwargs)
        raise RuntimeError("boom")

    monkeypatch.setattr(repository, "mark_sold_without_value", marks_then_fails)

    with pytest.raises(RuntimeError, match="boom"):
        await client.post(URL, json=body(confirmed=True), headers=as_admin)

    assert await db_session.scalar(select(func.count()).select_from(SalePosting)) == 0
    assert await mark_of(db_session, company_a, "2") is False


async def test_the_list_and_the_detail_bring_the_revenue(client, as_admin, linked):
    """Case 20."""
    pending = await confirm(client, as_admin, body())
    manual = await confirm(client, as_admin, manual_body(recipe_line(linked["pizza"], "1")))

    rows = {row["id"]: row for row in (await client.get(URL, headers=as_admin)).json()["data"]}

    assert (rows[pending]["total_revenue"], rows[pending]["value_pending"]) == ("40.00", True)
    assert (rows[manual]["total_revenue"], rows[manual]["value_pending"]) == (None, False)
    assert (await detail(client, as_admin, manual))["missing_value_products"] == 0
