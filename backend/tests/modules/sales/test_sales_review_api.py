"""POST /api/v1/sales/postings/preview (Sales 05 §10, cases 15 to 36)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, func, select

from src.modules.inventory.database.model import StockMovement
from src.modules.sales.database.model import (
    SaleColumnProfile,
    SalePosting,
    SalePostingCounter,
    SalePostingLine,
    SaleProductLink,
)
from src.modules.sales.services import clock, planning
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, recipe_line, resale_line, sold

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings/preview"


def error(response) -> dict:
    return response.json()["error"]


async def preview(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def by_name(data: dict) -> dict[str, dict]:
    return {item["name"]: item for item in data["items"]}


@pytest.fixture
async def pizza_file(kitchen, link_recipe):
    await link_recipe("1577", kitchen["pizza"])
    return file_body(sold("001577", "PIZZA GRANDE", "24", "960.00"))


async def test_the_review_of_24_pizzas(client, as_admin, kitchen, pizza_file):
    """Case 15."""
    data = await preview(client, as_admin, pizza_file)

    farinha = by_name(data)["Farinha"]
    assert (farinha["unit"], farinha["requested"], farinha["total_value"]) == ("kg", "7.200", "72.00")
    assert (farinha["category"], farinha["unit_cost"]) == ("Secos", "10.0000")
    total = sum(Decimal(item["total_value"]) for item in data["items"])
    assert Decimal(data["summary"]["consumption_value"]) == total
    assert data["period"]["days"] == 1


async def _counts(db_session) -> list[int]:
    return [
        await db_session.scalar(select(func.count()).select_from(model))
        for model in (StockMovement, SalePosting, SalePostingLine, SaleProductLink, SaleColumnProfile, SalePostingCounter)
    ]


async def test_nothing_is_written(client, as_admin, db_session, pizza_file):
    """Case 16."""
    before = await _counts(db_session)

    await preview(client, as_admin, pizza_file)

    assert await _counts(db_session) == before


async def test_items_by_name(client, as_admin, kitchen, make_recipe):
    """Case 18, as of Sales 20: no problem of stock to show first."""
    dish = await make_recipe("Prato", lines=[(kitchen["queijo"], 6000), (kitchen["farinha"], 6500), (kitchen["coca"], 1)])

    data = await preview(client, as_admin, manual_body(recipe_line(dish, "1")))

    assert [item["name"] for item in data["items"]] == ["Coca Lata", "Farinha", "Queijo"]
    assert data["summary"]["items"] == 3


@pytest.mark.parametrize(
    ("start", "end", "code"),
    [(5, 0, "PERIOD_INVALID"), (-100, 0, "PERIOD_TOO_LONG"), (0, 1, "PERIOD_INVALID")],
)
async def test_period_errors(client, as_admin, pizza_file, start, end, code):
    """Case 20."""
    today = clock.operational_today()
    body = pizza_file | {"period_start": (today + timedelta(days=start)).isoformat(), "period_end": (today + timedelta(days=end)).isoformat()}

    response = await client.post(URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, code)


def _file_posting(**columns) -> dict:
    return {"source": "file", "file_name": "vendas.csv", "file_size": 1234, "file_hash": "b" * 64, "uploaded_at": datetime.now(UTC)} | columns


async def test_a_file_already_posted(client, as_admin, pizza_file, make_posting):
    """Case 21."""
    await make_posting(**_file_posting())

    response = await client.post(URL, json=pizza_file, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "FILE_ALREADY_POSTED")


async def test_a_reversed_file_is_a_notice(client, as_admin, pizza_file, make_posting, admin_a):
    """Case 22."""
    posting = await make_posting(
        **_file_posting(status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado")
    )

    data = await preview(client, as_admin, pizza_file)

    assert [notice["posting_id"] for notice in data["reversed_postings"]] == [str(posting.id)]


async def test_overlaps(client, as_admin, pizza_file, make_posting, admin_a):
    """Case 23."""
    today = clock.operational_today()
    confirmed = await make_posting(period_start=today, period_end=today)
    await make_posting(
        period_start=today, period_end=today, status="reversed", reversed_at=datetime.now(UTC),
        reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado",
    )  # fmt: skip

    data = await preview(client, as_admin, pizza_file)

    assert [(o["posting_id"], o["created_by_name"]) for o in data["overlaps"]] == [(str(confirmed.id), "Admin A")]


async def test_the_manual_entry(client, as_admin, kitchen):
    """Case 24."""
    data = await preview(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "2"), resale_line(kitchen["coca"], "3")))

    assert (data["coverage"]["units"]["percent"], data["coverage"]["revenue"]["percent"]) == ("100.0", None)
    assert data["reversed_postings"] == []
    assert by_name(data)["Coca Lata"]["requested"] == "3.000"


async def test_the_preview_uses_the_shared_plan(client, as_admin, pizza_file, monkeypatch):
    """Case 25 (the preview side; the confirmation side is Sales 06 · case 25)."""
    calls = []
    original = planning.build_plan

    async def spy(*args, **kwargs):
        calls.append(1)
        return await original(*args, **kwargs)

    monkeypatch.setattr(planning, "build_plan", spy)

    await preview(client, as_admin, pizza_file)

    assert calls == [1]


async def test_unlinked_and_all_ignored(client, as_admin, kitchen, make_link):
    """Case 26."""
    await make_link(key="2", code="2", name="RODIZIO")

    unlinked = await client.post(URL, json=file_body(sold("9", "X", "1")), headers=as_admin)
    ignored = await client.post(URL, json=file_body(sold("2", "RODIZIO", "1")), headers=as_admin)

    assert (unlinked.status_code, error(unlinked)["code"]) == (409, "PRODUCT_NOT_LINKED")
    assert (ignored.status_code, error(ignored)["code"]) == (422, "NOTHING_TO_POST")


async def test_an_inactive_recipe_still_counts(client, as_admin, kitchen, pizza_file, db_session):
    """Case 27."""
    kitchen["pizza"].is_active = False
    await db_session.flush()

    data = await preview(client, as_admin, pizza_file)

    assert data["warnings"] == [{"code": "RECIPE_INACTIVE", "name": "Pizza Grande"}]
    assert by_name(data)["Farinha"]["requested"] == "7.200"


async def test_an_item_without_ledger_lines(client, as_admin, kitchen, make_item, make_recipe):
    """Case 28."""
    sal = await make_item(name="Sal")
    dish = await make_recipe("Prato", lines=[(sal, 10)])

    sal_out = by_name(await preview(client, as_admin, manual_body(recipe_line(dish, "2"))))["Sal"]

    assert (sal_out["requested"], sal_out["unit_cost"], sal_out["total_value"]) == ("0.020", None, "0.00")


async def test_roles(client, as_stockist, as_cook, pizza_file):
    """Case 29."""
    for headers in (as_stockist, as_cook):
        response = await client.post(URL, json=pizza_file, headers=headers)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.post(URL, json=pizza_file)).status_code == 401


async def test_another_company_s_targets(client, as_admin_b, kitchen, pizza_file):
    """Case 30."""
    manual = await client.post(URL, json=manual_body(recipe_line(kitchen["pizza"], "1")), headers=as_admin_b)
    item = await client.post(URL, json=manual_body(resale_line(kitchen["coca"], "1")), headers=as_admin_b)
    file = await client.post(URL, json=pizza_file, headers=as_admin_b)

    assert [(r.status_code, error(r)["code"]) for r in (manual, item)] == [(422, "LINK_TARGET_INVALID")] * 2
    assert (file.status_code, error(file)["code"]) == (409, "PRODUCT_NOT_LINKED")


@pytest.mark.parametrize(
    "body",
    [
        file_body(*(sold(str(n), f"P{n}", "1") for n in range(5001))),
        manual_body(*({"target_kind": "recipe", "recipe_id": "00000000-0000-0000-0000-000000000001", "quantity": "1"} for _ in range(201))),
        {**file_body(sold("1", "P", "1")), "file": {"name": "a.csv", "size": 0, "sha256": "b" * 64, "uploaded_at": datetime.now(UTC).isoformat()}},
        {**file_body(sold("1", "P", "1")), "file": {"name": "a.csv", "size": 1, "sha256": "abc", "uploaded_at": datetime.now(UTC).isoformat()}},
    ],
)
async def test_invalid_bodies(client, as_admin, body):
    """Case 31."""
    response = await client.post(URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_no_cache(client, as_admin, pizza_file):
    """Case 32."""
    response = await client.post(URL, json=pizza_file, headers=as_admin)

    assert response.headers["cache-control"] == "no-store"


async def test_fractional_dishes_in_a_file_and_by_hand(client, as_admin, kitchen, link_recipe):
    """Case 34."""
    await link_recipe("1", kitchen["pizza"])

    by_file = await preview(client, as_admin, file_body(sold("1", "PIZZA", "6.5")))
    by_hand = await preview(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "6.5")))

    assert by_name(by_file)["Farinha"]["requested"] == by_name(by_hand)["Farinha"]["requested"] == "1.950"


async def test_two_previews_are_equal(client, as_admin, pizza_file):
    """Case 35."""
    assert await preview(client, as_admin, pizza_file) == await preview(client, as_admin, pizza_file)


async def test_queries_do_not_grow_with_products(client, as_admin, kitchen, make_link, db_session):
    """Case 36: nothing is read per product."""
    for n in range(1, 170):
        await make_link(key=str(n), code=str(n), name=f"P{n}", target_kind="recipe", recipe_id=kitchen["pizza"].id)
    statements = []

    def count(*args):
        statements.append(1)

    engine = db_session.bind.sync_engine
    event.listen(engine, "before_cursor_execute", count)
    try:
        await preview(client, as_admin, file_body(*(sold(str(n), f"P{n}", "1") for n in range(1, 11))))
        few = len(statements)
        statements.clear()
        await preview(client, as_admin, file_body(*(sold(str(n), f"P{n}", "1") for n in range(1, 170))))
        many = len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", count)

    assert few > 0
    assert few == many


# --- the partial review of the one-page posting (Sales 35 §10) -------------------------------


async def partial(client, headers, body: dict, query: str = "partial=true"):
    return await client.post(f"{URL}?{query}", json=body, headers=headers)


@pytest.fixture
async def three_sold(kitchen, link_recipe, make_link):
    """A pizza and a placeholder already linked; a third product without a link."""
    await link_recipe("1577", kitchen["pizza"])
    await make_link(key="2", code="2", name="RODIZIO")
    return file_body(
        sold("001577", "PIZZA GRANDE", "10", "400.00"), sold("2", "RODIZIO", "1", "100.00"), sold("9", "COUVERT", "1", "500.00")
    )


async def test_partial_review_leaves_the_pending_out(client, as_admin, three_sold):
    """Case 01."""
    response = await partial(client, as_admin, three_sold)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["pending_products"] == 1
    assert (data["summary"]["products"], data["summary"]["posted_products"], data["summary"]["ignored_products"]) == (3, 1, 1)
    assert by_name(data)["Farinha"]["requested"] == "3.000"
    assert data["coverage"]["revenue"] == {"covered": "400.00", "total": "1000.00", "percent": "40.0"}
    assert data["coverage"]["units"]["total"] == "12.000"


async def test_partial_review_with_nothing_linked(client, as_admin, kitchen):
    """Case 02."""
    response = await partial(client, as_admin, file_body(sold("9", "X", "1")))

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["items"], data["pending_products"], data["summary"]["consumption_value"]) == ([], 1, "0.00")


async def test_everything_ignored_partial_and_full(client, as_admin, kitchen, make_link):
    """Case 03."""
    await make_link(key="2", code="2", name="RODIZIO")
    body = file_body(sold("2", "RODIZIO", "1"))

    loose = await partial(client, as_admin, body)
    strict = await client.post(URL, json=body, headers=as_admin)

    assert (loose.status_code, loose.json()["data"]["items"], loose.json()["data"]["pending_products"]) == (200, [], 0)
    assert (strict.status_code, error(strict)["code"]) == (422, "NOTHING_TO_POST")


async def test_partial_equals_full_when_everything_is_linked(client, as_admin, pizza_file):
    """Case 04."""
    full = await preview(client, as_admin, pizza_file)
    loose = (await partial(client, as_admin, pizza_file)).json()["data"]

    assert loose == full
    assert full["pending_products"] == 0


async def test_a_pending_product_without_value_is_asked(client, as_admin, kitchen, pizza_file):
    """Case 05."""
    body = file_body(sold("001577", "PIZZA GRANDE", "1", "40.00"), sold("9", "COUVERT", "3", None))

    data = (await partial(client, as_admin, body)).json()["data"]

    assert data["missing_value"]["count"] == 1
    assert data["missing_value"]["products"] == [{"code": "9", "name": "COUVERT", "quantity": "3", "unread": False}]


async def test_only_the_review_takes_a_partial(client, as_admin, db_session, three_sold):
    """Case 06."""
    strict = await client.post(URL, json=three_sold, headers=as_admin)
    posting = await client.post(f"{SALES_URL}/postings?partial=true", json=three_sold, headers=as_admin)

    assert [(r.status_code, error(r)["code"]) for r in (strict, posting)] == [(409, "PRODUCT_NOT_LINKED")] * 2
    assert await db_session.scalar(select(func.count()).select_from(SalePosting)) == 0


async def test_the_partial_parameter(client, as_admin, pizza_file):
    """Case 07."""
    invalid = await partial(client, as_admin, pizza_file, "partial=talvez")
    unknown = await partial(client, as_admin, pizza_file, "outro=1")

    assert (invalid.status_code, error(invalid)["code"]) == (422, "VALIDATION_ERROR")
    assert unknown.status_code == 200


async def test_a_link_of_another_company_is_pending(client, as_admin, make_link, company_b, admin_b, kitchen):
    """Case 08."""
    await make_link(company_b, created_by=admin_b[0].id, key="7", code="7", name="RODIZIO")

    data = (await partial(client, as_admin, file_body(sold("7", "RODIZIO", "1")))).json()["data"]

    assert data["pending_products"] == 1


async def test_partial_roles(client, as_stockist, as_cook, pizza_file):
    """Case 09."""
    for headers in (as_stockist, as_cook):
        response = await partial(client, headers, pizza_file)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_queries_do_not_grow_with_pending_products(client, as_admin, pizza_file, db_session):
    """Case 12."""
    statements = []

    def count(*args):
        statements.append(1)

    pending = [sold(str(n), f"P{n}", "1") for n in range(100, 150)]
    body = pizza_file | {"rows": pizza_file["rows"] + pending}
    engine = db_session.bind.sync_engine
    event.listen(engine, "before_cursor_execute", count)
    try:
        assert (await partial(client, as_admin, pizza_file)).status_code == 200
        few = len(statements)
        statements.clear()
        assert (await partial(client, as_admin, body)).status_code == 200
        many = len(statements)
    finally:
        event.remove(engine, "before_cursor_execute", count)

    assert few > 0
    assert few == many
