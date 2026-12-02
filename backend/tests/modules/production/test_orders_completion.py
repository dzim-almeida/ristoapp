"""POST /api/v1/production/orders/{order_id}/completion (Production 02 §10, cases 01 to 11; Production 20).

The Molho 15 L order asks for Tomate 45000, Cebola 3000, Alho 750 and Sal 35: R$ 360.00 + 15.00 +
22.50 + 0.07 = 397.57 by the recipe. Nothing leaves the stock (count decisions 84 and 88).
"""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement, StockReservation
from src.modules.production.database.model import ProductionOrder, ProductionOrderItem
from tests.modules.production.conftest import ORDERS_URL, selection

pytestmark = pytest.mark.anyio


@pytest.fixture
async def order(kitchen, open_order) -> dict:
    """Molho 15 L, opened by the admin."""
    return await open_order(kitchen["molho"], "15")


def complete(client, order_id, headers, quantity="15"):
    return client.post(f"{ORDERS_URL}/{order_id}/completion", json={"actual_quantity": quantity}, headers=headers)


async def _stored(db_session, order) -> ProductionOrder:
    stored = await db_session.get(ProductionOrder, uuid.UUID(order["id"]), populate_existing=True)
    assert stored is not None
    return stored


async def _lines(db_session, order) -> list[StockMovement]:
    result = await db_session.scalars(
        select(StockMovement)
        .where(StockMovement.reference_id == uuid.UUID(order["id"]))
        .order_by(StockMovement.entry_number)
    )
    return list(result)


async def test_completion_posts_the_ledger_and_records_the_real_cost(
    db_session, client, as_cook, kitchen, order
):
    """Case 01."""
    response = await complete(client, order["id"], as_cook)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["id"], data["code"], data["status"], data["cancel_kind"]) == (
        order["id"],
        order["code"],
        "completed",
        None,
    )
    assert (data["actual_quantity"], data["yield_variance_percent"]) == ("15.000", "0.00")
    stored = await _stored(db_session, order)
    assert (stored.real_cost, stored.real_unit_cost_base) == (Decimal("397.57"), Decimal("0.02650467"))
    assert (stored.actual_base, stored.closed_by_name) == (Decimal(15000), "Cozinheiro A")
    assert stored.closed_at is not None
    lines = await _lines(db_session, order)
    assert [line.movement_type for line in lines] == ["production_output"]
    assert (lines[-1].item_id, lines[-1].quantity, lines[-1].total_value) == (kitchen["molho_item"].id, Decimal(15000), Decimal("397.57"))
    assert {(line.reference_code, line.reason) for line in lines} == {
        (order["code"], "Produção: Molho de Tomate Rústico")
    }
    assert stored.real_missing_cost is False
    items = {
        row.item_id: (row.posted_total_value, row.posted_unit_cost)
        for row in await db_session.scalars(
            select(ProductionOrderItem).where(ProductionOrderItem.order_id == uuid.UUID(order["id"]))
        )
    }
    assert items == {
        kitchen["tomate"].id: (Decimal("360.00"), Decimal("0.008")),
        kitchen["cebola"].id: (Decimal("15.00"), Decimal("0.005")),
        kitchen["alho"].id: (Decimal("22.50"), Decimal("0.03")),
        kitchen["sal"].id: (Decimal("0.07"), Decimal("0.002")),
    }


async def test_a_lower_yield_raises_the_unit_cost(db_session, client, as_cook, order):
    """Case 02: the cost per liter absorbs the loss (document §4.2)."""
    response = await complete(client, order["id"], as_cook, "12")

    assert response.json()["data"]["yield_variance_percent"] == "-20.00"
    assert (await _stored(db_session, order)).real_unit_cost_base == Decimal("0.03313083")


async def test_a_higher_yield(client, as_cook, order):
    """Case 03."""
    response = await complete(client, order["id"], as_cook, "18")

    assert response.json()["data"]["yield_variance_percent"] == "20.00"


