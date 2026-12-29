"""POST /api/v1/production/orders/preview (Production 01 §10, cases 08 to 13; Production 20 · case 01)."""

import pytest
from sqlalchemy import func, select

from src.modules.production.database.model import ProductionOrderCounter
from tests.modules.production.conftest import ORDERS_URL, selection

pytestmark = pytest.mark.anyio

URL = f"{ORDERS_URL}/preview"


def _quantities(items: list[dict]) -> dict[str, str]:
    return {row["item"]["name"]: row["required_quantity"] for row in items}


async def test_preview_of_one_sub_recipe(client, as_cook, kitchen):
    """Case 08: the recipe only, no stock figure (count decision 89)."""
    response = await client.post(URL, json=selection((kitchen["molho"], "15")), headers=as_cook)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    [order] = data["orders"]
    assert order["recipe"] == {
        "id": str(kitchen["molho"].id),
        "code": "REC-001",
        "name": "Molho de Tomate Rústico",
        "category_name": "Bases, Molhos & Caldos",
    }
    assert (order["unit"], order["quantity"], order["recipe_yield_quantity"]) == ("l", "15.000", "3.000")
    expected = {"Tomate Italiano": "45.000", "Cebola Branca": "3.000", "Alho Descascado": "0.750", "Sal Refinado": "0.035"}
    assert [row["item"]["name"] for row in order["items"]] == list(expected)  # recipe position
    assert _quantities(order["items"]) == expected == _quantities(data["items"])
    assert [row["item"]["name"] for row in data["items"]] == sorted(expected)  # by name
    assert set(data) == {"orders", "items"} and set(order) == {"recipe", "unit", "quantity", "recipe_yield_quantity", "items"}
    tomate = next(row for row in data["items"] if row["item"]["name"] == "Tomate Italiano")
    assert set(tomate) == {"item", "required_quantity", "use_first"} and tomate["use_first"] == []
    assert tomate["item"] == {"id": str(kitchen["tomate"].id), "name": "Tomate Italiano", "unit": "kg", "kind": "raw", "is_active": True}


async def test_preview_consolidates_the_selection(client, as_cook, kitchen):
    """Case 09."""
    response = await client.post(URL, json=selection((kitchen["molho"], "15"), (kitchen["massa"], "2")), headers=as_cook)

    data = response.json()["data"]
    molho, massa = data["orders"]
    assert _quantities(molho["items"])["Sal Refinado"] == "0.035"
    assert _quantities(massa["items"]) == {"Ovo": "10.000", "Sal Refinado": "0.006"}
    assert _quantities(data["items"])["Sal Refinado"] == "0.041"
    assert len(data["items"]) == 5


async def test_preview_without_stock_writes_nothing(client, as_cook, kitchen, db_session):
    """Case 10: far more than the stock is no refusal (count decision 88)."""
    response = await client.post(URL, json=selection((kitchen["molho"], "300")), headers=as_cook)

    assert response.status_code == 200
    assert _quantities(response.json()["data"]["items"])["Tomate Italiano"] == "900.000"
    assert await db_session.scalar(select(func.count()).select_from(ProductionOrderCounter)) == 0


async def test_the_lots_to_use_first(client, as_cook, risoto, make_lot):
    """Production 20 · case 01: valid lots with balance, the one that expires first, up to three."""
    caldo = risoto["caldo"]
    await make_lot(caldo, code="OP-2026-052", quantity=500, expires_in=-1)  # expired
    empty = await make_lot(caldo, code="OP-2026-053", quantity=500, expires_in=10)
    empty.balance = 0
    await make_lot(caldo, code="OP-2026-054", quantity=500, expires_in=300)
    await make_lot(caldo, code="OP-2026-055", quantity=500, expires_in=400)

    data = (await client.post(URL, json=selection((risoto["risoto"], "2")), headers=as_cook)).json()["data"]

    by_name = {row["item"]["name"]: row for row in data["items"]}
    assert [lot["code"] for lot in by_name["Caldo de Frango"]["use_first"]] == ["OP-2026-050", "OP-2026-051", "OP-2026-054"]
    assert set(by_name["Caldo de Frango"]["use_first"][0]) == {"id", "code", "item_name", "expires_at"}
    assert by_name["Tomate Italiano"]["use_first"] == []


async def test_preview_refuses_an_invalid_selection(client, as_cook, invalid_selections):
    """Case 12."""
    for body, status_code, code, field in invalid_selections:
        response = await client.post(URL, json=body, headers=as_cook)
        assert response.status_code == status_code, (code, response.text)
        error = response.json()["error"]
        assert error["code"] == code
        if field:
            assert error["field"] == field


async def test_an_inactive_item_enters_the_preview(client, as_cook, kitchen, db_session):
    """Case 13 (decision 20)."""
    kitchen["alho"].is_active = False
    await db_session.flush()

    response = await client.post(URL, json=selection((kitchen["molho"], "15")), headers=as_cook)

    alho = next(row for row in response.json()["data"]["items"] if row["item"]["name"] == "Alho Descascado")
    assert (alho["item"]["is_active"], alho["required_quantity"]) == (False, "0.750")
