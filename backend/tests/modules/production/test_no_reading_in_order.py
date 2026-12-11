"""Production 22 · cases 13 to 17: no label is read inside an order (count decision 157; planning §15.3)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLabelUse
from src.modules.inventory.public import StockOrigin, StockReference
from tests.modules.inventory.label_helpers import read_in_order
from tests.modules.operational.conftest import API, PIN, counter_on_test_session, device_cookie, make_cook, make_device  # noqa: F401
from tests.modules.production.conftest import ORDERS_URL, error

pytestmark = pytest.mark.anyio

UNUSED = {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}


async def test_the_route_that_read_a_label_in_the_order_is_gone(db_session, client, as_admin, risoto, open_order):
    """Case 13."""
    order = await open_order(risoto["risoto"], "2")

    response = await client.post(
        f"{ORDERS_URL}/{order['id']}/label-uses", json={"lot_id": str(risoto["soon"].id), "portion_number": 1}, headers=as_admin
    )

    assert response.status_code == 404
    assert await db_session.scalar(select(func.count()).select_from(StockLabelUse)) == 0


async def test_the_batch_of_the_device_has_no_order(client, db_session, risoto, make_device, make_cook):  # noqa: F811
    """Case 14."""
    device, token = await make_device()
    cook = await make_cook("Bruno")
    body = {
        "operator_id": str(cook.id), "pin": PIN, "order_id": str(uuid.uuid4()),
        "operations": [{"kind": "use", "lot_id": str(risoto["soon"].id), "portion_number": 1}],
    }  # fmt: skip

    response = await client.post(f"{API}/labels/batch", json=body, headers=device_cookie(token))

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert await db_session.scalar(select(func.count()).select_from(StockLabelUse)) == 0


async def test_the_expiry_alerts_are_gone(client, as_admin):
    """Case 15."""
    listed = await client.get("/api/v1/production/expiry-alerts", headers=as_admin)
    seen = await client.post(f"/api/v1/production/expiry-alerts/{uuid.uuid4()}/seen", headers=as_admin)

    assert (listed.status_code, seen.status_code) == (404, 404)


async def test_an_old_order_that_had_readings_cancels_without_use(db_session, client, as_admin, count_ctx, risoto, open_order):
    """Case 16: the old readings stay in the ledger and no longer hold the cancellation."""
    order = await open_order(risoto["risoto"], "2")
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.UUID(order["id"]), code=order["code"])
    await read_in_order(db_session, count_ctx, risoto["soon"], 1, reference)

    response = await client.post(f"{ORDERS_URL}/{order['id']}/cancellation", json=UNUSED, headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["cancel_kind"] == "unused"


async def test_the_detail_has_no_label_uses(client, as_admin, count_ctx, db_session, risoto, open_order):
    """Case 17: pending and with an old reading, and closed."""
    order = await open_order(risoto["risoto"], "2")
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.UUID(order["id"]), code=order["code"])
    await read_in_order(db_session, count_ctx, risoto["soon"], 1, reference)

    pending = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]
    await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "2", "labels_read": True}, headers=as_admin)
    completed = (await client.get(f"{ORDERS_URL}/{order['id']}", headers=as_admin)).json()["data"]

    for data in (pending, completed):
        assert "label_uses" not in data
