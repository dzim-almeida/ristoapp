"""The date of the receipt of an Entrada (Inventory 29 §10, cases 01 to 04; agreement C10)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.public import MovementType, get_lines_since
from tests.modules.inventory.conftest import ADMIN_PASSWORD, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    return item


def buy(client, headers, item, quantity: str = "5", price: str = "10.00", **fields):
    body = {"movement_type": "purchase", "item_id": str(item.id), "quantity": quantity, "unit": "kg", "cost": {"unit_price": price}}
    return client.post(URL, json=body | fields, headers=headers)


async def lines(session, item) -> list[StockMovement]:
    return list(await session.scalars(select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number)))


async def test_the_receipt_is_the_date_of_the_fact(client, as_admin, as_stockist, db_session, tomato):
    """Case 01."""
    yesterday = datetime.now(UTC) - timedelta(days=1)
    before = datetime.now(UTC)

    given = await buy(client, as_stockist, tomato, received_at=yesterday.isoformat())
    default = await buy(client, as_admin, tomato)
    null = await buy(client, as_admin, tomato, received_at=None)
    future = await buy(client, as_admin, tomato, received_at=(datetime.now(UTC) + timedelta(minutes=5)).isoformat())
    naive = await buy(client, as_admin, tomato, received_at="2026-11-01T10:00:00")

    assert [r.status_code for r in (given, default, null)] == [201, 201, 201], given.text
    assert datetime.fromisoformat(given.json()["data"]["effective_at"]) == yesterday
    assert before <= datetime.fromisoformat(default.json()["data"]["effective_at"]) <= datetime.now(UTC)
    assert (future.status_code, error(future)["code"], error(future)["field"]) == (422, "RECEIVED_AT_IN_FUTURE", "received_at")
    assert (naive.status_code, error(naive)["code"]) == (422, "VALIDATION_ERROR")
    assert [line.effective_at for line in (await lines(db_session, tomato))[1:2]] == [yesterday]
    assert len(await lines(db_session, tomato)) == 4


async def test_a_receipt_before_the_marker(client, as_admin, db_session, count_ctx, tomato):
    """Case 02 (C10): received before the measuring, recorded after it."""
    marker = (await lines(db_session, tomato))[-1].entry_number
    measured_at = datetime.now(UTC) - timedelta(minutes=1)
    await buy(client, as_admin, tomato, received_at=(measured_at - timedelta(hours=2)).isoformat())
    await buy(client, as_admin, tomato, "1")

    since = (await get_lines_since(db_session, count_ctx, {tomato.id: marker}))[tomato.id]

    assert [(line.movement_type, line.quantity, line.effective_at <= measured_at) for line in since] == [
        (MovementType.PURCHASE, Decimal(5000), True),
        (MovementType.PURCHASE, Decimal(1000), False),
    ]


async def test_the_order_of_the_ledger_does_not_change(client, as_admin, db_session, tomato):
    """Case 03 (decision 130): balance and average follow the recording. Revised by F13 (2026-12-04):
    the list follows the date shown, so the purchase received 30 days ago goes below."""
    await buy(client, as_admin, tomato, "10", "8.00")
    await buy(client, as_admin, tomato, "20", "14.00", received_at=(datetime.now(UTC) - timedelta(days=30)).isoformat())

    written = (await lines(db_session, tomato))[1:]

    assert [line.balance_after for line in written] == [Decimal(20000), Decimal(40000)]
    assert [line.average_cost_after for line in written] == [Decimal("0.008"), Decimal("0.011")]
    listed = (await client.get(URL, headers=as_admin)).json()["data"]
    # The purchase of today, the initial balance of today, then the one received 30 days ago
    assert [row["balance_after"] for row in listed] == ["20.000", "10.000", "40.000"]


async def test_the_reversal_of_a_dated_purchase(client, db_session, admin_password, tomato):
    """Case 04."""
    received = datetime.now(UTC) - timedelta(days=2)
    headers = admin_password["headers"]
    purchase = (await buy(client, headers, tomato, received_at=received.isoformat())).json()["data"]

    response = await client.post(
        f"{URL}/{purchase['id']}/reversal", json={"password": ADMIN_PASSWORD, "reason": "Lançado em duplicidade"}, headers=headers
    )

    assert response.status_code == 201, response.text
    assert (await lines(db_session, tomato))[-1].effective_at == received


@pytest.mark.parametrize("movement_type", ["production_use", "waste", "stock_adjustment"])
async def test_the_other_movements_are_accepted_without_a_receipt(client, as_admin, as_cook, db_session, tomato, movement_type):
    """Case 05, revised by Inventory 40: the three are back and dated now; `received_at` is the Entrada's."""
    payload = {"movement_type": movement_type, "item_id": str(tomato.id), "quantity": "1", "unit": "kg", "reason": "Motivo digitado"}
    if movement_type == "stock_adjustment":
        payload |= {"direction": "decrease"}

    accepted = await client.post(URL, json=payload, headers=as_admin)
    with_receipt = await client.post(URL, json=payload | {"received_at": datetime.now(UTC).isoformat()}, headers=as_admin)
    cook = await client.post(URL, json=payload, headers=as_cook)

    assert accepted.status_code == 201, accepted.text
    assert (with_receipt.status_code, error(with_receipt)["code"]) == (422, "VALIDATION_ERROR")
    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert len(await lines(db_session, tomato)) == 2


@pytest.mark.parametrize("movement_type", ["count_consumption", "label_use", "production_output", "sale_consumption", None, 1])
async def test_unknown_types(client, as_admin, tomato, movement_type):
    """The rest is the ordinary validation."""
    response = await buy(client, as_admin, tomato, movement_type=movement_type)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
