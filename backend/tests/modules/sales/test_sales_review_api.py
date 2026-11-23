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
from src.modules.sales.services import planning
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
    assert (farinha["unit"], farinha["requested"], farinha["posted"], farinha["shortfall"], farinha["reason"]) == (
        "kg", "7.200", "6.000", "1.200", "NO_STOCK",
    )  # fmt: skip
    assert (farinha["category"], farinha["min_stock"], farinha["unit_cost"]) == ("Secos", "5.000", "10.0000")
    queijo = by_name(data)["Queijo"]
    assert (queijo["shortfall"], queijo["reason"]) == ("0.000", None)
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


async def test_the_semi_prepared_lots(client, as_admin, kitchen, link_recipe):
    """Case 17."""
    await link_recipe("1", kitchen["pizza"])
    data = await preview(client, as_admin, file_body(sold("1", "PIZZA", "24")))
    molho = by_name(data)["Molho Base"]

    big = await preview(client, as_admin, manual_body(recipe_line(kitchen["half"], "87.5")))  # 3500 ml

    assert (molho["posted"], [lot["code"] for lot in molho["lots"]]) == ("1.920", ["OP-2026-080"])
    big_molho = by_name(big)["Molho Base"]
    assert (big_molho["shortfall"], big_molho["reason"]) == ("0.500", "ONLY_EXPIRED")


async def test_problems_first(client, as_admin, kitchen, make_recipe):
    """Cases 18, 19 and 33."""
    dish = await make_recipe("Prato", lines=[(kitchen["farinha"], 6500), (kitchen["queijo"], 6000), (kitchen["coca"], 1)])

    data = await preview(client, as_admin, manual_body(recipe_line(dish, "1")))

    assert [item["name"] for item in data["items"]] == ["Farinha", "Queijo", "Coca Lata"]
    assert (data["summary"]["items_with_shortfall"], data["summary"]["items_below_minimum"]) == (1, 2)
    assert by_name(data)["Queijo"]["below_minimum_after"] is True


@pytest.mark.parametrize(
    ("start", "end", "code"),
    [(5, 0, "PERIOD_INVALID"), (-100, 0, "PERIOD_TOO_LONG"), (0, 3, "PERIOD_INVALID")],
)
async def test_period_errors(client, as_admin, pizza_file, start, end, code):
    """Case 20."""
    today = datetime.now(UTC).date()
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
    today = datetime.now(UTC).date()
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


async def test_an_inactive_recipe_still_writes_off(client, as_admin, kitchen, pizza_file, db_session):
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

    assert (sal_out["posted"], sal_out["shortfall"], sal_out["unit_cost"], sal_out["total_value"]) == ("0.000", "0.020", None, "0.00")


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
