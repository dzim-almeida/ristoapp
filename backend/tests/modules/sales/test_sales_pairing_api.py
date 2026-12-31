"""Pairing routes (Sales 03 §10, cases 15 to 37)."""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryAuditLog, InventoryItem
from src.modules.sales.database.model import SaleProductLink
from src.modules.sales.services import pairing
from tests.modules.sales.conftest import SALES_URL
from tests.modules.sales.test_sales_import_reading import CSV_SAMPLE, _parsed

pytestmark = pytest.mark.anyio

LINKS = f"{SALES_URL}/links"


def error(response) -> dict:
    return response.json()["error"]


@pytest.fixture
async def menu(make_recipe, make_item):
    """§10: four active final dishes and the items of the cases."""
    recipes = {name: await make_recipe(name) for name in ("Pizza Grande", "Parmegiana de Frango", "Risotto de Camarão", "Lasanha Bolonhesa")}
    units = {"base_unit": "un", "unit": "un", "min_stock": Decimal(10), "max_stock": Decimal(60)}
    items = {
        "coca": await make_item(name="Coca Cola Lata", is_resale=True, **units),
        "guarana": await make_item(name="Guaraná Lata", **units),
        "molho": await make_item(name="Molho Base", kind="semi_prepared"),
    }
    return {"recipes": recipes, "items": items}


def link_body(code: str = "001577", name: str = "PIZZA GRANDE", **fields) -> dict:
    return {"code": code, "name": name, "target_kind": "ignore"} | fields


def rows_body(*rows: dict) -> dict:
    return {"rows": list(rows)}


def a_row(code: str, name: str, quantity: str = "1", revenue: str | None = "10.00", unit_price: str | None = None) -> dict:
    return {"code": code, "name": name, "quantity": quantity, "revenue": revenue, "unit_price": unit_price}


async def test_link_to_a_final_dish(client, as_admin, menu):
    """Case 15."""
    pizza = menu["recipes"]["Pizza Grande"]

    response = await client.post(LINKS, json=link_body(target_kind="recipe", recipe_id=str(pizza.id)), headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["key"], data["code"], data["recipe"]["name"], data["item"], data["warning"]) == ("1577", "001577", "Pizza Grande", None, None)


async def test_the_same_code_replaces_the_link(client, as_admin, menu, db_session):
    """Case 16."""
    first = await client.post(LINKS, json=link_body(target_kind="recipe", recipe_id=str(menu["recipes"]["Pizza Grande"].id)), headers=as_admin)
    second = await client.post(LINKS, json=link_body(code="1577", target_kind="recipe", recipe_id=str(menu["recipes"]["Lasanha Bolonhesa"].id)), headers=as_admin)

    assert first.json()["data"]["id"] == second.json()["data"]["id"]
    assert second.json()["data"]["recipe"]["name"] == "Lasanha Bolonhesa"
    assert await db_session.scalar(select(func.count()).select_from(SaleProductLink)) == 1


