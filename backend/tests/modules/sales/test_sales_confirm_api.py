"""POST /api/v1/sales/postings (Sales 06 §10, cases 01 to 22)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLot, StockMovement
from src.modules.sales.database.model import SalePosting, SalePostingCounter, SalePostingLine, SalePostingProduct
from src.modules.sales.services import confirming, planning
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


async def ledger_of(db_session, item) -> list[StockMovement]:
    return list(
        await db_session.scalars(
            select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "sale_consumption")
        )
    )


async def counts(db_session) -> list:
    return [
        await db_session.scalar(select(func.count()).select_from(model))
        for model in (SalePosting, SalePostingProduct, SalePostingLine)
    ] + [
        await db_session.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.movement_type == "sale_consumption")),
        await db_session.scalar(select(func.coalesce(func.sum(SalePostingCounter.last_number), 0))),
    ]


@pytest.fixture
async def pizza_linked(kitchen, link_recipe):
    await link_recipe("1577", kitchen["pizza"])
    return kitchen


async def test_confirm_ten_pizzas(client, as_admin, db_session, pizza_linked):
    """Case 01."""
    kitchen = pizza_linked
    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA GRANDE", "10", "400.00"), **PERIOD))

    year = datetime.now(UTC).year
    assert (data["code"], data["status"], data["shortfalls_pending"]) == (f"VD-{year}-001", "confirmed", 0)
    expected = {"farinha": Decimal(-3000), "queijo": Decimal(-2000), "molho": Decimal(-800)}
    for key, quantity in expected.items():
        [line] = await ledger_of(db_session, kitchen[key])
        assert (line.quantity, line.origin, str(line.reference_id), line.reference_code) == (quantity, "sales", data["id"], data["code"])
        assert line.reason == "Vendas de 10/11/2026 a 16/11/2026"
    assert Decimal(data["consumption_value"]) == sum(Decimal(item["total_value"]) for item in data["items"])


async def test_products_and_lines_are_stored(client, as_admin, db_session, pizza_linked):
    """Case 02."""
    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA GRANDE", "10")))

    [product] = list(await db_session.scalars(select(SalePostingProduct)))
    assert (product.product_code, product.product_key, product.recipe_code, product.recipe_name) == (
        "001577", "1577", data["products"][0]["recipe_code"], "Pizza Grande",
    )  # fmt: skip
    lines = list(await db_session.scalars(select(SalePostingLine)))
    assert len(lines) == 3
    assert all(line.requested == line.posted and line.shortfall == 0 and line.resolved_quantity == 0 for line in lines)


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


async def test_a_shortfall_is_confirmed(client, as_admin, db_session, pizza_linked):
    """Case 04."""
    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA GRANDE", "24")))

    [ledger] = await ledger_of(db_session, pizza_linked["farinha"])
    farinha = by_name(data)["Farinha"]
    assert ledger.quantity == Decimal(-6000)
    assert (farinha["requested"], farinha["posted"], farinha["shortfall"], farinha["reason"]) == ("7.200", "6.000", "1.200", "NO_STOCK")
    assert (data["shortfalls_pending"], farinha["balance_now"], farinha["balance_after"]) == (1, "0.000", "0.000")


async def test_an_item_without_ledger_lines(client, as_admin, db_session, kitchen, make_item, make_recipe):
    """Case 05."""
    sal = await make_item(name="Sal")
    dish = await make_recipe("Prato", lines=[(sal, 300)])

    data = await confirm(client, as_admin, manual_body(recipe_line(dish, "1")))

    assert await ledger_of(db_session, sal) == []
    [line] = list(await db_session.scalars(select(SalePostingLine)))
    assert (line.posted, line.shortfall, line.shortfall_reason) == (Decimal(0), Decimal(300), "NO_STOCK")
    assert data["shortfalls_pending"] == 1


async def test_an_expired_lot_is_never_taken(client, as_admin, db_session, kitchen):
    """Case 06."""
    data = await confirm(client, as_admin, manual_body(recipe_line(kitchen["half"], "87.5")))  # 3500 ml

    molho = by_name(data)["Molho Base"]
    assert (molho["posted"], molho["shortfall"], molho["reason"]) == ("3.000", "0.500", "ONLY_EXPIRED")
    expired = await db_session.scalar(select(StockLot.balance).where(StockLot.id == kitchen["expired"].id).execution_options(populate_existing=True))
    assert expired == Decimal(2000)


async def test_the_manual_entry(client, as_admin, db_session, kitchen):
    """Case 07."""
    data = await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1"), resale_line(kitchen["coca"], "30")))

    assert (data["source"], data["file"], [p["code"] for p in data["products"]]) == ("manual", None, [None, None])
    [coca] = await ledger_of(db_session, kitchen["coca"])
    assert coca.quantity == Decimal(-30)
    assert by_name(data)["Coca Lata"]["is_resale"] is True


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
    monkeypatch.setattr(confirming, "now_utc", lambda: datetime(2027, 1, 1, 0, 5, tzinfo=UTC))
    today = datetime.now(UTC).date()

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
    today = datetime.now(UTC).date()
    await make_posting(period_start=today, period_end=today, code_year=1999)

    await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1")))


async def test_refusals_write_nothing(client, as_admin, db_session, pizza_linked, make_link, make_recipe):
    """Case 13."""
    await make_link(key="2", code="2", name="RODIZIO")
    inactive = await make_recipe("Antiga", is_active=False)
    today = datetime.now(UTC).date()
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


async def test_a_failure_in_the_write_off_undoes_everything(client, as_admin, db_session, pizza_linked, monkeypatch):
    """Case 14."""

    async def failing(*args, **kwargs):
        raise RuntimeError("forced")

    monkeypatch.setattr(confirming, "post_sale_consumption", failing)
    before = await counts(db_session)

    with pytest.raises(RuntimeError):
        await client.post(URL, json=file_body(sold("001577", "PIZZA", "1")), headers=as_admin)

    assert await counts(db_session) == before


async def test_a_failure_after_the_write_off_undoes_the_ledger(client, as_admin, db_session, pizza_linked, monkeypatch):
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

    fields = ("requested", "posted", "shortfall", "total_value", "reason")
    assert {i["name"]: [i[f] for f in fields] for i in preview["items"]} == {i["name"]: [i[f] for f in fields] for i in data["items"]}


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


async def test_the_confirmation_recalculates(client, as_admin, db_session, pizza_linked, add_movement):
    """Case 18."""
    body = file_body(sold("001577", "PIZZA GRANDE", "24"))
    await client.post(f"{URL}/preview", json=body, headers=as_admin)
    await add_movement(pizza_linked["farinha"], movement_type="purchase", quantity="2000", input_unit="g", total_value=Decimal("20.00"), unit_cost=Decimal("0.01"), average_cost_after=Decimal("0.01"))

    data = await confirm(client, as_admin, body)

    assert (by_name(data)["Farinha"]["posted"], by_name(data)["Farinha"]["shortfall"]) == ("7.200", "0.000")


async def test_an_inactive_recipe_writes_off(client, as_admin, db_session, pizza_linked):
    """Case 19."""
    pizza_linked["pizza"].is_active = False
    await db_session.flush()

    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "1")))

    assert by_name(data)["Farinha"]["posted"] == "0.300"


async def test_one_rounding_per_item(client, as_admin, db_session, kitchen, make_recipe):
    """Case 20."""
    a = await make_recipe("Prato A", lines=[(kitchen["farinha"], "33.3333")])
    b = await make_recipe("Prato B", lines=[(kitchen["farinha"], "0.4")])

    await confirm(client, as_admin, manual_body(recipe_line(a, "3"), recipe_line(b, "1")))

    [line] = await ledger_of(db_session, kitchen["farinha"])
    assert line.quantity == Decimal(-100)


async def test_the_movement_routes(client, as_admin, pizza_linked):
    """Case 21."""
    data = await confirm(client, as_admin, file_body(sold("001577", "PIZZA", "10")))
    now = datetime.now(UTC)
    period = {"created_from": (now - timedelta(days=1)).isoformat(), "created_to": (now + timedelta(days=1)).isoformat()}

    rows = (await client.get("/api/v1/inventory/movements", params={"page_size": 100, "origin": "sales"}, headers=as_admin)).json()["data"]
    summary = (await client.get("/api/v1/inventory/movements/summary", params=period, headers=as_admin)).json()["data"]

    assert len(rows) == 3
    assert all(row["reference"]["code"] == data["code"] and row["is_reversible"] is False for row in rows)
    assert Decimal(summary["production_use_value"]) == Decimal(data["consumption_value"])


async def test_roles_and_tenant(client, as_stockist, as_cook, as_admin_b, kitchen):
    """Case 22."""
    body = manual_body(recipe_line(kitchen["pizza"], "1"))
    for headers in (as_stockist, as_cook):
        response = await client.post(URL, json=body, headers=headers)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.post(URL, json=body)).status_code == 401
    foreign = await client.post(URL, json=body, headers=as_admin_b)
    assert (foreign.status_code, error(foreign)["code"]) == (422, "LINK_TARGET_INVALID")
