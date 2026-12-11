"""Production 22 · cases 01 to 06: completing an order with the check "labels read" (count decisions
156 and 157). The check is a statement: the completion reads no label."""

import uuid
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLot, StockMovement
from src.modules.production.database.model import ProductionOrder
from tests.modules.operational.conftest import API, PIN, counter_on_test_session, device_cookie, make_cook, make_device  # noqa: F401
from tests.modules.production.conftest import ORDERS_URL, error

pytestmark = pytest.mark.anyio

READ_URL = "/api/v1/inventory/label-uses"


async def _complete(client, headers, order: dict, **body):
    return await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "2"} | body, headers=headers)


async def _stored(db_session, order: dict) -> ProductionOrder:
    stored = await db_session.get(ProductionOrder, uuid.UUID(order["id"]), populate_existing=True)
    assert stored is not None
    return stored


async def _outputs(db_session, order: dict) -> int:
    return await db_session.scalar(
        select(func.count())
        .select_from(StockMovement)
        .where(StockMovement.reference_id == uuid.UUID(order["id"]), StockMovement.movement_type == "production_output")
    )


async def test_a_recipe_with_a_semi_prepared_item_needs_the_check(db_session, client, as_admin, risoto, open_order):
    """Case 01."""
    order = await open_order(risoto["risoto"], "2")

    for body in ({}, {"labels_read": False}):
        response = await _complete(client, as_admin, order, **body)

        assert (response.status_code, error(response)["code"]) == (422, "LABELS_READ_REQUIRED")
        assert error(response)["message"] == "Confirme que as etiquetas dos semi-preparados usados foram lidas."
    stored = await _stored(db_session, order)
    assert (stored.status, stored.labels_read_confirmed, stored.lot_id) == ("pending", None, None)
    assert await _outputs(db_session, order) == 0
    assert await db_session.scalar(select(func.count()).select_from(StockLot).where(StockLot.code == order["code"])) == 0


async def test_with_the_check_it_completes_and_shows_it(db_session, client, as_admin, risoto, open_order):
    """Case 02: the lot and the Entrada as before."""
    order = await open_order(risoto["risoto"], "2")

    response = await _complete(client, as_admin, order, labels_read=True)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["labels_read_confirmed"], data["lot"]["code"]) == ("completed", True, order["code"])
    assert await _outputs(db_session, order) == 1
    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]
    assert (detail["labels_read_confirmed"], detail["lot"]["code"]) == (True, order["code"])
    assert (await _stored(db_session, order)).labels_read_confirmed is True


async def test_a_recipe_with_raw_items_only_has_no_check(db_session, client, as_admin, kitchen, open_order):
    """Case 03."""
    order = await open_order(kitchen["molho"], "3")

    response = await _complete(client, as_admin, order, actual_quantity="3")

    assert response.status_code == 200, response.text
    assert response.json()["data"]["labels_read_confirmed"] is None
    detail = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]
    assert detail["labels_read_confirmed"] is None
    assert (await _stored(db_session, order)).labels_read_confirmed is None


async def test_the_device_completes_with_the_pin_and_the_check(client, db_session, as_admin, risoto, open_order, make_device, make_cook):  # noqa: F811
    """Case 04."""
    device, token = await make_device()
    cook = await make_cook("Bruno")
    order = await open_order(risoto["risoto"], "2")
    url = f"{API}/production/orders/{order['id']}/completion"
    who = {"operator_id": str(cook.id), "pin": PIN}

    refused = await client.post(url, json={"actual_quantity": "2"} | who, headers=device_cookie(token))
    response = await client.post(url, json={"actual_quantity": "2", "labels_read": True} | who, headers=device_cookie(token))

    assert (refused.status_code, error(refused)["code"]) == (422, "LABELS_READ_REQUIRED")
    assert response.status_code == 200, response.text
    stored = await _stored(db_session, order)
    assert (stored.status, stored.labels_read_confirmed, stored.closed_device_id) == ("completed", True, device.id)


async def test_a_lot_read_before_that_expires_first_does_not_limit_the_new_one(db_session, client, as_admin, risoto, open_order):
    """Case 05 (156): the expiry is the mode's, even with a reading of a lot that expires before."""
    order = await open_order(risoto["risoto"], "2")
    read = await client.post(READ_URL, json={"lot_id": str(risoto["soon"].id), "portion_number": 1}, headers=as_admin)
    assert read.status_code == 201, read.text

    response = await _complete(client, as_admin, order, labels_read=True)

    assert response.status_code == 200, response.text
    lot = await db_session.scalar(select(StockLot).where(StockLot.code == order["code"]))
    assert lot.expires_at == lot.produced_at + timedelta(hours=72)
    assert lot.expires_at > risoto["soon"].expires_at
    assert (lot.limited_by_lot_id, response.json()["data"]["lot"]["limited_by"]) == (None, None)


async def test_a_new_lot_has_no_unknown_origin_and_no_inputs(db_session, client, as_admin, risoto, open_order):
    """Case 06: nothing was read in the order, even with a semi-prepared item without any reading."""
    order = await open_order(risoto["risoto"], "2")

    response = await _complete(client, as_admin, order, labels_read=True)

    lot = response.json()["data"]["lot"]
    assert (lot["origin_unlotted"], lot["origin_corrected"], lot["limited_by"]) == (False, False, None)
    stored = await db_session.scalar(select(StockLot).where(StockLot.code == order["code"]))
    assert stored.origin_unlotted is False
    inputs = await client.get(f"/api/v1/inventory/lots/{lot['id']}/inputs", headers=as_admin)
    assert (inputs.status_code, inputs.json()["data"]) == (200, [])
