"""Completion with the lot (Production 07 · cases 09 to 26; decisions 43, 46, 54, 59 and 73)."""

from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLot, StockLotPortion, StockSeparation
from tests.modules.inventory.conftest import assert_lot_invariants
from tests.modules.production.conftest import ORDERS_URL, error

pytestmark = pytest.mark.anyio


@pytest.fixture
def complete(client, as_admin):
    async def post(order: dict, quantity: str, **fields):
        return await client.post(
            f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": quantity} | fields, headers=as_admin
        )

    return post


async def _lot(db_session, code: str) -> StockLot:
    return await db_session.scalar(select(StockLot).where(StockLot.code == code))


async def _portions(db_session, lot) -> list[tuple[int, str, Decimal]]:
    rows = await db_session.scalars(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id).order_by(StockLotPortion.number))
    return [(p.number, p.kind, p.quantity) for p in rows]


async def test_without_mode_nor_portioning_first_mode_and_whole_lot(db_session, open_order, complete, kitchen):
    """Production 07 · case 09."""
    order = await open_order(kitchen["molho"], "3")

    response = await complete(order, "2.8")

    assert response.status_code == 200, response.text
    lot = response.json()["data"]["lot"]
    assert (lot["code"], lot["label_count"], lot["balance"], lot["conservation_mode"]["shelf_life"]["hours"]) == (
        order["code"],
        1,
        "2.800",
        72,
    )
    assert await _portions(db_session, await _lot(db_session, order["code"])) == [(1, "whole", Decimal("2800.0000"))]


async def test_another_copied_mode_sets_the_expiry(db_session, open_order, complete, risoto, separate_for):
    """Production 07 · case 10."""
    await separate_for(lot=risoto["later"], quantity="1")
    order = await open_order(risoto["risoto"], "2")

    response = await complete(order, "2", conservation_mode_id=str(risoto["frozen"].id))

    lot = await _lot(db_session, order["code"])
    assert lot.expires_at == min(lot.produced_at + timedelta(hours=720), risoto["later"].expires_at)
    assert response.json()["data"]["lot"]["conservation_mode"]["name"] == "Congelado"


async def test_mode_out_of_the_copied_ones(open_order, complete, kitchen, make_conservation_mode):
    """Production 07 · case 11."""
    other = await make_conservation_mode(name="Quente", default_hours=4, max_hours=6)
    order = await open_order(kitchen["molho"], "3")

    response = await complete(order, "3", conservation_mode_id=str(other.id))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422,
        "CONSERVATION_MODE_NOT_ALLOWED",
        "conservation_mode_id",
    )


async def test_four_portions_of_two_liters_in_nine_and_a_half(db_session, open_order, complete, kitchen):
    """Production 07 · case 12."""
    order = await open_order(kitchen["molho"], "9")

    response = await complete(order, "9.5", portioning={"kind": "portions", "portion_quantity": "2", "portion_unit": "l", "portion_count": 4})

    assert response.status_code == 200, response.text
    assert await _portions(db_session, await _lot(db_session, order["code"])) == [
        (1, "portion", Decimal("2000.0000")),
        (2, "portion", Decimal("2000.0000")),
        (3, "portion", Decimal("2000.0000")),
        (4, "portion", Decimal("2000.0000")),
        (5, "remainder", Decimal("1500.0000")),
    ]
    assert response.json()["data"]["lot"]["label_count"] == 5


async def test_portion_in_ml_of_an_order_in_liters(db_session, open_order, complete, kitchen):
    """Production 07 · case 13."""
    order = await open_order(kitchen["molho"], "3")

    response = await complete(order, "3", portioning={"kind": "portions", "portion_quantity": "500", "portion_unit": "ml", "portion_count": 6})

    assert response.status_code == 200, response.text
    lot = await _lot(db_session, order["code"])
    assert (lot.portion_quantity, lot.portion_count, lot.remainder_quantity) == (Decimal(500), 6, None)


