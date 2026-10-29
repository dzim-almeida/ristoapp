"""POST /api/v1/production/orders/preview (Production 01 §10, cases 08 to 13)."""

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockReservation
from src.modules.production.database.model import ProductionOrderCounter
from tests.modules.production.conftest import ORDERS_URL, selection

pytestmark = pytest.mark.anyio

URL = f"{ORDERS_URL}/preview"


def _quantities(items: list[dict]) -> dict[str, tuple[str, str]]:
    return {row["item"]["name"]: (row["required_quantity"], row["status"]) for row in items}


async def test_preview_of_one_sub_recipe(client, as_cook, kitchen):
    """Case 08."""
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
    assert (order["unit"], order["quantity"], order["recipe_yield_quantity"], order["status"]) == (
        "l",
        "15.000",
        "3.000",
        "available",
    )
    expected = {
        "Tomate Italiano": ("45.000", "available"),
        "Cebola Branca": ("3.000", "available"),
        "Alho Descascado": ("0.750", "available"),
        "Sal Refinado": ("0.035", "available"),
    }
    assert [row["item"]["name"] for row in order["items"]] == list(expected)  # recipe position
    assert _quantities(order["items"]) == expected
    assert _quantities(data["items"]) == expected
    assert [row["item"]["name"] for row in data["items"]] == sorted(expected)  # by name
    tomate = next(row for row in data["items"] if row["item"]["name"] == "Tomate Italiano")
    assert tomate["free_quantity"] == "50.000"
    assert tomate["item"] == {
        "id": str(kitchen["tomate"].id),
        "name": "Tomate Italiano",
        "unit": "kg",
        "kind": "raw",
        "is_active": True,
    }
    assert data["can_open"] is True


async def test_preview_consolidates_the_selection(client, as_cook, kitchen):
    """Case 09."""
    response = await client.post(URL, json=selection((kitchen["molho"], "15"), (kitchen["massa"], "2")), headers=as_cook)

    data = response.json()["data"]
    molho, massa = data["orders"]
    assert _quantities(molho["items"])["Sal Refinado"][0] == "0.035"
    assert _quantities(massa["items"]) == {"Ovo": ("10.000", "available"), "Sal Refinado": ("0.006", "available")}
    assert _quantities(data["items"])["Sal Refinado"] == ("0.041", "available")
    assert len(data["items"]) == 5


async def test_preview_shows_the_shortage_and_writes_nothing(client, as_cook, kitchen, db_session):
    """Case 10: Tomate 60 kg with 50 free; Alho 1 kg with 2 free."""
    response = await client.post(URL, json=selection((kitchen["molho"], "20")), headers=as_cook)

    data = response.json()["data"]
    [order] = data["orders"]
    assert _quantities(order["items"])["Tomate Italiano"] == ("60.000", "partial")
    assert _quantities(order["items"])["Alho Descascado"] == ("1.000", "available")
    assert (order["status"], data["can_open"]) == ("partial", False)
    assert await db_session.scalar(select(func.count()).select_from(StockReservation)) == 0
    assert await db_session.scalar(select(func.count()).select_from(ProductionOrderCounter)) == 0


async def test_preview_uses_the_free_stock(client, as_cook, kitchen, make_reservation):
    """Case 11."""
    await make_reservation(kitchen["tomate"], quantity="45000", code="OP-2026-001")

    response = await client.post(URL, json=selection((kitchen["molho"], "15")), headers=as_cook)

    tomate = next(row for row in response.json()["data"]["items"] if row["item"]["name"] == "Tomate Italiano")
    assert (tomate["free_quantity"], tomate["status"]) == ("5.000", "missing")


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
    assert alho["item"]["is_active"] is False
    assert alho["required_quantity"] == "0.750"
