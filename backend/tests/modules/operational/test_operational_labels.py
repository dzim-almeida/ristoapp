"""Operational 09: the batch of labels of the device, PIN at the end, all or nothing (cases 01 to 09)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockLabelUse, StockMovement
from tests.modules.inventory.test_label_return_api import age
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


async def test_readings_and_a_return(client, db_session, device, as_device, bruno, portioned, whole):
    """Case 01."""
    [earlier] = await results(client, as_device, bruno, [use(portioned, 1)])

    done = await results(
        client, as_device, bruno,
        [use(portioned, 2), use(whole, 1, quantity="1.5"), {"kind": "return", "use_id": earlier["use"]["id"]}],
    )  # fmt: skip

    assert [row["kind"] for row in done] == ["use", "use", "return"]
    assert (done[0]["use"]["portion_number"], done[1]["use"]["quantity"], done[2]["use"]["returned_quantity"]) == (2, "1.500", "2.000")
    lines = list(await db_session.scalars(select(StockMovement).where(StockMovement.device_id == str(device[0].id))))
    assert sorted(line.movement_type for line in lines) == ["label_return", "label_use", "label_use", "label_use"]
    assert {(line.created_by, line.actor_name) for line in lines} == {(bruno.id, "Bruno")}


async def test_inside_an_order(client, db_session, as_device, as_admin, bruno, kitchen, portioned):
    """Case 02."""
    opened = await client.post(ORDERS_URL, json={"lines": [{"recipe_id": str(kitchen["molho"].id), "quantity": "15"}]}, headers=as_admin)
    order_id = opened.json()["data"][0]["id"]

    [read] = await results(client, as_device, bruno, [use(portioned, 1)], order_id=order_id)

    assert read["use"]["reference"]["id"] == order_id
    line = await db_session.scalar(select(StockMovement).where(StockMovement.reference_id == uuid.UUID(order_id)))
    assert (line.movement_type, line.actor_name) == ("production_use", "Bruno")


async def test_a_leftover(client, as_device, bruno, portioned):
    """Case 03."""
    [read] = await results(client, as_device, bruno, [use(portioned, 1)])

    [leftover] = await results(client, as_device, bruno, [{"kind": "leftover", "use_id": read["use"]["id"], "quantity": "0.5"}])

    assert (leftover["kind"], leftover["portion"]["status"], leftover["portion"]["quantity"]) == ("leftover", "label_pending", "0.500")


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


async def test_a_late_return(client, db_session, as_device, bruno, portioned):
    """Case 06: past 12 hours only the admin returns, and never on the device."""
    [read] = await results(client, as_device, bruno, [use(portioned, 1)])
    await age(db_session, read["use"], 13)

    response = await batch(client, as_device, bruno, [{"kind": "return", "use_id": read["use"]["id"]}])

    assert (error(response)["code"], error(response)["details"][0]["field"]) == ("LABEL_RETURN_EXPIRED", "operations.0")


@pytest.mark.parametrize(
    "operations",
    [
        pytest.param([], id="empty"),
        pytest.param("many", id="51"),
        pytest.param([{"kind": "separate", "lot_id": str(uuid.uuid4())}], id="unknown-kind"),
        pytest.param([{"kind": "return", "use_id": str(uuid.uuid4()), "password": "x"}], id="password"),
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
    code = by_qr.json()["data"]["label_code"]
    by_code = await client.get(url, params={"code": code}, headers=as_device)
    of_whole = await client.get(url, params={"lot_id": str(whole.id), "portion_number": 1}, headers=as_device)
    other = await client.get(url, params={"lot_id": str(other_lot.id), "portion_number": 1}, headers=as_device)

    assert (by_qr.status_code, by_code.json()["data"]["portion_number"], by_qr.json()["data"]["quantity"]) == (200, 2, "2.000")
    assert (of_whole.json()["data"]["quantity"], of_whole.json()["data"]["needs_quantity"]) == (None, True)
    assert other.status_code == 404


async def test_without_the_device(client, bruno, portioned):
    """Case 09."""
    client.cookies.clear()
    assert (await batch(client, {}, bruno, [use(portioned, 1)])).status_code == 401


# Operational 11: the leftover of a reading of the same batch, by its index (cases 16 to 21)


def leftover_of(index: int, quantity: str = "0.5", **extra) -> dict:
    return {"kind": "leftover", "use_index": index, "quantity": quantity} | extra


async def test_a_leftover_by_index(client, as_device, bruno, portioned):
    """Case 16."""
    done = await results(client, as_device, bruno, [use(portioned, 3), leftover_of(0)])

    assert [row["kind"] for row in done] == ["use", "leftover"]
    assert done[1]["use"]["id"] == done[0]["use"]["id"]
    assert (done[1]["use"]["returned_quantity"], done[1]["use"]["can_label_leftover"]) == ("0.500", False)
    assert (done[1]["portion"]["status"], done[1]["portion"]["quantity"]) == ("label_pending", "0.500")


async def test_a_refused_leftover_undoes_the_reading(client, db_session, as_device, bruno, portioned):
    """Case 17."""
    response = await batch(client, as_device, bruno, [use(portioned, 3), leftover_of(0, "3")])

    assert (response.status_code, error(response)["code"]) == (422, "LABEL_LEFTOVER_INVALID")
    assert error(response)["details"][0]["field"] == "operations.1"
    assert await uses_count(db_session) == 0


@pytest.mark.parametrize(
    ("operations", "field"),
    [
        pytest.param(lambda lot: [use(lot, 1), leftover_of(1)], "operations.1.use_index", id="itself"),
        pytest.param(lambda lot: [use(lot, 1), leftover_of(2), use(lot, 2)], "operations.1.use_index", id="ahead"),
        pytest.param(
            lambda lot: [{"kind": "return", "use_id": str(uuid.uuid4())}, leftover_of(0)], "operations.1.use_index", id="a-return"
        ),
        pytest.param(lambda lot: [use(lot, 1), leftover_of(0), leftover_of(0)], "operations.2.use_index", id="twice"),
    ],
)
async def test_an_invalid_use_index(client, db_session, as_device, bruno, portioned, operations, field):
    """Cases 18, 19 and 21: refused before any write."""
    response = await batch(client, as_device, bruno, operations(portioned))

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert [detail["field"] for detail in error(response)["details"]] == [field]
    assert await uses_count(db_session) == 0


@pytest.mark.parametrize(
    "reference",
    [pytest.param({"use_id": str(uuid.uuid4()), "use_index": 0}, id="both"), pytest.param({}, id="none")],
)
async def test_one_reference_for_a_leftover(client, db_session, as_device, bruno, portioned, reference):
    """Case 20."""
    response = await batch(client, as_device, bruno, [use(portioned, 1), {"kind": "leftover", "quantity": "0.5"} | reference])

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert error(response)["details"][0]["field"].startswith("operations.1")
    assert await uses_count(db_session) == 0