async def test_portion_in_kg_of_an_order_in_liters(open_order, complete, kitchen):
    """Production 07 · case 14."""
    order = await open_order(kitchen["molho"], "3")

    response = await complete(order, "3", portioning={"kind": "portions", "portion_quantity": "1", "portion_unit": "kg", "portion_count": 2})

    assert (response.status_code, error(response)["code"], error(response)["message"], error(response)["field"]) == (
        422,
        "PORTION_UNIT_NOT_COMPATIBLE",
        "Use uma medida da mesma grandeza (L ou ml).",
        "portioning.portion_unit",
    )


async def test_portions_above_the_real_yield(open_order, complete, kitchen):
    """Production 07 · case 15."""
    order = await open_order(kitchen["molho"], "9")

    response = await complete(order, "9.5", portioning={"kind": "portions", "portion_quantity": "3", "portion_unit": "l", "portion_count": 4})

    assert (response.status_code, error(response)["code"], error(response)["message"]) == (
        422,
        "PORTIONING_EXCEEDS_YIELD",
        "4 porções de 3 L passam do rendimento de 9,5 L.",
    )


async def test_fifty_portions_and_a_remainder_are_fifty_one_labels(open_order, complete, kitchen):
    """Production 07 · case 16."""
    order = await open_order(kitchen["molho"], "6")

    response = await complete(order, "6", portioning={"kind": "portions", "portion_quantity": "100", "portion_unit": "ml", "portion_count": 50})

    assert (response.status_code, error(response)["code"]) == (422, "LABEL_LIMIT_EXCEEDED")


async def test_portion_not_exact_in_the_base(open_order, complete, kitchen):
    """Production 07 · case 17."""
    order = await open_order(kitchen["molho"], "3")

    in_liters = await complete(order, "3", portioning={"kind": "portions", "portion_quantity": "0.0005", "portion_unit": "l", "portion_count": 2})
    in_ml = await complete(order, "3", portioning={"kind": "portions", "portion_quantity": "0.5", "portion_unit": "ml", "portion_count": 2})

    assert (in_liters.status_code, error(in_liters)["code"]) == (422, "VALIDATION_ERROR")
    assert (in_ml.status_code, error(in_ml)["code"]) == (422, "VALIDATION_ERROR")


async def test_semi_prepared_without_separated_is_refused(db_session, client, as_admin, open_order, complete, risoto):
    """Production 07 · case 18."""
    order = await open_order(risoto["risoto"], "2")

    response = await complete(order, "2")

    assert response.status_code == 409
    body = error(response)
    assert (body["code"], body["message"]) == ("SEPARATED_STOCK_INSUFFICIENT", "Separe os semi-preparados antes de concluir.")
    assert [detail["message"] for detail in body["details"]] == ["Caldo de Frango: faltam 1 L separados"]
    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]
    assert detail["status"] == "pending"
    assert await _lot(db_session, order["code"]) is None


async def test_separated_consumed_by_pvps_and_portions_used(db_session, client, as_admin, open_order, complete, risoto, separate_for):
    """Production 07 · case 19: 0.3 L "Sem lote" + 0.7 L of OP-050 (the whole label)."""
    await separate_for(item=risoto["caldo"], quantity="0.3")
    await separate_for(lot=risoto["soon"], quantity="0.7")
    order = await open_order(risoto["risoto"], "2")

    response = await complete(order, "2")

    assert response.status_code == 200, response.text
    left = await db_session.scalar(
        select(StockSeparation).where(StockSeparation.item_id == risoto["caldo"].id, StockSeparation.status == "active")
    )
    assert left is None
    soon = (await client.get(f"/api/v1/inventory/lots/{risoto['soon'].id}", headers=as_admin)).json()["data"]
    assert (soon["balance"], soon["separated_quantity"], soon["portions"][0]["status"]) == ("1.300", "0.000", "used")
    await assert_lot_invariants(db_session, risoto["caldo"])