@pytest.mark.parametrize("case", ["inactive", "sub_recipe", "company_b", "unknown"])
async def test_invalid_recipe_targets(client, as_admin, make_recipe, company_b, case):
    """Case 17."""
    if case == "inactive":
        target = (await make_recipe("Antiga", is_active=False)).id
    elif case == "sub_recipe":
        target = (await make_recipe("Molho", recipe_type="sub_recipe")).id
    elif case == "company_b":
        target = (await make_recipe("Da B", company=company_b)).id
    else:
        target = uuid.uuid4()

    response = await client.post(LINKS, json=link_body(target_kind="recipe", recipe_id=str(target)), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("LINK_TARGET_INVALID", "recipe_id")


async def test_link_to_a_resale_item(client, as_admin, menu):
    """Case 18."""
    response = await client.post(LINKS, json=link_body("900", "COCA LATA", target_kind="resale_item", item_id=str(menu["items"]["coca"].id)), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["item"]["name"] == "Coca Cola Lata"


async def test_an_item_not_marked_needs_the_mark(client, as_admin, menu):
    """Case 19."""
    response = await client.post(LINKS, json=link_body("901", "GUARANA", target_kind="resale_item", item_id=str(menu["items"]["guarana"].id)), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["message"]) == ("LINK_TARGET_INVALID", "Este insumo não é um item de revenda.")


async def test_mark_as_resale_and_link(client, as_admin, menu, db_session):
    """Case 20."""
    guarana = menu["items"]["guarana"]

    response = await client.post(
        LINKS, json=link_body("901", "GUARANA", target_kind="resale_item", item_id=str(guarana.id), mark_as_resale=True), headers=as_admin
    )

    assert response.status_code == 200, response.text
    await db_session.refresh(guarana)
    assert guarana.is_resale is True
    audits = await db_session.scalar(select(func.count()).select_from(InventoryAuditLog).where(InventoryAuditLog.entity_id == guarana.id))
    assert audits == 1


async def test_the_mark_does_not_survive_a_failed_link(client, as_admin, menu, db_session, monkeypatch):
    """Case 20 (forced failure): the mark and the link go together or not at all (D6)."""
    from src.modules.sales import errors as sales_errors
    from src.modules.sales.database import repository

    async def failing(*args, **kwargs):
        raise sales_errors.link_target_invalid("item_id", "forced")

    monkeypatch.setattr(repository, "upsert_link", failing)
    guarana_id = menu["items"]["guarana"].id  # the savepoint rollback expires the object

    response = await client.post(
        LINKS, json=link_body("901", "GUARANA", target_kind="resale_item", item_id=str(guarana_id), mark_as_resale=True), headers=as_admin
    )

    assert response.status_code == 422
    marked = await db_session.scalar(select(InventoryItem.is_resale).where(InventoryItem.id == guarana_id))
    assert marked is False
    assert await db_session.scalar(select(func.count()).select_from(InventoryAuditLog).where(InventoryAuditLog.entity_id == guarana_id)) == 0


@pytest.mark.parametrize("case", ["semi_prepared", "inactive"])
async def test_mark_as_resale_refuses_semi_prepared_and_inactive(client, as_admin, menu, make_item, case):
    """Case 21."""
    item = menu["items"]["molho"] if case == "semi_prepared" else await make_item(name="Suco", base_unit="un", unit="un", min_stock=Decimal(1), max_stock=Decimal(2), is_active=False)

    response = await client.post(LINKS, json=link_body("902", "X", target_kind="resale_item", item_id=str(item.id), mark_as_resale=True), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "LINK_TARGET_INVALID")


async def test_ignore(client, as_admin, menu):
    """Case 22."""
    response = await client.post(LINKS, json=link_body(), headers=as_admin)
    mixed = await client.post(LINKS, json=link_body(recipe_id=str(menu["recipes"]["Pizza Grande"].id)), headers=as_admin)

    assert response.status_code == 200
    assert (response.json()["data"]["recipe"], response.json()["data"]["item"]) == (None, None)
    assert (mixed.status_code, error(mixed)["code"]) == (422, "VALIDATION_ERROR")


async def test_delete(client, as_admin, as_admin_b, make_link, company_b, admin_b):
    """Case 23."""
    link = await make_link()
    other = await make_link(company_b, created_by=admin_b[0].id)

    deleted = await client.delete(f"{LINKS}/{link.id}", headers=as_admin)
    again = await client.delete(f"{LINKS}/{link.id}", headers=as_admin)
    foreign = await client.delete(f"{LINKS}/{other.id}", headers=as_admin)

    assert deleted.status_code == 204
    assert (again.status_code, error(again)["code"]) == (404, "LINK_NOT_FOUND")
    assert foreign.status_code == 404


async def _resolve(client, headers, *rows):
    response = await client.post(f"{LINKS}/resolve", json=rows_body(*rows), headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.fixture
async def four_rows(menu, make_link):
    await make_link(key="10", code="10", name="PARMEGIANA", target_kind="recipe", recipe_id=menu["recipes"]["Parmegiana de Frango"].id)
    await make_link(key="20", code="20", name="RODIZIO")
    return [
        a_row("10", "PARMEGIANA", revenue="100.00"),
        a_row("20", "RODIZIO", revenue="80.00"),
        a_row("30", "PIZZA GRANDE", revenue="60.00"),
        a_row("40", "COUVERT", revenue="40.00"),
    ]


async def test_resolve_statuses(client, as_admin, four_rows):
    """Case 24."""
    data = await _resolve(client, as_admin, *four_rows)

    by_code = {product["code"]: product for product in data["products"]}
    assert [by_code[code]["status"] for code in ("10", "20", "30", "40")] == ["linked", "ignored", "suggested", "pending"]
    assert (by_code["30"]["suggestion"]["confidence"], by_code["30"]["suggestion"]["reason"]) == ("high", "SAME_NAME")
    assert data["counts"] == {"total": 4, "linked": 1, "ignored": 1, "suggested": 1, "pending": 1}
    assert (data["coverage"]["revenue"]["covered"], data["coverage"]["revenue"]["total"]) == ("100.00", "280.00")


async def test_an_inactivated_recipe_keeps_the_link(client, as_admin, menu, make_link, db_session):
    """Case 25."""
    pizza = menu["recipes"]["Pizza Grande"]
    await make_link(key="1", code="1", target_kind="recipe", recipe_id=pizza.id)
    pizza.is_active = False
    await db_session.flush()

    [product] = (await _resolve(client, as_admin, a_row("1", "PIZZA")))["products"]

    assert (product["status"], product["link"]["warning"]) == ("linked", "RECIPE_INACTIVE")


async def test_item_warnings(client, as_admin, menu, make_link, db_session):
    """Case 26."""
    coca = menu["items"]["coca"]
    await make_link(key="1", code="1", target_kind="resale_item", item_id=coca.id)
    coca.is_resale = False
    await db_session.flush()
    not_resale = (await _resolve(client, as_admin, a_row("1", "COCA")))["products"][0]
    coca.is_active = False
    await db_session.flush()
    inactive = (await _resolve(client, as_admin, a_row("1", "COCA")))["products"][0]

    assert (not_resale["link"]["warning"], inactive["link"]["warning"]) == ("ITEM_NOT_RESALE", "ITEM_INACTIVE")


def _sample_rows() -> list[dict]:
    parsed, _ = _parsed(CSV_SAMPLE, ".csv")
    return [
        a_row(r.code, r.name, str(r.quantity), str(r.revenue) if r.revenue is not None else None, str(r.unit_price) if r.unit_price is not None else None)
        for r in parsed
    ]


async def test_the_sample_without_links(client, as_admin, menu):
    """Case 27."""
    data = await _resolve(client, as_admin, *_sample_rows())

    products = data["products"]
    assert len(products) == 169
    assert all(p["no_value"] for p in products[:15]) and not any(p["no_value"] for p in products[15:])
    ignores = [p for p in products if p["suggestion"] and p["suggestion"]["kind"] == "ignore"]
    assert len(ignores) == 8


async def test_accept_the_high_suggestions(client, as_admin, four_rows, menu):
    """Case 28."""
    review = a_row("50", "LASANHA", revenue="5.00")  # 0.444 with "Lasanha Bolonhesa": review only

    response = await client.post(f"{LINKS}/accept-suggestions", json=rows_body(*four_rows, review), headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["applied"] == 1
    assert data["result"]["counts"]["linked"] == 2
    by_code = {product["code"]: product for product in data["result"]["products"]}
    assert (by_code["50"]["status"], by_code["50"]["suggestion"]["confidence"]) == ("suggested", "review")


async def test_accept_is_all_or_nothing(client, as_admin, menu, db_session, monkeypatch):
    """Case 29: a suggested recipe made inactive after the suggestion was read."""
    original = pairing.final_dishes

    async def then_inactivate(*args, **kwargs):
        found = await original(*args, **kwargs)
        menu["recipes"]["Pizza Grande"].is_active = False
        await db_session.flush()
        return found

    monkeypatch.setattr(pairing, "final_dishes", then_inactivate)
    rows = [a_row("1", "(MARCADOR)"), a_row("2", "PIZZA GRANDE")]

    response = await client.post(f"{LINKS}/accept-suggestions", json=rows_body(*rows), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "LINK_TARGET_INVALID")
    assert await db_session.scalar(select(func.count()).select_from(SaleProductLink)) == 0


async def test_a_row_without_a_suggestion(client, as_admin, menu):
    """Case 30."""
    [product] = (await _resolve(client, as_admin, a_row("1", "COUVERT ARTISTICO")))["products"]

    assert (product["status"], product["suggestion"], product["link"]) == ("pending", None, None)


@pytest.mark.parametrize(
    "body",
    [
        {"rows": [a_row(str(n), f"P{n}") for n in range(5001)]},
        {"rows": []},
        {"rows": [a_row("1", "P", quantity="0")]},
        {"rows": [a_row("", "P")]},
    ],
)
async def test_invalid_rows(client, as_admin, body):
    """Case 31."""
    response = await client.post(f"{LINKS}/resolve", json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_roles(client, as_stockist, as_cook, make_link):
    """Case 32."""
    link = await make_link()
    calls = [
        ("post", f"{LINKS}/resolve", rows_body(a_row("1", "P"))),
        ("post", LINKS, link_body()),
        ("delete", f"{LINKS}/{link.id}", None),
        ("post", f"{LINKS}/accept-suggestions", rows_body(a_row("1", "P"))),
    ]
    for method, url, body in calls:
        for headers in (as_stockist, as_cook):
            response = await client.request(method, url, json=body, headers=headers)
            assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE"), url
        assert (await client.request(method, url, json=body)).status_code == 401


async def test_tenants_are_isolated(client, as_admin, as_admin_b, make_link, db_session):
    """Case 33."""
    link_a = await make_link(key="1577", code="1577")

    [product] = (await _resolve(client, as_admin_b, a_row("1577", "XYZ SEM PAR")))["products"]
    created = await client.post(LINKS, json=link_body("1577"), headers=as_admin_b)

    assert product["status"] == "pending"
    assert created.status_code == 200
    assert created.json()["data"]["id"] != str(link_a.id)
    await db_session.refresh(link_a)
    assert link_a.product_name == "Pizza Grande"


async def test_two_concurrent_saves_of_the_same_code(committed_sales_company):
    """Case 34."""
    from src.main import app

    body = link_body("777", "RODIZIO")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        responses = await asyncio.gather(*(http.post(LINKS, json=body, headers=committed_sales_company["admin"]) for _ in range(2)))

    assert [response.status_code for response in responses] == [200, 200]
    async with committed_sales_company["factory"]() as session:
        total = await session.scalar(
            select(func.count()).select_from(SaleProductLink).where(SaleProductLink.company_id == committed_sales_company["company"].id)
        )
    assert total == 1


async def test_no_recipe_read_without_unlinked_rows(client, as_admin, make_link, monkeypatch):
    """Case 35."""
    await make_link(key="1", code="1")
    calls = []

    async def spy(*args, **kwargs):
        calls.append(1)
        return [], 0

    monkeypatch.setattr(pairing, "list_recipes", spy)

    await _resolve(client, as_admin, a_row("1", "RODIZIO"), a_row("2", "(MARCADOR)"))

    assert calls == []


async def test_recipe_pages_are_capped(client, as_admin, make_recipe, monkeypatch):
    """Case 36."""
    for index in range(201):
        await make_recipe(f"Prato {index:03d}")
    original = pairing.list_recipes
    pages = []

    async def counted(session, ctx, query):
        pages.append(query.page)
        return await original(session, ctx, query)

    monkeypatch.setattr(pairing.constants, "RECIPE_PAGES_MAX", 2)
    monkeypatch.setattr(pairing, "list_recipes", counted)

    data = await _resolve(client, as_admin, a_row("1", "PRATO 050"))

    assert pages == [1, 2]
    assert data["products"][0]["suggestion"]["recipe"]["name"] == "Prato 050"


@pytest.mark.parametrize(("base_unit", "unit", "mark"), [("g", "kg", False), ("ml", "l", True)])
async def test_a_resale_item_must_be_in_units(client, as_admin, make_item, db_session, base_unit, unit, mark):
    """Case 37 (revision 1)."""
    item = await make_item(name="Cerveja Barril", base_unit=base_unit, unit=unit, is_resale=not mark)

    response = await client.post(
        LINKS, json=link_body("903", "CHOPP", target_kind="resale_item", item_id=str(item.id), mark_as_resale=mark), headers=as_admin
    )

    assert response.status_code == 422
    body = error(response)
    assert (body["code"], body["field"], body["message"]) == ("LINK_TARGET_INVALID", "item_id", "O item de revenda precisa estar em unidades (un).")
    await db_session.refresh(item)
    assert item.is_resale is (not mark)


# --- resale items and inactive dishes in the suggestions (Sales 34 §10) -----------------------

UNITS = {"base_unit": "un", "unit": "un", "min_stock": Decimal(10), "max_stock": Decimal(60)}


def _only(data: dict) -> dict:
    [product] = data["products"]
    return product


async def test_a_resale_item_is_suggested(client, as_admin, make_item):
    """Case 01."""
    item = await make_item(name="Coca-Cola lata", is_resale=True, **UNITS)

    product = _only(await _resolve(client, as_admin, a_row("1", "COCA COLA LATA")))

    suggestion = product["suggestion"]
    assert (suggestion["kind"], suggestion["confidence"], suggestion["recipe"]) == ("resale_item", "high", None)
    assert suggestion["item"] == {"id": str(item.id), "name": "Coca-Cola lata", "unit": "un", "is_active": True}


@pytest.mark.parametrize(
    "columns",
    [{**UNITS}, {**UNITS, "is_resale": True, "is_active": False}, {"base_unit": "g", "unit": "kg", "is_resale": True}],
)
async def test_items_that_are_not_offered(client, as_admin, make_item, columns):
    """Case 02: not marked, inactive or not in units."""
    await make_item(name="Coca Cola Lata", **columns)

    product = _only(await _resolve(client, as_admin, a_row("1", "COCA COLA LATA")))

    assert (product["status"], product["suggestion"]) == ("pending", None)


async def test_a_placeholder_is_ignored_even_with_an_item(client, as_admin, make_item):
    """Case 05."""
    await make_item(name="Coca Cola Lata", is_resale=True, **UNITS)

    product = _only(await _resolve(client, as_admin, a_row("1", "COCA COLA LATA", unit_price="0.01")))

    assert product["suggestion"]["kind"] == "ignore"


async def test_accept_links_recipes_and_resale_items(client, as_admin, menu, db_session):
    """Case 06."""
    rows = [a_row("30", "PIZZA GRANDE"), a_row("31", "COCA COLA LATA"), a_row("50", "LASANHA")]

    response = await client.post(f"{LINKS}/accept-suggestions", json=rows_body(*rows), headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["applied"] == 2
    links = {p["code"]: p["link"] for p in data["result"]["products"]}
    assert (links["31"]["target_kind"], links["31"]["item"]["id"]) == ("resale_item", str(menu["items"]["coca"].id))
    assert (links["30"]["target_kind"], links["50"]) == ("recipe", None)


async def test_an_item_unmarked_between_the_read_and_the_accept(client, as_admin, menu, db_session, monkeypatch):
    """Case 07."""
    original = pairing.resale_items

    async def then_unmark(*args, **kwargs):
        found = await original(*args, **kwargs)
        menu["items"]["coca"].is_resale = False
        await db_session.flush()
        return found

    monkeypatch.setattr(pairing, "resale_items", then_unmark)
    rows = [a_row("1", "(MARCADOR)"), a_row("2", "COCA COLA LATA")]

    response = await client.post(f"{LINKS}/accept-suggestions", json=rows_body(*rows), headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "LINK_TARGET_INVALID", "item_id")
    assert await db_session.scalar(select(func.count()).select_from(SaleProductLink)) == 0


async def test_an_inactive_dish_explains_the_missing_suggestion(client, as_admin, make_recipe):
    """Case 08."""
    old = await make_recipe("Escondidinho", is_active=False)

    product = _only(await _resolve(client, as_admin, a_row("1", "ESCONDIDINHO")))

    assert (product["status"], product["suggestion"]) == ("pending", None)
    assert (product["inactive_recipe"]["id"], product["inactive_recipe"]["is_active"]) == (str(old.id), False)


async def test_the_inactive_dish_stays_beside_a_review_suggestion(client, as_admin, make_recipe):
    """Sales 34 · §6.3."""
    await make_recipe("Lasanha Bolonhesa")
    old = await make_recipe("Lasanha", is_active=False)

    product = _only(await _resolve(client, as_admin, a_row("1", "LASANHA")))

    assert (product["suggestion"]["confidence"], product["inactive_recipe"]["id"]) == ("review", str(old.id))


async def test_an_active_dish_wins_over_the_inactive_one(client, as_admin, make_recipe):
    """Case 09. Names are unique per company, so the inactive one is a near twin (0.81)."""
    await make_recipe("Escondidinhos", is_active=False)
    await make_recipe("Escondidinho")

    product = _only(await _resolve(client, as_admin, a_row("1", "ESCONDIDINHO")))

    assert (product["suggestion"]["confidence"], product["inactive_recipe"]) == ("high", None)


async def test_a_linked_product_has_no_inactive_recipe(client, as_admin, make_recipe, make_link):
    """Case 10."""
    await make_recipe("Escondidinho", is_active=False)
    await make_link(key="1", code="1", name="ESCONDIDINHO")

    product = _only(await _resolve(client, as_admin, a_row("1", "ESCONDIDINHO")))

    assert (product["status"], product["inactive_recipe"]) == ("ignored", None)


async def test_the_other_company_never_shows_up(
    client, as_admin, make_item, make_recipe, make_category, company_b
):
    """Case 11."""
    category = await make_category(company_b, name="Bebidas")
    await make_item(company_b, category, name="Coca Cola Lata", is_resale=True, **UNITS)
    await make_recipe("Escondidinho", is_active=False, company=company_b)

    data = await _resolve(client, as_admin, a_row("1", "COCA COLA LATA"), a_row("2", "ESCONDIDINHO"))

    assert [(p["suggestion"], p["inactive_recipe"]) for p in data["products"]] == [(None, None), (None, None)]


async def test_the_inactive_dishes_are_read_only_when_needed(client, as_admin, menu, monkeypatch):
    """Case 13: every suggestion is high, so only the active dishes are listed."""
    original = pairing.list_recipes
    statuses = []

    async def counted(session, ctx, query):
        statuses.append(query.status)
        return await original(session, ctx, query)

    monkeypatch.setattr(pairing, "list_recipes", counted)

    await _resolve(client, as_admin, a_row("30", "PIZZA GRANDE"), a_row("31", "COCA COLA LATA"))

    assert statuses == ["active"]
