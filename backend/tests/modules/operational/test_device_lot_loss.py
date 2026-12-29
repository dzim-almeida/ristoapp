"""Operational 12: the loss of a lot on the device, with the cook's PIN (cases 01 to 06; count decision 162)."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockDeclaredLoss, StockLotPortion, StockMovement
from src.modules.operational.database.model import OperationalDeviceEvent, OperatorLockout
from tests.modules.operational.conftest import API, PIN, device_cookie, error

pytestmark = pytest.mark.anyio

JUSTIFICATION = "Pote caiu na câmara fria"


@pytest.fixture
async def device(make_device):
    return await make_device()


@pytest.fixture
def as_device(device) -> dict[str, str]:
    return device_cookie(device[1])


@pytest.fixture
async def bruno(make_cook):
    return await make_cook("Bruno")


def loss_url(lot) -> str:
    return f"{API}/inventory/lots/{lot.id}/losses"


def lose(client, headers, operator, lot, *portions: int, pin: str = PIN, **extra):
    body = {"operator_id": str(operator.id), "pin": pin, "cause": "spoiled", "justification": JUSTIFICATION}
    body |= {"portion_numbers": list(portions)} | extra
    return client.post(loss_url(lot), json=body, headers=headers)


async def waste_lines(session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "waste")
    return list(await session.scalars(stmt.execution_options(populate_existing=True)))


async def portion_status(session, lot, number) -> str:
    stmt = select(StockLotPortion.status).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def test_the_lost_labels_leave_the_lot_with_the_device(client, db_session, device, as_device, bruno, kitchen, make_lot):
    """Case 01: labels 2 and 5 lost; the waste line carries the cook and the device; the cook sees no kg of the lot."""
    item = kitchen["molho_item"]
    lot = await make_lot(item, code="OP-2026-601", quantity=10000, portions=(10, "1000"))

    response = await lose(client, as_device, bruno, lot, 2, 5)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert "balance" not in data and "initial_quantity" not in data  # LotCookOut (decision 122)
    assert data["labels_in_stock"] == 8
    [waste] = await waste_lines(db_session, item)
    assert (waste.quantity, waste.created_by, waste.actor_name, waste.device_id) == (
        Decimal(-2000), bruno.id, "Bruno", str(device[0].id),
    )  # fmt: skip
    assert [await portion_status(db_session, lot, n) for n in (2, 5, 3)] == ["used", "used", "stored"]
    declared = await db_session.scalar(select(StockDeclaredLoss).where(StockDeclaredLoss.movement_id == waste.id))
    assert (declared.lot_id, declared.device_id, declared.created_by) == (lot.id, str(device[0].id), bruno.id)


async def test_a_whole_pot_goes_with_its_balance(client, db_session, as_device, bruno, kitchen, make_lot):
    """Case 02."""
    item = kitchen["molho_item"]
    lot = await make_lot(item, code="OP-2026-602", quantity=5000)

    response = await lose(client, as_device, bruno, lot)

    assert response.status_code == 200, response.text
    [waste] = await waste_lines(db_session, item)
    assert waste.quantity == Decimal(-5000)


async def test_a_wrong_pin_writes_nothing_and_counts(client, db_session, as_device, bruno, kitchen, make_lot):
    """Case 03."""
    item = kitchen["molho_item"]
    lot = await make_lot(item, code="OP-2026-603", quantity=10000, portions=(10, "1000"))

    response = await lose(client, as_device, bruno, lot, 2, pin="0000")

    assert (response.status_code, error(response)["code"]) == (403, "INVALID_PIN")
    assert await waste_lines(db_session, item) == []
    assert await portion_status(db_session, lot, 2) == "stored"
    assert await db_session.scalar(select(func.count()).select_from(StockDeclaredLoss)) == 0
    lockout = await db_session.scalar(
        select(OperatorLockout).where(OperatorLockout.user_id == bruno.id).execution_options(populate_existing=True)
    )
    assert lockout.failed_count == 1


async def test_an_expired_lot_has_the_discard(client, db_session, as_device, bruno, kitchen, make_lot):
    """Case 04."""
    item = kitchen["molho_item"]
    lot = await make_lot(item, code="OP-2026-604", quantity=5000, expires_in=-1)

    response = await lose(client, as_device, bruno, lot)

    assert (response.status_code, error(response)["code"]) == (409, "LOT_EXPIRED_USE_DISCARD")
    assert await waste_lines(db_session, item) == []


async def test_a_short_justification_names_the_field(client, db_session, as_device, bruno, kitchen, make_lot):
    """Case 05."""
    item = kitchen["molho_item"]
    lot = await make_lot(item, code="OP-2026-605", quantity=5000)

    response = await lose(client, as_device, bruno, lot, justification="x")

    assert response.status_code == 422
    assert "justification" in [detail["field"] for detail in error(response)["details"]]
    assert await waste_lines(db_session, item) == []


async def test_a_lot_of_another_company_is_not_found(client, db_session, kitchen, make_lot, make_device, make_cook, company_b):
    """Case 06."""
    item = kitchen["molho_item"]
    lot = await make_lot(item, code="OP-2026-606", quantity=5000)
    _, token = await make_device(company_b, name="Outra cozinha")
    foreign_cook = await make_cook("Zeca", company=company_b)

    response = await lose(client, device_cookie(token), foreign_cook, lot)

    assert (response.status_code, error(response)["code"]) == (404, "LOT_NOT_FOUND")
    assert await waste_lines(db_session, item) == []


async def test_the_event_keeps_the_action_and_the_lot_but_not_the_text(client, db_session, device, as_device, bruno, kitchen, make_lot):
    """§6.1: the device event has the action and the lot, never the justification or the PIN."""
    lot = await make_lot(kitchen["molho_item"], code="OP-2026-607", quantity=5000)

    response = await lose(client, as_device, bruno, lot)

    assert response.status_code == 200, response.text
    [event] = await db_session.scalars(
        select(OperationalDeviceEvent).where(
            OperationalDeviceEvent.device_id == device[0].id, OperationalDeviceEvent.type == "protected_action"
        )
    )
    assert event.details == {"action": "lot_loss", "lot_id": str(lot.id)}
