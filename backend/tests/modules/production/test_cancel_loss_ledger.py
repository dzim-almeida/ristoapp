"""Production 22 · cases 07 to 12: cancelling with a loss writes the raw items of the recipe in the ledger,
up to the balance each has, and tells what was missing (count decision 158)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockMovement
from src.modules.production.database.model import ProductionOrder
from tests.modules.inventory.conftest import ADMIN_PASSWORD
from tests.modules.operational.conftest import API, PIN, counter_on_test_session, device_cookie, make_cook, make_device  # noqa: F401
from tests.modules.production.conftest import ORDERS_URL, error

pytestmark = pytest.mark.anyio

LOSS = {"kind": "loss", "category": "prep_error", "justification": "Molho queimou no fundo da panela"}


def cancel(client, order: dict, headers, body: dict = LOSS):
    return client.post(f"{ORDERS_URL}/{order['id']}/cancellation", json=body, headers=headers)


async def _wastes(db_session, order: dict) -> list[StockMovement]:
    rows = await db_session.scalars(
        select(StockMovement)
        .where(StockMovement.reference_id == uuid.UUID(order["id"]), StockMovement.movement_type == "waste")
        .order_by(StockMovement.entry_number)
    )
    return list(rows)


async def _stored(db_session, order: dict) -> ProductionOrder:
    stored = await db_session.get(ProductionOrder, uuid.UUID(order["id"]), populate_existing=True)
    assert stored is not None
    return stored


async def _drain(add_movement, item, quantity: int, cost: str = "0.008") -> None:
    """Take `quantity` (base unit) out of the item, at its average."""
    await add_movement(
        item, movement_type="waste", quantity=f"-{quantity}", total_value=-(Decimal(quantity) * Decimal(cost)).quantize(Decimal("0.01")),
        unit_cost=Decimal(cost), average_cost_after=Decimal(cost),
    )  # fmt: skip


@pytest.fixture
async def order(kitchen, open_order) -> dict:
    """Molho 15 L: Tomate 45 kg, Cebola 3 kg, Alho 750 g, Sal 35 g."""
    return await open_order(kitchen["molho"], "15")


async def test_the_raw_items_leave_the_ledger_when_there_is_balance(db_session, client, as_admin, kitchen, order):
    """Case 07: the whole recipe has balance."""
    response = await cancel(client, order, as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["cancel_kind"], data["loss_short"]) == ("cancelled", "loss", [])
    wastes = await _wastes(db_session, order)
    assert {(line.item_id, line.quantity) for line in wastes} == {
        (kitchen["tomate"].id, Decimal(-45000)), (kitchen["cebola"].id, Decimal(-3000)),
        (kitchen["alho"].id, Decimal(-750)), (kitchen["sal"].id, Decimal(-35)),
    }  # fmt: skip
    assert {(line.origin, line.reference_code, line.notes) for line in wastes} == {
        ("production", order["code"], "Molho queimou no fundo da panela")
    }
    stored = await _stored(db_session, order)
    assert stored.loss_cost == sum((-line.total_value for line in wastes), Decimal(0)) == Decimal("397.57")
    assert (stored.loss_category, stored.loss_short_item_ids) == ("prep_error", [])


async def test_the_loss_goes_up_to_the_balance_and_names_what_is_missing(db_session, client, as_admin, add_movement, kitchen, order):
    """Case 08: the Tomate has 2 kg of the 45 kg."""
    await _drain(add_movement, kitchen["tomate"], 48000)

    response = await cancel(client, order, as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert [item["name"] for item in data["loss_short"]] == ["Tomate Italiano"]
    tomate = next(line for line in await _wastes(db_session, order) if line.item_id == kitchen["tomate"].id)
    assert tomate.quantity == Decimal(-2000)
    stored = await _stored(db_session, order)
    assert stored.loss_cost == Decimal("53.57")  # 2 kg of Tomate + the three others, as written
    assert stored.loss_short_item_ids == [str(kitchen["tomate"].id)]
    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]
    assert [item["name"] for item in detail["loss_short"]] == ["Tomate Italiano"]


async def test_without_balance_nothing_is_written_for_the_item(db_session, client, as_admin, add_movement, kitchen, order):
    """Case 09."""
    await _drain(add_movement, kitchen["tomate"], 50000)

    response = await cancel(client, order, as_admin)

    assert response.status_code == 200, response.text
    assert [item["name"] for item in response.json()["data"]["loss_short"]] == ["Tomate Italiano"]
    assert kitchen["tomate"].id not in {line.item_id for line in await _wastes(db_session, order)}
    assert len(await _wastes(db_session, order)) == 3


async def test_the_semi_prepared_item_does_not_leave(db_session, client, as_admin, risoto, open_order):
    """Case 10: it leaves by the reading of its label, outside the order."""
    order = await open_order(risoto["risoto"], "2")

    response = await cancel(client, order, as_admin)

    assert response.status_code == 200, response.text
    assert {line.item_id for line in await _wastes(db_session, order)} == {risoto["tomate"].id}
    on_caldo = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == risoto["caldo"].id, StockMovement.reference_id == uuid.UUID(order["id"]))
    )
    assert list(on_caldo) == []
    assert response.json()["data"]["loss_short"] == []


async def test_the_device_cancels_with_the_pin(client, db_session, add_movement, kitchen, order, make_device, make_cook):  # noqa: F811
    """Case 11: the same, with the device on the lines."""
    await _drain(add_movement, kitchen["tomate"], 48000)
    device, token = await make_device()
    cook = await make_cook("Bruno")
    body = LOSS | {"operator_id": str(cook.id), "pin": PIN}

    response = await client.post(f"{API}/production/orders/{order['id']}/cancellation", json=body, headers=device_cookie(token))

    assert response.status_code == 200, response.text
    assert [item["name"] for item in response.json()["data"]["loss_short"]] == ["Tomate Italiano"]
    wastes = await _wastes(db_session, order)
    assert len(wastes) == 4 and {line.device_id for line in wastes} == {str(device.id)}
    assert {line.created_by for line in wastes} == {cook.id}
    assert (await _stored(db_session, order)).closed_device_id == device.id


async def test_the_loss_line_of_an_order_is_not_reversible(client, db_session, as_admin, admin_password, order):
    """Case 12."""
    await cancel(client, order, as_admin)
    [first, *_] = await _wastes(db_session, order)

    response = await client.post(
        f"/api/v1/inventory/movements/{first.id}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Perda lançada por engano"},
        headers=admin_password["headers"],
    )

    assert (response.status_code, error(response)["code"]) == (409, "PRODUCTION_MOVEMENT_NOT_REVERSIBLE")
