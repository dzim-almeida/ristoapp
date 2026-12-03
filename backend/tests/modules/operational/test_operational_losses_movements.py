"""Operational 09: declared losses with the PIN, the movements of the kitchen and the separation gone
from the device (cases 10 to 15)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.model import StockDeclaredLoss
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
    body = {"item_id": str(item.id), "quantity": quantity, "unit": "kg", "cause": "spoiled"} | who(operator, pin)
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
    """Case 10."""
    loss = await declared(client, as_device, bruno, kitchen["tomate"])

    row = await stored(db_session, loss)
    assert (loss["actor_name"], loss["quantity"], row.created_by, row.device_id) == ("Bruno", "0.500", bruno.id, str(device[0].id))


async def test_correcting_only_the_own_loss(client, as_device, bruno, marcos, kitchen):
    """Case 11."""
    loss = await declared(client, as_device, bruno, kitchen["tomate"])
    body = {"quantity": "0.3", "unit": "kg"}

    own = await client.patch(f"{LOSSES_URL}/{loss['id']}", json=body | who(bruno), headers=as_device)
    other = await client.patch(f"{LOSSES_URL}/{loss['id']}", json=body | who(marcos), headers=as_device)

    assert (own.status_code, own.json()["data"]["quantity"]) == (200, "0.300")
    assert (other.status_code, error(other)["code"]) == (403, "DECLARED_LOSS_NOT_YOURS")


async def test_cancelling_with_the_pin(client, db_session, as_device, bruno, kitchen):
    """Case 12."""
    loss = await declared(client, as_device, bruno, kitchen["tomate"])

    response = await client.post(f"{LOSSES_URL}/{loss['id']}/cancellation", json=who(bruno), headers=as_device)

    assert response.status_code == 204, response.text
    assert (await stored(db_session, loss)).cancelled_by_name == "Bruno"


async def test_a_wrong_pin_writes_nothing(client, db_session, as_device, bruno, kitchen):
    """Case 13."""
    response = await declare(client, as_device, bruno, kitchen["tomate"], pin="0000")

    assert (response.status_code, error(response)["code"]) == (403, "INVALID_PIN")
    assert await db_session.scalar(select(func.count()).select_from(StockDeclaredLoss)) == 0


async def test_the_movements_of_the_last_twelve_hours(client, db_session, as_device, bruno, marcos, kitchen):
    """Case 14: every cook, a filter by name, nothing older than 12 hours."""
    old = await declared(client, as_device, bruno, kitchen["tomate"])
    await db_session.execute(
        update(StockDeclaredLoss)
        .where(StockDeclaredLoss.id == uuid.UUID(old["id"]))
        .values(created_at=datetime.now(UTC) - timedelta(hours=13))
    )
    await declared(client, as_device, bruno, kitchen["cebola"])
    await declared(client, as_device, marcos, kitchen["tomate"])
    url = f"{API}/inventory/kitchen-movements"

    every = (await client.get(url, headers=as_device)).json()
    only = (await client.get(url, params={"actor_name": "Bruno"}, headers=as_device)).json()

    assert sorted(row["actor_name"] for row in every["data"]) == ["Bruno", "Marcos"]
    assert {row["can_edit"] for row in every["data"]} == {True}
    assert [(row["actor_name"], row["item"]["name"]) for row in only["data"]] == [("Bruno", "Cebola Branca")]
    client.cookies.clear()
    assert (await client.get(url)).status_code == 401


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
