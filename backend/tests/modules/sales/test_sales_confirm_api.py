"""POST /api/v1/sales/postings (Sales 06 §10; Sales 20 §10, cases 01 to 08): nothing enters the stock."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.model import StockMovement
from src.modules.recipes.database.model import RecipeItem
from src.modules.sales.database.model import SalePosting, SalePostingCounter, SalePostingLine, SalePostingProduct
from src.modules.sales.services import clock, confirming, planning
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, recipe_line, resale_line, sold

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"
PERIOD = {"start": date(2026, 11, 10), "end": date(2026, 11, 16)}


def error(response) -> dict:
    return response.json()["error"]


async def confirm(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def by_name(data: dict) -> dict[str, dict]:
    return {item["name"]: item for item in data["items"]}


async def counts(db_session) -> list:
    return [
        await db_session.scalar(select(func.count()).select_from(model))
        for model in (SalePosting, SalePostingProduct, SalePostingLine)
    ] + [
        await db_session.scalar(select(func.count()).select_from(StockMovement)),
        await db_session.scalar(select(func.coalesce(func.sum(SalePostingCounter.last_number), 0))),
    ]


@pytest.fixture
async def pizza_linked(kitchen, link_recipe):
    await link_recipe("1577", kitchen["pizza"])
    return kitchen


async def test_confirm_ten_pizzas(client, as_admin, db_session, pizza_linked):
    """Sales 20 · case 01: an item with balance, one without and one with an expired lot."""
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA GRANDE", "30", "400.00"), **PERIOD))

    year = clock.operational_today().year
    assert (data["code"], data["status"]) == (f"VD-{year}-001", "confirmed")
    assert {name: item["requested"] for name, item in by_name(data).items()} == {
        "Farinha": "9.000", "Queijo": "6.000", "Molho Base": "2.400",
    }  # fmt: skip
    assert Decimal(data["consumption_value"]) == sum(Decimal(item["total_value"]) for item in data["items"])
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before


async def test_products_and_lines_are_stored(client, as_admin, db_session, pizza_linked):
    """Case 02."""
    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA GRANDE", "10")))

    [product] = list(await db_session.scalars(select(SalePostingProduct)))
    assert (product.product_code, product.product_key, product.recipe_code, product.recipe_name) == (
        "001577", "1577", data["products"][0]["recipe_code"], "Pizza Grande",
    )  # fmt: skip
    lines = {line.item_name: (line.requested, line.total_value) for line in await db_session.scalars(select(SalePostingLine))}
    assert lines == {
        "Farinha": (Decimal(3000), Decimal("30.00")),
        "Queijo": (Decimal(2000), Decimal("60.00")),
        "Molho Base": (Decimal(800), Decimal("8.00")),
    }


async def test_file_and_instrumentation(client, as_admin, db_session, pizza_linked, admin_a):
    """Case 03."""
    body = file_body(sold("001577", "PIZZA GRANDE", "10"))
    before = datetime.now(UTC)

    data = await confirm(client, as_admin, body)

    posting = await db_session.get(SalePosting, uuid.UUID(data["id"]))
    assert (posting.file_name, posting.file_size, posting.file_hash) == ("vendas.csv", 1234, body["file"]["sha256"])
    assert posting.uploaded_at == datetime.fromisoformat(body["file"]["uploaded_at"])
    assert posting.confirmed_at >= before
    assert posting.created_by_name == admin_a[0].name


async def test_the_recipe_of_the_confirmation_day_holds(client, as_admin, db_session, pizza_linked):
    """Sales 20 · case 03 (write-off decision 60)."""
    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA GRANDE", "10")))
    await db_session.execute(
        update(RecipeItem)
        .where(RecipeItem.recipe_id == pizza_linked["pizza"].id, RecipeItem.inventory_item_id == pizza_linked["farinha"].id)
        .values(gross_base=Decimal(900))
    )

    again = (await client.get(f"{URL}/{data['id']}", headers=as_admin)).json()["data"]

    assert by_name(again)["Farinha"]["requested"] == "3.000"


async def test_an_item_without_cost(client, as_admin, make_item, make_recipe):
    """Sales 20 · case 05."""
    sal = await make_item(name="Sal")
    dish = await make_recipe("Prato", lines=[(sal, 300)])
    body = manual_body(recipe_line(dish, "1"))

    preview = (await client.post(f"{URL}/preview", json=body, headers=as_admin)).json()["data"]
    data = await confirm(client, as_admin, body)

    assert (preview["items"][0]["unit_cost"], preview["items"][0]["total_value"]) == (None, "0.00")
    assert (by_name(data)["Sal"]["requested"], by_name(data)["Sal"]["total_value"]) == ("0.300", "0.00")


async def test_an_item_that_rounds_to_zero_has_no_line(client, as_admin, db_session, kitchen, make_recipe, make_item):
    """Sales 20 · case 06."""
    spice = await make_item(name="Açafrão")
    dish = await make_recipe("Prato", lines=[(spice, "0.4"), (kitchen["farinha"], 100)])

    data = await confirm(client, as_admin, manual_body(recipe_line(dish, "1")))

    assert [item["name"] for item in data["items"]] == ["Farinha"]


async def test_the_manual_entry(client, as_admin, db_session, kitchen):
    """Case 07; Sales 20 · case 04."""
    data = await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1"), resale_line(kitchen["coca"], "3")))

    assert (data["source"], data["file"], [p["code"] for p in data["products"]]) == ("manual", None, [None, None])
    coca = by_name(data)["Coca Lata"]
    assert (coca["requested"], coca["is_resale"], coca["total_value"]) == ("3.000", True, "12.00")


STOCK_KEYS = {
    "posted", "shortfall", "resolved", "min_stock", "balance_after", "reason", "balance_now", "level_now", "below_minimum",
    "shortfalls_pending", "items_with_shortfall", "items_below_minimum", "below_minimum_after", "level_after", "lots",
    "open_shortfall_items", "open_shortfall_postings", "resolutions",
}  # fmt: skip


def _keys(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in _keys(child)}
    if isinstance(value, list):
        return {key for child in value for key in _keys(child)}
    return set()


async def test_no_answer_speaks_of_the_stock(client, as_admin, pizza_linked):
    """Sales 20 · case 07."""
    body = file_body(sold("001577", "PIZZA GRANDE", "30"))
    answers = [await client.post(f"{URL}/preview", json=body, headers=as_admin), await client.post(URL, json=body, headers=as_admin)]
    posting_id = answers[1].json()["data"]["id"]
    for path in ("", "/summary", f"/{posting_id}"):
        answers.append(await client.get(f"{URL}{path}", headers=as_admin))

    for response in answers:
        assert response.is_success, response.text
        # "reason" belongs to the cancellation of the detail, absent here
        assert _keys(response.json()) & STOCK_KEYS == set()


async def test_the_counter_per_company(client, as_admin, as_admin_b, pizza_linked, make_recipe, make_item, make_category, company_b):
    """Case 08."""
    first = await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1"), sha="1" * 64))
    second = await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1"), sha="2" * 64))
    flour_b = await make_item(company_b, await make_category(company_b, name="Secos B"), name="Farinha B")
    other = await make_recipe("Prato B", company=company_b, lines=[(flour_b, 100)])
    third = await confirm(client, as_admin_b, manual_body(recipe_line(other, "1")))

    assert [first["code"][-3:], second["code"][-3:], third["code"][-3:]] == ["001", "002", "001"]


async def test_the_code_follows_the_confirmation_year(client, as_admin, pizza_linked, monkeypatch):
    """Case 09."""
    monkeypatch.setattr(clock, "now_utc", lambda: datetime(2027, 1, 1, 12, 0, tzinfo=UTC))
    today = clock.operational_today()

    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1"), start=today, end=today))

    assert data["code"] == "VD-2027-001"


async def test_the_same_file_again(client, as_admin, db_session, pizza_linked):
    """Case 10."""
    body = file_body(sold("001577", "PIZZA", "1"))
    await confirm(client, as_admin, body)
    before = await counts(db_session)

    response = await client.post(URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "FILE_ALREADY_POSTED")
    assert await counts(db_session) == before


async def test_a_reversed_file_may_be_posted_again(client, as_admin, pizza_linked, make_posting, admin_a):
    """Case 11."""
    body = file_body(sold("001577", "PIZZA", "1"))
    await make_posting(
        source="file", file_name="vendas.csv", file_size=1234, file_hash=body["file"]["sha256"], uploaded_at=datetime.now(UTC),
        status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado",
        code_year=1999,
    )  # fmt: skip

    await confirm(client, as_admin, body)


async def test_an_overlap_does_not_block(client, as_admin, pizza_linked, make_posting):
    """Case 12."""
    today = clock.operational_today()
    await make_posting(period_start=today, period_end=today, code_year=1999)

    await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1")))


async def test_refusals_write_nothing(client, as_admin, db_session, pizza_linked, make_link, make_recipe):
    """Case 13."""
    await make_link(key="2", code="2", name="RODIZIO")
    inactive = await make_recipe("Antiga", is_active=False)
    today = clock.operational_today()
    bodies = [
        (file_body(sold("9", "X", "1")), "PRODUCT_NOT_LINKED"),
        (file_body(sold("2", "RODIZIO", "1")), "NOTHING_TO_POST"),
        (file_body(sold("001577", "PIZZA", "1"), start=today + timedelta(days=5), end=today + timedelta(days=6)), "PERIOD_INVALID"),
        (manual_body(recipe_line(inactive, "1")), "LINK_TARGET_INVALID"),
    ]
    before = await counts(db_session)

    for body, code in bodies:
        response = await client.post(URL, json=body, headers=as_admin)
        assert error(response)["code"] == code

    assert await counts(db_session) == before


async def test_a_failure_in_the_lines_undoes_everything(client, as_admin, db_session, pizza_linked, monkeypatch):
    """Case 15."""
    from src.modules.sales.database import repository

    async def failing(*args, **kwargs):
        raise RuntimeError("forced")

    monkeypatch.setattr(repository, "add_lines", failing)
    before = await counts(db_session)

    with pytest.raises(RuntimeError):
        await client.post(URL, json=file_body(sold("001577", "PIZZA", "1")), headers=as_admin)

    assert await counts(db_session) == before


async def test_the_preview_numbers_are_written(client, as_admin, pizza_linked):
    """Case 16."""
    body = file_body(sold("001577", "PIZZA GRANDE", "24"))
    preview = (await client.post(f"{URL}/preview", json=body, headers=as_admin)).json()["data"]

    data = await confirm(client, as_admin, body)

    fields = ("requested", "total_value")
    assert {i["name"]: [i[f] for f in fields] for i in preview["items"]} == {i["name"]: [i[f] for f in fields] for i in data["items"]}
    assert preview["summary"]["consumption_value"] == data["consumption_value"]


async def test_the_same_plan_for_preview_and_confirmation(client, as_admin, pizza_linked, monkeypatch):
    """Case 17 (and Sales 05 · case 25)."""
    plans = []
    original = planning.build_plan

    async def spy(*args, **kwargs):
        plans.append(await original(*args, **kwargs))
        return plans[-1]

    monkeypatch.setattr(planning, "build_plan", spy)
    body = file_body(sold("001577", "PIZZA GRANDE", "24"))

    await client.post(f"{URL}/preview", json=body, headers=as_admin)
    await confirm(client, as_admin, body)

    assert len(plans) == 2 and plans[0] == plans[1]


async def test_an_inactive_recipe_counts(client, as_admin, db_session, pizza_linked):
    """Case 19."""
    pizza_linked["pizza"].is_active = False
    await db_session.flush()

    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1")))

    assert by_name(data)["Farinha"]["requested"] == "0.300"


async def test_one_rounding_per_item(client, as_admin, db_session, kitchen, make_recipe):
    """Case 20."""
    a = await make_recipe("Prato A", lines=[(kitchen["farinha"], "33.3333")])
    b = await make_recipe("Prato B", lines=[(kitchen["farinha"], "0.4")])

    data = await confirm(client, as_admin, manual_body(recipe_line(a, "3"), recipe_line(b, "1")))

    assert by_name(data)["Farinha"]["requested"] == "0.100"


async def test_the_movements_do_not_show_the_sale(client, as_admin, pizza_linked):
    """Case 21, as of Sales 20."""
    await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "10")))
    now = datetime.now(UTC)
    period = {"created_from": (now - timedelta(days=1)).isoformat(), "created_to": (now + timedelta(days=1)).isoformat()}

    rows = (await client.get("/api/v1/inventory/movements", params={"page_size": 100, "origin": "sales"}, headers=as_admin)).json()["data"]
    summary = (await client.get("/api/v1/inventory/movements/summary", params=period, headers=as_admin)).json()["data"]

    assert rows == []
    assert summary["production_use_value"] == "0.00"


async def test_roles_and_tenant(client, as_stockist, as_cook, as_admin_b, kitchen):
    """Case 22."""
    body = manual_body(recipe_line(kitchen["pizza"], "1"))
    for headers in (as_stockist, as_cook):
        response = await client.post(URL, json=body, headers=headers)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.post(URL, json=body)).status_code == 401
    foreign = await client.post(URL, json=body, headers=as_admin_b)
    assert (foreign.status_code, error(foreign)["code"]) == (422, "LINK_TARGET_INVALID")
