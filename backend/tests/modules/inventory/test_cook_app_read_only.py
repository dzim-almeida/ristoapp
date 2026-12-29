"""The cook's app only reads (Inventory 39 §10, cases 27 to 29; count decision 159)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio


@pytest.fixture
async def shelf(make_item, make_lot):
    item = await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")
    expired = await make_lot(item, code="OP-2026-070", quantity=2000, expires_in=-3, produced_ago=80)
    valid = await make_lot(item, code="OP-2026-084", quantity=2000, expires_in=72, portions=(4, "500"))
    return item, expired, valid


async def test_the_cook_cannot_write_lots(client, as_cook, db_session, shelf):
    """Case 27."""
    item, expired, valid = shelf
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))
    justification = "Pote caiu na câmara fria"

    responses = [
        await client.post(f"/api/v1/inventory/lots/{expired.id}/discard", json={"justification": justification}, headers=as_cook),
        await client.post(
            f"/api/v1/inventory/lots/{valid.id}/losses",
            json={"cause": "other", "justification": justification, "portion_numbers": [1]},
            headers=as_cook,
        ),
        await client.post(f"/api/v1/inventory/lots/{valid.id}/label-prints", json={"portion_ids": [str(uuid.uuid4())]}, headers=as_cook),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(403, "FORBIDDEN_ROLE")] * 3
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before
    await db_session.refresh(expired)
    assert expired.balance == Decimal(2000)


async def test_the_cook_still_searches_items(client, as_cook, make_item, with_cost):
    """Case 28."""
    tomato = await make_item(name="Tomate")
    await with_cost(tomato, 10000, "0.008")

    listing = await client.get("/api/v1/inventory/items", params={"search": "tomate"}, headers=as_cook)
    one = await client.get(f"/api/v1/inventory/items/{tomato.id}", headers=as_cook)

    assert (listing.status_code, one.status_code) == (200, 200)
    seen = set(listing.json()["data"][0]) | set(one.json()["data"])
    assert {"id", "name", "unit"} <= seen
    assert not seen & {"stock", "average_cost", "stock_value", "min_stock", "max_stock"}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/v1/inventory/declared-losses"),
        ("GET", "/api/v1/inventory/declared-losses"),
        ("PATCH", f"/api/v1/inventory/declared-losses/{uuid.uuid4()}"),
        ("DELETE", f"/api/v1/inventory/declared-losses/{uuid.uuid4()}"),
        ("GET", "/api/v1/inventory/my-movements"),
    ],
)
async def test_the_removed_routes_are_gone(client, as_admin, method, path):
    """Case 29."""
    response = await client.request(method, path, headers=as_admin)

    assert response.status_code == 404
