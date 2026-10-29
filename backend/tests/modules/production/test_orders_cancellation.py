"""POST /api/v1/production/orders/{order_id}/cancellation (Production 02 §10, cases 12 to 20)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement, StockReservation
from src.modules.production.database.model import ProductionOrder, ProductionOrderItem
from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio

UNUSED = {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}
LOSS = {"kind": "loss", "category": "burn", "justification": "Molho queimou no fundo da panela"}


@pytest.fixture
async def order(kitchen, open_order) -> dict:
    """Molho 15 L, opened by the admin."""
    return await open_order(kitchen["molho"], "15")


def cancel(client, order_id, headers, body):
    return client.post(f"{ORDERS_URL}/{order_id}/cancellation", json=body, headers=headers)


async def _stored(db_session, order) -> ProductionOrder:
    stored = await db_session.get(ProductionOrder, uuid.UUID(order["id"]), populate_existing=True)
    assert stored is not None
    return stored


async def _lines(db_session, order) -> list[StockMovement]:
    result = await db_session.scalars(
        select(StockMovement).where(StockMovement.reference_id == uuid.UUID(order["id"])).order_by(StockMovement.entry_number)
    )
    return list(result)


async def _statuses(db_session, order) -> set[str]:
    rows = await db_session.scalars(
        select(StockReservation.status).where(StockReservation.reference_id == uuid.UUID(order["id"]))
    )
    return set(rows)


async def _free_tomate(client, headers, kitchen) -> str:
    item = await client.get(f"/api/v1/inventory/items/{kitchen['tomate'].id}", headers=headers)
    return item.json()["data"]["free_quantity"]


async def test_cancelling_without_use_only_releases_the_reservation(
    db_session, client, as_cook, cook_a, kitchen, order
):
    """Case 12."""
    response = await cancel(client, order["id"], as_cook, UNUSED)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["cancel_kind"], data["actual_quantity"]) == ("cancelled", "unused", None)
    stored = await _stored(db_session, order)
    assert (stored.justification, stored.closed_by, stored.closed_by_name) == (
        "Ajuste de quantidade no planejamento",
        cook_a[0].id,
        "Cozinheiro A",
    )
    assert (stored.loss_category, stored.loss_cost) == (None, None)
    assert await _statuses(db_session, order) == {"released"}
    assert await _lines(db_session, order) == []
    assert await _free_tomate(client, as_cook, kitchen) == "50.000"


async def test_a_loss_posts_the_items_as_culpable_losses(db_session, client, as_cook, order):
    """Case 13."""
    response = await cancel(client, order["id"], as_cook, LOSS)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["cancel_kind"] == "loss"
    stored = await _stored(db_session, order)
    assert (stored.loss_category, stored.loss_cost) == ("burn", Decimal("397.57"))
    lines = await _lines(db_session, order)
    assert [line.movement_type for line in lines] == ["waste"] * 4
    assert {(line.reason, line.reference_code) for line in lines} == {
        ("Perda culposa · Queima: Molho queimou no fundo da panela", order["code"])
    }
    assert await _statuses(db_session, order) == {"consumed"}
    posted = await db_session.scalars(
        select(ProductionOrderItem.posted_total_value).where(ProductionOrderItem.order_id == stored.id)
    )
    assert sum(posted) == Decimal("397.57")


async def test_the_other_category_label(db_session, client, as_cook, order):
    """Case 14."""
    await cancel(client, order["id"], as_cook, LOSS | {"category": "other"})

    [line, *_] = await _lines(db_session, order)
    assert line.reason.startswith("Perda culposa · Outro: ")


@pytest.mark.parametrize(
    "justification", ["  curta  ", "x" * 401, None], ids=["short after strip", "too long", "missing"]
)
async def test_the_justification_has_10_to_400_characters(client, as_cook, order, justification):
    """Case 15."""
    body = {"kind": "unused"} | ({"justification": justification} if justification is not None else {})

    response = await cancel(client, order["id"], as_cook, body)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert [detail["field"] for detail in error["details"]] == ["justification"]


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "sold", "justification": "Ajuste de quantidade no planejamento"},
        {"kind": "loss", "justification": "Molho queimou no fundo da panela"},
        UNUSED | {"category": "burn"},
    ],
    ids=["unknown kind", "loss without category", "unused with category"],
)
async def test_an_invalid_cancellation_is_refused(client, as_cook, order, body):
    """Case 16."""
    response = await cancel(client, order["id"], as_cook, body)

    assert response.status_code == 422


async def test_a_loss_with_a_physical_shortage_is_refused(db_session, client, as_cook, kitchen, order, add_movement):
    """Case 17 (D6)."""
    await add_movement(kitchen["tomate"], movement_type="waste", quantity="-10000")

    response = await cancel(client, order["id"], as_cook, LOSS)

    assert response.status_code == 409
    error = response.json()["error"]
    assert (error["code"], error["message"]) == ("INSUFFICIENT_STOCK", "Saldo insuficiente para registrar a perda.")
    assert (await _stored(db_session, order)).status == "pending"


async def test_a_closed_order_cannot_be_cancelled(client, as_cook, kitchen, open_order):
    """Case 18: completed, cancelled without use and with a loss."""
    completed = await open_order(kitchen["massa"], "1")
    await client.post(f"{ORDERS_URL}/{completed['id']}/completion", json={"actual_quantity": "1"}, headers=as_cook)
    unused = await open_order(kitchen["massa"], "1")
    await cancel(client, unused["id"], as_cook, UNUSED)
    lost = await open_order(kitchen["massa"], "1")
    await cancel(client, lost["id"], as_cook, LOSS)

    for closed in (completed, unused, lost):
        response = await cancel(client, closed["id"], as_cook, UNUSED)
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "ORDER_NOT_PENDING"


async def test_an_order_of_another_company_is_not_found(client, as_admin_b, order):
    """Case 19."""
    response = await cancel(client, order["id"], as_admin_b, UNUSED)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"


async def test_a_released_reservation_no_longer_holds_the_stock(db_session, client, as_admin, kitchen, order):
    """Case 20."""
    await cancel(client, order["id"], as_admin, UNUSED)

    response = await client.post(
        "/api/v1/inventory/movements",
        json={
            "movement_type": "production_use",
            "item_id": str(kitchen["tomate"].id),
            "quantity": "50",
            "unit": "kg",
            "reason": "Uso na cozinha",
        },
        headers=as_admin,
    )

    assert response.status_code == 201, response.text
    assert await db_session.scalar(select(func.count()).select_from(StockReservation).where(StockReservation.status == "active")) == 0
