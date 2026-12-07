"""Operational 09: the batch of labels of the device, PIN at the end, all or nothing (cases 01, 02, 04, 05, 07 to 09).
Inventory 38 left only readings in the batch (count decision 151): returns and leftovers are refused."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLabelUse, StockMovement
from tests.modules.operational.conftest import API, ORDERS_URL, PIN, device_cookie, error

pytestmark = pytest.mark.anyio

BATCH_URL = f"{API}/labels/batch"


@pytest.fixture
async def device(make_device):
    return await make_device()


@pytest.fixture
def as_device(device) -> dict[str, str]:
    return device_cookie(device[1])


@pytest.fixture
async def bruno(make_cook):
    return await make_cook("Bruno")


@pytest.fixture
async def portioned(kitchen, make_lot):
    return await make_lot(kitchen["molho_item"], code="OP-2026-401", quantity=6000, portions=(3, "2000"))


@pytest.fixture
async def whole(kitchen, make_lot):
    return await make_lot(kitchen["molho_item"], code="OP-2026-402", quantity=5000)


def use(lot, number: int = 1, **extra) -> dict:
    return {"kind": "use", "lot_id": str(lot.id), "portion_number": number} | extra


def batch(client, headers, operator, operations: list[dict], *, pin: str = PIN, **extra):
    body = {"operator_id": str(operator.id), "pin": pin, "operations": operations} | extra
    return client.post(BATCH_URL, json=body, headers=headers)


async def results(client, headers, operator, operations: list[dict], **extra) -> list[dict]:
    response = await batch(client, headers, operator, operations, **extra)
    assert response.status_code == 201, response.text
    return response.json()["data"]["results"]


async def uses_count(session) -> int:
    return await session.scalar(select(func.count()).select_from(StockLabelUse))


async def test_readings(client, db_session, device, as_device, bruno, portioned, whole):
    """Case 01: a portion and a whole pot, each read whole."""
    done = await results(client, as_device, bruno, [use(portioned, 2), use(whole, 1)])

    assert [row["kind"] for row in done] == ["use", "use"]
    assert (done[0]["use"]["portion_number"], done[0]["use"]["quantity"], done[1]["use"]["quantity"]) == (2, "2.000", "5.000")
    lines = list(await db_session.scalars(select(StockMovement).where(StockMovement.device_id == str(device[0].id))))
    assert sorted(line.movement_type for line in lines) == ["label_use", "label_use"]
    assert {(line.created_by, line.actor_name) for line in lines} == {(bruno.id, "Bruno")}


async def test_the_batch_has_no_order(client, db_session, as_device, as_admin, bruno, kitchen, portioned):
    """Case 02 (revised by Production 22; count decision 157): no reading is made inside an order."""
    opened = await client.post(ORDERS_URL, json={"lines": [{"recipe_id": str(kitchen["molho"].id), "quantity": "15"}]}, headers=as_admin)
    order_id = opened.json()["data"][0]["id"]

    response = await batch(client, as_device, bruno, [use(portioned, 1)], order_id=order_id)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert await uses_count(db_session) == 0
    assert await db_session.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.reference_id == uuid.UUID(order_id))) == 0


async def test_all_or_nothing(client, db_session, device, as_device, bruno, portioned):
    """Case 04: the second reading of the same label is refused, and the first one is not kept."""
    response = await batch(client, as_device, bruno, [use(portioned, 1), use(portioned, 1)])

    assert (response.status_code, error(response)["code"]) == (409, "LABEL_ALREADY_USED")
    assert error(response)["details"][0]["field"] == "operations.1"
    assert await uses_count(db_session) == 0
    assert await db_session.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.device_id == str(device[0].id))) == 0


async def test_a_wrong_pin(client, db_session, as_device, bruno, portioned):
    """Case 05."""
    response = await batch(client, as_device, bruno, [use(portioned, 1)], pin="0000")

    assert (response.status_code, error(response)["code"]) == (403, "INVALID_PIN")
    assert await uses_count(db_session) == 0


@pytest.mark.parametrize(
    "operation",
    [
        pytest.param({"kind": "return", "use_id": str(uuid.uuid4())}, id="return"),
        pytest.param({"kind": "leftover", "use_id": str(uuid.uuid4()), "quantity": "0.5"}, id="leftover"),
        pytest.param({"kind": "leftover", "use_index": 0, "quantity": "0.5"}, id="leftover-by-index"),
    ],
)
async def test_returns_and_leftovers_are_refused(client, db_session, as_device, bruno, portioned, operation):
    """Inventory 38 case 08."""
    response = await batch(client, as_device, bruno, [use(portioned, 1), operation])

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert await uses_count(db_session) == 0


@pytest.mark.parametrize(
    "operations",
    [
        pytest.param([], id="empty"),
        pytest.param("many", id="51"),
        pytest.param([{"kind": "separate", "lot_id": str(uuid.uuid4())}], id="unknown-kind"),
        pytest.param([{"kind": "use", "lot_id": str(uuid.uuid4()), "portion_number": 1, "quantity": "1"}], id="quantity"),
        pytest.param([{"kind": "use", "lot_id": str(uuid.uuid4()), "portion_number": 1, "corrects_use_id": str(uuid.uuid4())}], id="correction"),
    ],
)
async def test_invalid_bodies(client, as_device, bruno, portioned, operations):
    """Case 07."""
    if operations == "many":
        operations = [use(portioned, 1)] * 51

    assert (await batch(client, as_device, bruno, operations)).status_code == 422


async def test_reading_a_label(client, as_device, portioned, whole, make_item, make_category, make_lot, company_b):
    """Case 08."""
    category = await make_category(company_b, name="Molhos B")
    other_item = await make_item(company_b, category, name="Molho B", kind="semi_prepared", base_unit="ml", unit="l")
    other_lot = await make_lot(other_item, code="OP-2026-403", quantity=1000, portions=(1, "1000"))
    url = f"{API}/inventory/labels"
    by_qr = await client.get(url, params={"lot_id": str(portioned.id), "portion_number": 2}, headers=as_device)
    of_whole = await client.get(url, params={"lot_id": str(whole.id), "portion_number": 1}, headers=as_device)
    other = await client.get(url, params={"lot_id": str(other_lot.id), "portion_number": 1}, headers=as_device)

    assert (by_qr.status_code, by_qr.json()["data"]["portion_number"], by_qr.json()["data"]["quantity"]) == (200, 2, "2.000")
    assert of_whole.json()["data"]["quantity"] is None
    assert other.status_code == 404


async def test_typed_code_is_the_admins_on_the_device(client, as_device, as_admin, as_stockist, as_cook, portioned):
    """Decision 168 (Inventory 42, Revision 4): the device is a cook profile and never an admin, so a typed label or
    lot code is refused with 403 and nothing of the label; the reading by QR stays open. The user tokens of the app
    do not open the device routes at all (decision 52), so no admin reaches them either."""
    labels, lots = f"{API}/inventory/labels", f"{API}/inventory/lots/by-code"
    by_qr = {"lot_id": str(portioned.id), "portion_number": 2}

    for refused in (
        await client.get(labels, params={"code": "OP-2026-401-2"}, headers=as_device),
        await client.get(lots, params={"code": "OP-2026-401"}, headers=as_device),
    ):
        assert (refused.status_code, error(refused)["code"]) == (403, "FORBIDDEN_ROLE")
        assert "OP-2026-401" not in refused.text

    assert (await client.get(labels, params=by_qr, headers=as_device)).status_code == 200
    for name, headers in (("admin", as_admin), ("stockist", as_stockist), ("cook", as_cook)):
        for url, params in ((labels, {"code": "OP-2026-401-2"}), (lots, {"code": "OP-2026-401"})):
            assert (await client.get(url, params=params, headers=headers)).status_code == 401, (name, url)


async def test_without_the_device(client, bruno, portioned):
    """Case 09."""
    client.cookies.clear()
    assert (await batch(client, {}, bruno, [use(portioned, 1)])).status_code == 401
