"""The admin reverses the four manual types (Inventory 40 §10, cases 15 to 20; count decisions 148, 164)."""

import asyncio
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, update

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, StockLotAllocation, StockMovement
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"

MANUAL = {
    "production_use": {"reason": "Requisição da cozinha"},
    "waste": {"reason": "Estragou na câmara"},
    "stock_adjustment": {"direction": "decrease", "reason": "Conferência"},
}


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    return item


def manual(client, headers, item, movement_type: str, quantity: str = "1", unit: str = "kg"):
    body = {"movement_type": movement_type, "item_id": str(item.id), "quantity": quantity, "unit": unit} | MANUAL[movement_type]
    return client.post(URL, json=body, headers=headers)


def reverse(client, headers, movement_id):
    return client.post(
        f"{URL}/{movement_id}/reversal", json={"password": ADMIN_PASSWORD, "reason": "Lançado por engano"}, headers=headers
    )


async def lines(session, item, movement_type=None) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)
    if movement_type:
        stmt = stmt.where(StockMovement.movement_type == movement_type)
    return list(await session.scalars(stmt))


@pytest.mark.parametrize("movement_type", ["production_use", "waste", "stock_adjustment"])
async def test_the_admin_reverses_a_manual_movement(client, db_session, admin_password, tomato, movement_type):
    """Case 15."""
    headers = admin_password["headers"]
    created = (await manual(client, headers, tomato, movement_type, "2")).json()["data"]

    response = await reverse(client, headers, created["id"])

    assert response.status_code == 201, response.text
    [back] = await lines(db_session, tomato, "reversal")
    assert (back.quantity, back.total_value, back.balance_after) == (Decimal(2000), Decimal("16.00"), Decimal(10000))
    assert response.json()["data"]["reversal_of"]["id"] == created["id"]
    listed = (await client.get(URL, headers=headers)).json()["data"]
    assert next(row for row in listed if row["id"] == created["id"])["is_reversible"] is False


async def test_the_stockist_does_not_reverse(client, as_stockist, as_admin, tomato):
    """Case 16."""
    created = (await manual(client, as_admin, tomato, "waste")).json()["data"]

    response = await reverse(client, as_stockist, created["id"])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_a_reversal_after_a_count_is_dated_now(client, db_session, admin_password, tomato):
    """Case 17 (decision 148)."""
    headers = admin_password["headers"]
    created = (await manual(client, headers, tomato, "waste")).json()["data"]
    await db_session.execute(update(InventoryItem).where(InventoryItem.id == tomato.id).values(last_counted_at=datetime.now(UTC)))

    response = await reverse(client, headers, created["id"])

    assert response.status_code == 201, response.text
    [waste] = await lines(db_session, tomato, "waste")
    [back] = await lines(db_session, tomato, "reversal")
    assert back.effective_at > waste.effective_at


async def test_the_reversal_of_a_semi_loss_goes_back_to_the_unlotted(client, db_session, admin_password, make_item, add_unlotted, make_lot):
    """Case 18."""
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await add_unlotted(molho, 1000)
    await make_lot(molho, code="OP-2026-310", quantity=5000)
    headers = admin_password["headers"]
    body = {"movement_type": "waste", "item_id": str(molho.id), "quantity": "0.5", "unit": "l", "reason": "Estragou na câmara"}
    created = (await client.post(URL, json=body, headers=headers)).json()["data"]

    response = await reverse(client, headers, created["id"])

    assert response.status_code == 201, response.text
    [back] = await lines(db_session, molho, "reversal")
    rows = await db_session.scalars(select(StockLotAllocation).where(StockLotAllocation.movement_id == back.id))
    assert [(row.lot_id, row.quantity) for row in rows] == [(None, Decimal(500))]


async def test_another_company(client, as_admin_b, admin_password, tomato):
    """Case 19."""
    exit_ = await manual(client, as_admin_b, tomato, "production_use")
    created = (await manual(client, admin_password["headers"], tomato, "waste")).json()["data"]

    other = await client.post(
        f"{URL}/{created['id']}/reversal", json={"password": ADMIN_PASSWORD, "reason": "Lançado por engano"}, headers=as_admin_b
    )

    assert (exit_.status_code, error(exit_)["code"]) == (404, "ITEM_NOT_FOUND")
    assert (other.status_code, error(other)["code"]) == (404, "MOVEMENT_NOT_FOUND")


async def test_two_exits_that_pass_the_balance(committed_company, item_payload, monkeypatch):
    """Case 20: 10 kg, two Saídas of 6 kg at once: the item is locked (decision 20)."""
    original = repository.latest_line

    async def slow(*args, **kwargs):
        line = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return line

    monkeypatch.setattr(repository, "latest_line", slow)
    admin, factory = committed_company["admin"], committed_company["factory"]
    body = item_payload(
        category_id=str(committed_company["category"].id), group_id=str(committed_company["group"].id), packages=[],
        initial_stock={"quantity": "10", "unit": "kg"}, initial_cost={"total_value": "100.00"},
    )  # fmt: skip
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        item_id = (await http.post(ITEMS_URL, json=body, headers=admin)).json()["data"]["id"]
        exit_ = {"movement_type": "production_use", "item_id": item_id, "quantity": "6", "unit": "kg", "reason": "Requisição"}

        responses = await asyncio.gather(*(http.post(URL, json=exit_, headers=admin) for _ in range(2)))

    assert sorted(r.status_code for r in responses) == [201, 409]
    assert next(r for r in responses if r.status_code == 409).json()["error"]["code"] == "INSUFFICIENT_STOCK"
    async with factory() as session:
        total = await session.scalar(select(func.sum(StockMovement.quantity)).where(StockMovement.item_id == uuid.UUID(item_id)))
    assert total == 4000
