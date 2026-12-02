"""POST /api/v1/production/orders/{order_id}/cancellation (Production 02 §10, cases 12 to 20)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockDeclaredLoss, StockMovement
from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio

UNUSED = {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}
LOSS = {"kind": "loss", "category": "prep_error", "justification": "Molho queimou no fundo da panela"}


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


async def test_cancelling_without_use(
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
    assert await _lines(db_session, order) == []


async def test_a_loss_declares_the_raw_items(db_session, client, as_cook, cook_a, kitchen, order):
    """Production 20 · case 10 (C12, count decision 92): nothing in the ledger."""
    response = await cancel(client, order["id"], as_cook, LOSS)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["cancel_kind"] == "loss"
    stored = await _stored(db_session, order)
    assert (stored.loss_category, stored.loss_cost) == ("prep_error", Decimal("397.57"))
    assert await _lines(db_session, order) == []
    losses = list(await db_session.scalars(select(StockDeclaredLoss).where(StockDeclaredLoss.reference_id == stored.id)))
    assert {(loss.item_id, loss.quantity) for loss in losses} == {
        (kitchen["tomate"].id, Decimal(45000)), (kitchen["cebola"].id, Decimal(3000)),
        (kitchen["alho"].id, Decimal(750)), (kitchen["sal"].id, Decimal(35)),
    }  # fmt: skip
    assert {(loss.cause, loss.notes, loss.actor_name, loss.reference_code, loss.created_by) for loss in losses} == {
        ("prep_error", "Molho queimou no fundo da panela", "Cozinheiro A", order["code"], cook_a[0].id)
    }


@pytest.mark.parametrize("cause", ["spoiled", "dropped", "contamination", "prep_error", "other"])
async def test_the_five_causes(db_session, client, as_cook, order, cause):
    """Production 20 · case 11 (count decision 105, revision 6)."""
    response = await cancel(client, order["id"], as_cook, LOSS | {"category": cause})

    assert response.status_code == 200, response.text
    assert (await _stored(db_session, order)).loss_category == cause
    causes = await db_session.scalars(select(StockDeclaredLoss.cause).where(StockDeclaredLoss.reference_id == uuid.UUID(order["id"])))
    assert set(causes) == {cause}


@pytest.mark.parametrize("category", ["burn", "weighing_error"])
async def test_the_old_categories_are_refused(client, as_cook, order, category):
    """Production 20 · case 11."""
    response = await cancel(client, order["id"], as_cook, LOSS | {"category": category})

    assert response.status_code == 422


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
        UNUSED | {"category": "prep_error"},
    ],
    ids=["unknown kind", "loss without category", "unused with category"],
)
async def test_an_invalid_cancellation_is_refused(client, as_cook, order, body):
    """Case 16."""
    response = await cancel(client, order["id"], as_cook, body)

    assert response.status_code == 422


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
