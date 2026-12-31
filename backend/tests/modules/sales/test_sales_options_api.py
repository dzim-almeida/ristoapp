"""Manual entry search, resale mark and period check (Sales 04 §10, cases 13 to 33)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryAuditLog
from src.modules.sales.schemas.postings import ManualLineIn, PostingPeriodIn
from src.modules.sales.services import clock
from tests.modules.sales.conftest import SALES_URL

pytestmark = pytest.mark.anyio

OPTIONS = f"{SALES_URL}/options/products"
UNITS = {"base_unit": "un", "unit": "un", "min_stock": Decimal(10), "max_stock": Decimal(60)}


def error(response) -> dict:
    return response.json()["error"]


async def _options(client, headers, search: str | None = None) -> dict:
    params = {"search": search} if search is not None else {}
    response = await client.get(OPTIONS, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _names(group: list[dict]) -> list[str]:
    return [option["name"] for option in group]


async def test_twenty_per_group_by_name(client, as_admin, make_recipe, make_item):
    """Case 13."""
    for n in range(25):
        await make_recipe(f"Prato {n:02d}")
        await make_item(name=f"Bebida {n:02d}", is_resale=True, **UNITS)
        await make_item(name=f"Doce {n:02d}", **UNITS)

    data = await _options(client, as_admin)

    assert _names(data["recipes"]) == [f"Prato {n:02d}" for n in range(20)]
    assert _names(data["resale_items"]) == [f"Bebida {n:02d}" for n in range(20)]
    assert _names(data["unmarked_items"]) == [f"Doce {n:02d}" for n in range(20)]


async def test_search_with_categories(client, as_admin, make_recipe, make_item):
    """Case 14."""
    await make_recipe("Pizza Grande")
    await make_recipe("Lasanha")
    await make_item(name="Pizza congelada", is_resale=True, **UNITS)
    await make_item(name="Pizza doce", **UNITS)

    data = await _options(client, as_admin, "pizza")

    assert [(o["name"], o["category"]) for o in data["recipes"]] == [("Pizza Grande", "Pratos da Casa")]
    assert [(o["name"], o["category"], o["is_resale"]) for o in data["resale_items"]] == [("Pizza congelada", "Secos", True)]
    assert _names(data["unmarked_items"]) == ["Pizza doce"]


async def test_an_ingredient_never_brings_a_dish(client, as_admin, make_recipe, make_item):
    """Case 15 (D1)."""
    tomate = await make_item(name="Tomate")
    await make_recipe("Pizza Margherita", lines=[(tomate, 100)])
    await make_recipe("Molho de Tomate")

    data = await _options(client, as_admin, "tomate")

    assert _names(data["recipes"]) == ["Molho de Tomate"]


async def test_accents_and_case(client, as_admin, make_recipe):
    """Case 16."""
    await make_recipe("Parmegiana de Frango")
    await make_recipe("File Mignon")

    assert _names((await _options(client, as_admin, "PARMEGIANA"))["recipes"]) == ["Parmegiana de Frango"]
    assert _names((await _options(client, as_admin, "Filé"))["recipes"]) == ["File Mignon"]


async def test_what_never_appears(client, as_admin, make_recipe, make_item):
    """Case 17."""
    await make_recipe("Ficha inativa", is_active=False)
    await make_recipe("Sub receita", recipe_type="sub_recipe")
    await make_item(name="Insumo inativo", is_active=False, **UNITS)
    await make_item(name="Semi preparado", kind="semi_prepared")
    await make_item(name="Farinha")
    await make_item(name="Leite", base_unit="ml", unit="l")

    data = await _options(client, as_admin)

    assert data == {"recipes": [], "resale_items": [], "unmarked_items": []}


async def test_marked_and_unmarked_groups(client, as_admin, make_item):
    """Case 18."""
    await make_item(name="Coca", is_resale=True, **UNITS)
    await make_item(name="Guaraná", **UNITS)

    data = await _options(client, as_admin)

    assert (_names(data["resale_items"]), _names(data["unmarked_items"])) == (["Coca"], ["Guaraná"])


async def test_one_character_is_no_search(client, as_admin, make_recipe):
    """Case 19."""
    await make_recipe("Lasanha")
    await make_recipe("Pizza")

    assert _names((await _options(client, as_admin, "a"))["recipes"]) == ["Lasanha", "Pizza"]


async def test_another_company_is_never_listed(client, as_admin, make_recipe, make_item, company_b, make_category):
    """Case 20."""
    await make_recipe("Prato B", company=company_b)
    await make_item(company_b, await make_category(company_b, name="Bebidas B"), name="Coca B", is_resale=True, **UNITS)

    assert await _options(client, as_admin) == {"recipes": [], "resale_items": [], "unmarked_items": []}


def _mark_url(item_id) -> str:
    return f"{SALES_URL}/options/items/{item_id}/resale"


async def _audits(db_session, item_id) -> int:
    return await db_session.scalar(select(func.count()).select_from(InventoryAuditLog).where(InventoryAuditLog.entity_id == item_id))


async def test_mark_at_once(client, as_admin, make_item, db_session):
    """Cases 21 and 22."""
    guarana = await make_item(name="Guaraná", **UNITS)

    first = await client.post(_mark_url(guarana.id), headers=as_admin)
    second = await client.post(_mark_url(guarana.id), headers=as_admin)

    assert first.status_code == 200, first.text
    assert (first.json()["data"]["is_resale"], first.json()["data"]["name"]) == (True, "Guaraná")
    assert second.status_code == 200
    assert await _audits(db_session, guarana.id) == 1
    assert _names((await _options(client, as_admin))["resale_items"]) == ["Guaraná"]


@pytest.mark.parametrize("case", ["semi_prepared", "inactive", "grams", "milliliters"])
async def test_not_markable(client, as_admin, make_item, case):
    """Case 23."""
    fields = {
        "semi_prepared": {"kind": "semi_prepared"},
        "inactive": {"is_active": False, **UNITS},
        "grams": {},
        "milliliters": {"base_unit": "ml", "unit": "l"},
    }[case]
    item = await make_item(name="Insumo", **fields)

    response = await client.post(_mark_url(item.id), headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "ITEM_NOT_MARKABLE", "item_id")


async def test_unknown_and_foreign_items(client, as_admin, make_item, company_b):
    """Case 24."""
    other = await make_item(company_b, name="Coca B", **UNITS)

    for item_id in (uuid.uuid4(), other.id):
        response = await client.post(_mark_url(item_id), headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")


def _period_params(start: date, end: date) -> dict:
    return {"period_start": start.isoformat(), "period_end": end.isoformat()}


async def test_roles(client, as_stockist, as_cook, make_item):
    """Cases 25 and 33 (roles)."""
    item = await make_item(name="Coca", **UNITS)
    today = clock.operational_today()
    calls = [("get", OPTIONS, None), ("post", _mark_url(item.id), None), ("get", f"{SALES_URL}/periods/check", _period_params(today, today))]
    for method, url, params in calls:
        for headers in (as_stockist, as_cook):
            response = await client.request(method, url, params=params, headers=headers)
            assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE"), url
        assert (await client.request(method, url, params=params)).status_code == 401


async def test_no_cache(client, as_admin):
    """Case 26."""
    response = await client.get(OPTIONS, headers=as_admin)

    assert response.headers["cache-control"] == "no-store"


def test_valid_manual_lines():
    """Case 27."""
    recipe = ManualLineIn(target_kind="recipe", recipe_id=uuid.uuid4(), quantity="6.5")
    item = ManualLineIn(target_kind="resale_item", item_id=uuid.uuid4(), quantity="1")

    assert (recipe.quantity, item.quantity) == (Decimal("6.5"), Decimal(1))


@pytest.mark.parametrize(
    "body",
    [
        {"target_kind": "recipe", "item_id": str(uuid.uuid4()), "quantity": "1"},
        {"target_kind": "resale_item", "quantity": "1"},
        {"target_kind": "ignore", "quantity": "1"},
        *({"target_kind": "recipe", "recipe_id": str(uuid.uuid4()), "quantity": q} for q in ("0", "-1", "1000000", "0.0004")),
    ],
)
def test_invalid_manual_lines(body):
    """Case 28."""
    with pytest.raises(ValidationError):
        ManualLineIn.model_validate(body)


def test_a_period_needs_dates():
    """Case 29."""
    with pytest.raises(ValidationError):
        PostingPeriodIn.model_validate({"period_start": "ontem", "period_end": "2026-11-18"})


async def test_mark_then_link_without_the_flag(client, as_admin, make_item):
    """Case 30."""
    guarana = await make_item(name="Guaraná", **UNITS)
    await client.post(_mark_url(guarana.id), headers=as_admin)

    response = await client.post(
        f"{SALES_URL}/links",
        json={"code": "901", "name": "GUARANA", "target_kind": "resale_item", "item_id": str(guarana.id)},
        headers=as_admin,
    )

    assert response.status_code == 200, response.text


async def test_period_check_lists_the_overlaps(client, as_admin, make_posting):
    """Case 31."""
    today = clock.operational_today()
    first = await make_posting(period_start=today - timedelta(days=10), period_end=today - timedelta(days=4), confirmed_at=datetime.now(UTC) - timedelta(days=3))
    second = await make_posting(period_start=today - timedelta(days=3), period_end=today - timedelta(days=1), confirmed_at=datetime.now(UTC))

    response = await client.get(f"{SALES_URL}/periods/check", params=_period_params(today - timedelta(days=6), today), headers=as_admin)

    assert response.status_code == 200, response.text
    overlaps = response.json()["data"]["overlaps"]
    assert [overlap["posting_id"] for overlap in overlaps] == [str(second.id), str(first.id)]
    assert (overlaps[1]["code"], overlaps[1]["created_by_name"]) == (first.code, "Admin A")


@pytest.mark.parametrize(
    ("start", "end", "code", "field"),
    [(5, 0, "PERIOD_INVALID", "period_end"), (-100, 0, "PERIOD_TOO_LONG", "period_end"), (1, 1, "PERIOD_INVALID", "period_start")],
)
async def test_period_check_refuses(client, as_admin, start, end, code, field):
    """Case 32 (days relative to today)."""
    today = clock.operational_today()

    response = await client.get(
        f"{SALES_URL}/periods/check", params=_period_params(today + timedelta(days=start), today + timedelta(days=end)), headers=as_admin
    )

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, code, field)


async def test_period_check_malformed_and_foreign(client, as_admin, as_admin_b, make_posting):
    """Case 33."""
    today = clock.operational_today()
    await make_posting(period_start=today, period_end=today)

    malformed = await client.get(f"{SALES_URL}/periods/check", params={"period_start": "x", "period_end": "y"}, headers=as_admin)
    foreign = await client.get(f"{SALES_URL}/periods/check", params=_period_params(today, today), headers=as_admin_b)

    assert (malformed.status_code, error(malformed)["code"]) == (422, "VALIDATION_ERROR")
    assert foreign.json()["data"]["overlaps"] == []


async def test_a_recipe_found_by_its_code(client, as_admin, make_recipe):
    """Code review (Sales 04 §6.4): the recipe search matches the code too."""
    recipe = await make_recipe("Pizza Grande")
    code = (await _options(client, as_admin))["recipes"][0]["code"]

    found = await _options(client, as_admin, code.lower())

    assert [option["id"] for option in found["recipes"]] == [str(recipe.id)]


async def test_marking_an_item_among_many_similar_names(client, as_admin, make_item):
    """Code review: the item is found past the first page of similar names."""
    for n in range(101):
        await make_item(name=f"A Coca {n:03d}", **UNITS)
    coca = await make_item(name="Coca", **UNITS)

    response = await client.post(_mark_url(coca.id), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["id"] == str(coca.id)
