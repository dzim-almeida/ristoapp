"""Operational 09: the loss of a raw item with the PIN and the separation gone from the device (cases 10,
13 and 15). Revised by Inventory 39: the loss writes the ledger; the correction, the cancellation and
the movements of the kitchen left the device (count decision 159)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockDeclaredLoss, StockMovement
from tests.modules.operational.conftest import API, PIN, device_cookie, error

pytestmark = pytest.mark.anyio

LOSSES_URL = f"{API}/inventory/declared-losses"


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
async def marcos(make_cook):
    return await make_cook("Marcos")


def who(operator, pin: str = PIN) -> dict:
    return {"operator_id": str(operator.id), "pin": pin}


def declare(client, headers, operator, item, *, pin: str = PIN, quantity: str = "0.5"):
    body = {
        "item_id": str(item.id), "quantity": quantity, "unit": "kg", "cause": "spoiled",
        "justification": "Caiu da bancada de inox",
    } | who(operator, pin)  # fmt: skip
    return client.post(LOSSES_URL, json=body, headers=headers)


async def declared(client, headers, operator, item) -> dict:
    response = await declare(client, headers, operator, item)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def stored(session, loss: dict) -> StockDeclaredLoss:
    return await session.scalar(
        select(StockDeclaredLoss).where(StockDeclaredLoss.id == uuid.UUID(loss["id"])).execution_options(populate_existing=True)
    )


async def test_declaring_with_the_pin(client, db_session, device, as_device, bruno, kitchen):
    """Case 10: a waste line now, with the author and the device, and the loss linked to it."""
    loss = await declared(client, as_device, bruno, kitchen["tomate"])

    row = await stored(db_session, loss)
    waste = await db_session.get(StockMovement, row.movement_id)
    assert (loss["actor_name"], loss["quantity"], row.created_by, row.device_id) == ("Bruno", "0.500", bruno.id, str(device[0].id))
    assert (waste.movement_type, waste.created_by, waste.device_id, waste.notes) == (
        "waste", bruno.id, str(device[0].id), "Caiu da bancada de inox",
    )  # fmt: skip


async def test_a_wrong_pin_writes_nothing(client, db_session, as_device, bruno, kitchen):
    """Case 13."""
    response = await declare(client, as_device, bruno, kitchen["tomate"], pin="0000")

    assert (response.status_code, error(response)["code"]) == (403, "INVALID_PIN")
    assert await db_session.scalar(select(func.count()).select_from(StockDeclaredLoss)) == 0


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/inventory/kitchen-movements"),
        ("patch", f"/inventory/declared-losses/{uuid.uuid4()}"),
        ("post", f"/inventory/declared-losses/{uuid.uuid4()}/cancellation"),
    ],
)
async def test_the_correction_and_the_movements_left_the_device(client, as_device, bruno, method, path):
    """Case 11 and 12, revised: the routes answer 404 or 405 (Inventory 39)."""
    response = await client.request(method.upper(), f"{API}{path}", json=who(bruno) if method != "get" else None, headers=as_device)

    assert response.status_code in (404, 405)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/inventory/separations"),
        ("get", "/inventory/separations/summary"),
        ("post", "/inventory/separations"),
        ("post", "/inventory/separations/returns"),
        ("post", "/inventory/separations/expired-losses"),
    ],
)
async def test_the_separation_left_the_device(client, as_device, method, path):
    """Case 15 (count decision 101)."""
    response = await client.request(method.upper(), f"{API}{path}", json={} if method == "post" else None, headers=as_device)

    assert response.status_code in (404, 405)