async def test_the_theoretical_cost_leaves_labor_and_losses_out(db_session, client, as_cook, kitchen, order):
    """Case 04: 72.00 + 3.00 + 4.50 + 0.01 = 79.51 for 3 L, each line rounded."""
    kitchen["molho"].labor_cost = Decimal("20.00")
    kitchen["molho"].losses_cost = Decimal("5.00")
    await db_session.flush()

    await complete(client, order["id"], as_cook)

    stored = await _stored(db_session, order)
    assert (stored.theoretical_unit_cost_base, stored.theoretical_cost, stored.theoretical_missing_cost) == (
        Decimal("0.02650333"),
        Decimal("397.55"),
        False,
    )


async def test_costs_follow_the_average_of_the_moment(db_session, client, as_cook, kitchen, order, add_movement):
    """Case 05: a purchase after the opening takes the Tomate average to 0.01."""
    await add_movement(
        kitchen["tomate"],
        movement_type="purchase",
        quantity="50000",
        total_value=Decimal("600.00"),
        unit_cost=Decimal("0.012"),
        average_cost_after=Decimal("0.01"),
    )

    await complete(client, order["id"], as_cook)

    stored = await _stored(db_session, order)
    tomate = await db_session.scalar(
        select(ProductionOrderItem).where(ProductionOrderItem.order_id == stored.id, ProductionOrderItem.item_id == kitchen["tomate"].id)
    )
    assert tomate.posted_total_value == Decimal("450.00")
    assert (stored.real_cost, stored.theoretical_cost) == (Decimal("487.57"), Decimal("487.55"))


async def test_completing_needs_no_stock(db_session, client, as_cook, kitchen, order, add_movement, make_item):
    """Production 20 · case 03: no Tomate left, and an item that never had a cost."""
    await add_movement(kitchen["tomate"], movement_type="stock_adjustment", quantity="-50000", average_cost_after=Decimal("0.008"))
    kitchen["alho"].is_active = True
    await db_session.execute(
        ProductionOrderItem.__table__.update()
        .where(ProductionOrderItem.order_id == uuid.UUID(order["id"]), ProductionOrderItem.item_id == kitchen["sal"].id)
        .values(item_id=(await make_item(name="Nunca comprado")).id)
    )
    before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    response = await complete(client, order["id"], as_cook)

    assert response.status_code == 200, response.text
    stored = await _stored(db_session, order)
    assert (stored.real_cost, stored.real_missing_cost) == (Decimal("397.50"), True)
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == before + 1
    assert await db_session.scalar(select(func.count()).select_from(StockReservation)) == 0


async def test_an_inactive_recipe_and_item_still_complete(db_session, client, as_cook, kitchen, order):
    """Case 07 (decisions 19 and 20)."""
    kitchen["molho"].is_active = False
    kitchen["alho"].is_active = False
    await db_session.flush()

    response = await complete(client, order["id"], as_cook)

    assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    "body",
    [
        {"actual_quantity": "0"},
        {"actual_quantity": "-1"},
        {"actual_quantity": "1.2345"},
        {"actual_quantity": 15},
        {"actual_quantity": "15", "notes": "x"},
    ],
)
async def test_an_invalid_yield_is_refused(client, as_cook, order, body):
    """Case 08."""
    response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json=body, headers=as_cook)

    assert response.status_code == 422


async def test_a_closed_order_is_not_pending(client, as_cook, kitchen, open_order, order):
    """Case 09: completed, then cancelled."""
    await complete(client, order["id"], as_cook)
    cancelled = await open_order(kitchen["massa"], "1")
    await client.post(
        f"{ORDERS_URL}/{cancelled['id']}/cancellation",
        json={"kind": "unused", "justification": "Ajuste de quantidade no planejamento"},
        headers=as_cook,
    )

    for order_id in (order["id"], cancelled["id"]):
        response = await complete(client, order_id, as_cook, "1")
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "ORDER_NOT_PENDING"


async def test_an_order_of_another_company_is_not_found(client, as_admin_b, order):
    """Case 10."""
    for order_id in (order["id"], str(uuid.uuid4())):
        response = await complete(client, order_id, as_admin_b)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"


@pytest.mark.parametrize("role", ["admin", "stockist"])
async def test_every_role_completes(client, headers_of, kitchen, role):
    """Case 11."""
    opened = await client.post(ORDERS_URL, json=selection((kitchen["massa"], "1")), headers=headers_of[role])

    response = await complete(client, opened.json()["data"][0]["id"], headers_of[role], "1")

    assert response.status_code == 200