async def test_a_consumed_lot_that_expires_first_limits_the_expiry(open_order, complete, risoto, separate_for):
    """Production 07 · case 20 (decision 54)."""
    await separate_for(lot=risoto["soon"], quantity="1")
    order = await open_order(risoto["risoto"], "2")

    response = await complete(order, "2")

    lot = response.json()["data"]["lot"]
    assert lot["limited_by"]["code"] == "OP-2026-050"
    assert lot["limited_by"]["item_name"] == "Caldo de Frango"
    assert lot["expires_at"] == lot["limited_by"]["expires_at"]


async def test_separated_unlotted_marks_origin_unlotted(open_order, complete, risoto, separate_for):
    """Production 07 · case 21."""
    await separate_for(item=risoto["caldo"], quantity="0.5")
    await separate_for(lot=risoto["later"], quantity="0.5")
    order = await open_order(risoto["risoto"], "2")

    response = await complete(order, "2")

    assert response.json()["data"]["lot"]["origin_unlotted"] is True


async def test_lot_has_the_order_code_and_the_order_keeps_its_id(db_session, open_order, complete, kitchen):
    """Production 07 · case 22 (decision 43)."""
    order = await open_order(kitchen["molho"], "3")

    await complete(order, "3")

    from src.modules.production.database.model import ProductionOrder

    row = await db_session.scalar(select(ProductionOrder).where(ProductionOrder.code_number == int(order["code"][-3:])))
    lot = await _lot(db_session, order["code"])
    assert (row.lot_id, row.portioning, row.conservation_mode_id) == (lot.id, "whole", lot.conservation_mode_id)


async def test_completion_response_brings_the_lot(open_order, complete, kitchen):
    """Production 07 · case 23."""
    order = await open_order(kitchen["molho"], "3")

    data = (await complete(order, "3")).json()["data"]

    assert set(data["lot"]) == {
        "id",
        "code",
        "expires_at",
        "status",
        "conservation_mode",
        "label_count",
        "balance",
        "limited_by",
        "origin_unlotted",
    }
    assert data["lot"]["status"] == "valid"


async def test_order_loss_takes_the_separated_first(db_session, client, as_admin, open_order, risoto, separate_for):
    """Production 07 · case 24 (decision 73): 1 L = 0.6 L separated of OP-051 + 0.4 L stored by the loss order."""
    order = await open_order(risoto["risoto"], "2")
    await separate_for(lot=risoto["later"], quantity="0.6")

    response = await client.post(
        f"{ORDERS_URL}/{order['id']}/cancellation",
        json={"kind": "loss", "category": "burn", "justification": "Queimou no fogão industrial"},
        headers=as_admin,
    )

    assert response.status_code == 200, response.text
    later = (await client.get(f"/api/v1/inventory/lots/{risoto['later'].id}", headers=as_admin)).json()["data"]
    assert later["separated_quantity"] == "0.000"
    await assert_lot_invariants(db_session, risoto["caldo"])


async def test_cancelling_without_use_leaves_the_separated(client, as_admin, open_order, risoto, separate_for):
    """Production 07 · case 25."""
    order = await open_order(risoto["risoto"], "2")
    await separate_for(lot=risoto["later"], quantity="1")

    await client.post(
        f"{ORDERS_URL}/{order['id']}/cancellation",
        json={"kind": "unused", "justification": "Mudança no cardápio do dia"},
        headers=as_admin,
    )

    later = (await client.get(f"/api/v1/inventory/lots/{risoto['later'].id}", headers=as_admin)).json()["data"]
    assert later["separated_quantity"] == "1.000"


async def test_raw_items_still_answer_insufficient_stock(db_session, open_order, complete, kitchen, add_movement):
    """Production 07 · case 26."""
    order = await open_order(kitchen["molho"], "3")
    await add_movement(kitchen["tomate"], movement_type="waste", quantity="-45000", total_value=Decimal("-360.00"), unit_cost=Decimal("0.008"), average_cost_after=Decimal("0.008"))

    response = await complete(order, "3")

    assert (response.status_code, error(response)["code"]) == (409, "INSUFFICIENT_STOCK")
