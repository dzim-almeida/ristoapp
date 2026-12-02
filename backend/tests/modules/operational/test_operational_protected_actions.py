"""Operational 05: protected actions of the device, with a cook and a PIN."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockDeclaredLoss, StockMovement
from src.modules.operational.database.model import OperationalDeviceEvent, OperatorLockout, OperatorSelection
from src.modules.production.database.model import ProductionOrder
from tests.modules.operational.conftest import API, ORDERS_URL, PIN, device_cookie, error

pytestmark = pytest.mark.anyio

LOSS = {"kind": "loss", "category": "prep_error", "justification": "Molho queimou no fundo da panela"}
UNUSED = {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}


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
async def order(client, kitchen, as_admin) -> uuid.UUID:
    """Molho 15 L, opened in the app by the admin."""
    response = await client.post(ORDERS_URL, json={"lines": [{"recipe_id": str(kitchen["molho"].id), "quantity": "15"}]}, headers=as_admin)
    return uuid.UUID(response.json()["data"][0]["id"])


def _who(operator, pin: str = PIN) -> dict:
    return {"operator_id": str(operator.id), "pin": pin}


async def _complete(client, headers, order_id, operator, pin=PIN):
    body = {"actual_quantity": "15"} | _who(operator, pin)
    return await client.post(f"{API}/production/orders/{order_id}/completion", json=body, headers=headers)


async def _order(session, order_id) -> ProductionOrder:
    return await session.scalar(
        select(ProductionOrder).where(ProductionOrder.id == order_id).execution_options(populate_existing=True)
    )


async def _lines(session, reference_id) -> list[StockMovement]:
    return list(await session.scalars(select(StockMovement).where(StockMovement.reference_id == reference_id)))


async def _events(session, device_id, type: str = "protected_action") -> list[OperationalDeviceEvent]:
    rows = await session.scalars(
        select(OperationalDeviceEvent).where(OperationalDeviceEvent.device_id == device_id, OperationalDeviceEvent.type == type)
    )
    return list(rows)


async def _lockout(session, user) -> OperatorLockout | None:
    return await session.scalar(
        select(OperatorLockout).where(OperatorLockout.user_id == user.id).execution_options(populate_existing=True)
    )


# --- completion (cases 1 to 4, 10 and 12) ---------------------------------------------------------------


async def test_completion_with_the_right_pin_writes_the_cook_and_the_device(client, db_session, order, device, as_device, bruno):
    """Operational 05 · cases 1 and 12."""
    response = await _complete(client, as_device, order, bruno)

    assert response.status_code == 200, response.text
    stored = await _order(db_session, order)
    assert (stored.status, stored.closed_by, stored.closed_by_name, stored.closed_device_id) == (
        "completed",
        bruno.id,
        "Bruno",
        device[0].id,
    )
    assert {line.device_id for line in await _lines(db_session, order)} == {str(device[0].id)}
    [event] = await _events(db_session, device[0].id)
    assert (event.operator_id, event.details) == (bruno.id, {"action": "complete_order", "order_id": str(order)})
    assert PIN not in str(event.details)
    assert await db_session.scalar(select(OperatorSelection.operator_id).where(OperatorSelection.device_id == device[0].id)) == bruno.id


async def test_completion_with_a_wrong_pin_changes_nothing_but_the_counter(client, db_session, order, device, as_device, bruno):
    """Operational 05 · case 2."""
    response = await _complete(client, as_device, order, bruno, pin="0000")

    assert response.status_code == 403
    assert error(response)["code"] == "INVALID_PIN"
    assert error(response)["details"] == [{"field": "remaining_attempts", "message": "4"}]
    assert (await _order(db_session, order)).status == "pending"
    assert await _lines(db_session, order) == []
    assert (await _lockout(db_session, bruno)).failed_count == 1
    assert await _events(db_session, device[0].id) == []


async def test_completion_by_a_blocked_cook_writes_nothing(client, db_session, order, device, as_device, bruno):
    """Operational 05 · case 3."""
    for _ in range(5):
        await _complete(client, as_device, order, bruno, pin="0000")

    response = await _complete(client, as_device, order, bruno)

    assert response.status_code == 423
    assert error(response)["code"] == "OPERATOR_BLOCKED"
    assert error(response)["details"][0]["field"] == "locked_until"
    assert (await _order(db_session, order)).status == "pending"


async def test_completion_by_another_cook_makes_them_the_responsible(client, db_session, kitchen, device, as_device, make_cook, as_cook):
    """Operational 05 · case 4: Marcos opens on the device, Bruno closes with his PIN."""
    marcos, bruno = await make_cook("Marcos"), await make_cook("Bruno")
    body = {"lines": [{"recipe_id": str(kitchen["molho"].id), "quantity": "15"}], "operator_id": str(marcos.id)}
    order_id = (await client.post(f"{API}/production/orders", json=body, headers=as_device)).json()["data"][0]["id"]

    await _complete(client, as_device, order_id, bruno)

    detail = (await client.get(f"{API}/production/orders/{order_id}", headers=as_device)).json()["data"]
    in_app = (await client.get(f"{ORDERS_URL}/{order_id}", headers=as_cook)).json()["data"]
    assert (detail["author_name"], detail["responsible_name"]) == ("Marcos", "Bruno")
    assert in_app["responsible_name"] == "Bruno"


async def test_completed_order_answers_the_state_error_without_counting_a_pin_error(client, db_session, order, as_device, bruno):
    """Operational 05 · case 10."""
    await _complete(client, as_device, order, bruno)

    again = await _complete(client, as_device, order, bruno)

    assert again.status_code == 409
    assert error(again)["code"] != "INVALID_PIN"
    lockout = await _lockout(db_session, bruno)
    assert lockout is None or lockout.failed_count == 0  # no PIN error counted


# --- cancellation (cases 5 and 6) --------------------------------------------------------------------------


async def test_cancelling_unused_with_the_pin_releases_the_reservations(client, db_session, order, device, as_device, bruno):
    """Operational 05 · case 5."""
    response = await client.post(f"{API}/production/orders/{order}/cancellation", json=UNUSED | _who(bruno), headers=as_device)

    assert response.status_code == 200, response.text
    stored = await _order(db_session, order)
    assert (stored.cancel_kind, stored.closed_by, stored.closed_device_id) == ("unused", bruno.id, device[0].id)
    assert await _lines(db_session, order) == []


async def test_cancelling_with_a_loss_posts_it_with_the_device(client, db_session, order, device, as_device, bruno):
    """Operational 05 · case 6."""
    response = await client.post(f"{API}/production/orders/{order}/cancellation", json=LOSS | _who(bruno), headers=as_device)

    assert response.status_code == 200, response.text
    losses = await db_session.scalars(select(StockDeclaredLoss).where(StockDeclaredLoss.reference_id == order))
    assert await _lines(db_session, order) == []  # nothing leaves the stock (Production 20)
    assert {(loss.device_id, loss.created_by) for loss in losses} == {(str(device[0].id), bruno.id)}
    [event] = await _events(db_session, device[0].id)
    assert event.details == {"action": "cancel_order", "order_id": str(order), "kind": "loss"}


async def test_body_without_pin_is_refused_without_writing(client, db_session, order, as_device, bruno):
    """Operational 05 · case 7."""
    body = {"actual_quantity": "15", "operator_id": str(bruno.id)}

    response = await client.post(f"{API}/production/orders/{order}/completion", json=body, headers=as_device)

    assert response.status_code == 422
    assert "pin" in [detail["field"] for detail in error(response)["details"]]
    assert (await _order(db_session, order)).status == "pending"


async def test_cancellation_errors_name_the_field_without_the_kind(client, order, as_device, bruno):
    """Operational 05 §4: as the app route, the error names the form field."""
    response = await client.post(
        f"{API}/production/orders/{order}/cancellation", json={"kind": "loss", "justification": "x"} | _who(bruno), headers=as_device
    )

    assert response.status_code == 422
    assert "category" in [detail["field"] for detail in error(response)["details"]]


# --- lots (cases 8 and 9) -------------------------------------------------------------------------------


async def test_discarding_with_the_pin_writes_the_author_and_the_device(client, db_session, kitchen, make_lot, device, as_device, bruno):
    """Operational 05 · case 8."""
    lot = await make_lot(kitchen["molho_item"], code="OP-2026-501", quantity=1500, expires_in=-1)

    response = await client.post(f"{API}/inventory/lots/{lot.id}/discard", json=_who(bruno), headers=as_device)

    assert response.status_code == 200, response.text
    [line] = await db_session.scalars(
        select(StockMovement).where(StockMovement.item_id == kitchen["molho_item"].id, StockMovement.movement_type == "waste")
    )
    assert (line.created_by, line.actor_name, line.device_id) == (bruno.id, "Bruno", str(device[0].id))


async def test_expired_loss_with_the_pin_writes_the_loss_of_the_lot(client, db_session, kitchen, make_lot, make_separation, device, as_device, bruno):
    """Operational 05 · case 9."""
    lot = await make_lot(kitchen["molho_item"], code="OP-2026-502", quantity=2000, expires_in=-1)
    await make_separation(kitchen["molho_item"], quantity=800, lot=lot)

    response = await client.post(f"{API}/inventory/separations/expired-losses", json={"lot_id": str(lot.id)} | _who(bruno), headers=as_device)

    assert response.status_code == 201, response.text
    waste = list(await db_session.scalars(select(StockMovement).where(StockMovement.item_id == kitchen["molho_item"].id, StockMovement.movement_type == "waste")))
    assert [(line.quantity, line.created_by, line.device_id) for line in waste] == [(-800, bruno.id, str(device[0].id))]
    [event] = await _events(db_session, device[0].id)
    assert event.details == {"action": "expired_loss", "lot_id": str(lot.id)}


# --- deactivated between the PIN and the write (§9) ------------------------------------------------------


async def test_cook_deactivated_after_the_pin_is_refused(client, db_session, order, as_device, bruno, monkeypatch):
    """Operational 05 §9: the cook is checked again in the transaction of the write (decision 14)."""
    from src.modules.auth.database.model import CompanyMember
    from src.modules.operational.services import pins

    verify = pins.verify_operator_pin

    async def verify_then_deactivate(*args, **kwargs):
        operator = await verify(*args, **kwargs)
        member = await db_session.scalar(select(CompanyMember).where(CompanyMember.user_id == operator.user_id))
        member.is_active = False
        await db_session.flush()
        return operator

    monkeypatch.setattr(pins, "verify_operator_pin", verify_then_deactivate)

    response = await _complete(client, as_device, order, bruno)

    assert response.status_code == 403
    assert error(response)["code"] == "OPERATOR_NOT_ALLOWED"
    assert (await _order(db_session, order)).status == "pending"


# --- the app and another company (cases 11 and 13) -------------------------------------------------------


async def test_the_app_route_still_completes_without_pin(client, db_session, order, as_admin):
    """Operational 05 · case 11."""
    response = await client.post(f"{ORDERS_URL}/{order}/completion", json={"actual_quantity": "15"}, headers=as_admin)

    assert response.status_code == 200
    stored = await _order(db_session, order)
    assert (stored.closed_by_name, stored.closed_device_id) == ("Admin A", None)


async def test_device_of_another_company_cannot_act_on_this_one(client, db_session, kitchen, make_lot, order, make_device, make_cook, company_b):
    """Operational 05 · case 13."""
    _, token = await make_device(company_b, name="Outra cozinha")
    foreign_cook = await make_cook("Zeca", company=company_b)
    lot = await make_lot(kitchen["molho_item"], code="OP-2026-503", quantity=1000, expires_in=-1)
    foreign = device_cookie(token)

    completion = await _complete(client, foreign, order, foreign_cook)
    discard = await client.post(f"{API}/inventory/lots/{lot.id}/discard", json=_who(foreign_cook), headers=foreign)

    assert (completion.status_code, discard.status_code) == (404, 404)
    assert (await _order(db_session, order)).status == "pending"
