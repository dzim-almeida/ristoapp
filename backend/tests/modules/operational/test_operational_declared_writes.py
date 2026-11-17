"""Operational 04: writes of the device with a declared cook, without PIN."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.modules.auth.database.model import Company, User
from src.modules.inventory.database.model import StockLotLabelPrint, StockLotPortion, StockSeparation
from src.modules.operational.database.model import OperationalDeviceEvent, OperatorLockout, OperatorSelection
from src.modules.production.database.model import ProductionOrder
from tests.modules.operational.conftest import (
    API,
    ORDERS_URL,
    create_company,
    create_member,
    device_cookie,
    error,
    give_pin,
    insert_device,
    purge_operational,
    selection,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
async def device(make_device):
    return await make_device()


@pytest.fixture
def as_device(device) -> dict[str, str]:
    return device_cookie(device[1])


@pytest.fixture
async def marcos(make_cook):
    return await make_cook("Marcos")


@pytest.fixture
async def portioned(kitchen, make_lot):
    return await make_lot(kitchen["molho_item"], code="OP-2026-401", quantity=6000, portions=(3, "2000"))


async def _events(session, device_id) -> list[OperationalDeviceEvent]:
    rows = await session.scalars(select(OperationalDeviceEvent).where(OperationalDeviceEvent.device_id == device_id))
    return list(rows)


async def _selections(session, device_id) -> list[uuid.UUID]:
    return list(await session.scalars(select(OperatorSelection.operator_id).where(OperatorSelection.device_id == device_id)))


async def _separate(client, headers, lot, operator, numbers=(1,)):
    body = {"lot_id": str(lot.id), "portion_numbers": list(numbers), "operator_id": str(operator.id)}
    return await client.post(f"{API}/inventory/separations", json=body, headers=headers)


# --- opening (cases 1 and 2) ---------------------------------------------------------------------------


async def test_opening_by_the_device_writes_the_declared_cook_and_the_device(client, db_session, kitchen, device, as_device, marcos):
    """Operational 04 · cases 1 and 2."""
    body = selection((kitchen["molho"], "15")) | {"operator_id": str(marcos.id)}

    response = await client.post(f"{API}/production/orders", json=body, headers=as_device)

    assert response.status_code == 201, response.text
    order = await db_session.scalar(select(ProductionOrder).where(ProductionOrder.id == uuid.UUID(response.json()["data"][0]["id"])))
    assert (order.created_by, order.created_by_name, order.opened_device_id) == (marcos.id, "Marcos", device[0].id)
    [event] = await _events(db_session, device[0].id)
    assert (event.type, event.operator_id, event.details["action"]) == ("declared_action", marcos.id, "open_orders")
    assert event.details["recipe_ids"] == [str(kitchen["molho"].id)]
    assert await _selections(db_session, device[0].id) == [marcos.id]


# --- separation, return and labels (cases 3 to 6) ---------------------------------------------------------


async def test_separating_by_qr_writes_the_declared_cook(client, db_session, portioned, device, as_device, marcos):
    """Operational 04 · cases 3 and 4: two readings in the same dialog, the same author."""
    first = await _separate(client, as_device, portioned, marcos, (1,))
    second = await _separate(client, as_device, portioned, marcos, (2,))

    assert (first.status_code, second.status_code) == (201, 201)
    rows = list(await db_session.scalars(select(StockSeparation).where(StockSeparation.lot_id == portioned.id)))
    assert [(row.created_by, row.created_by_name) for row in rows] == [(marcos.id, "Marcos")] * 2
    events = await _events(db_session, device[0].id)
    assert [(event.details["action"], event.details["lot_id"]) for event in events] == [("separate", str(portioned.id))] * 2


async def test_returning_writes_the_declared_cook_in_the_event(client, db_session, portioned, device, as_device, marcos):
    """Operational 04 · case 5."""
    await _separate(client, as_device, portioned, marcos, (1,))
    portion = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == portioned.id, StockLotPortion.number == 1))
    body = {"lot_id": str(portioned.id), "portions": [{"portion_id": str(portion.id), "outcome": "intact"}], "operator_id": str(marcos.id)}

    response = await client.post(f"{API}/inventory/separations/returns", json=body, headers=as_device)

    assert response.status_code == 201, response.text
    actions = sorted(event.details["action"] for event in await _events(db_session, device[0].id))
    assert actions == ["return", "separate"]
    returned = next(e for e in await _events(db_session, device[0].id) if e.details["action"] == "return")
    assert (returned.operator_id, returned.details["portion_ids"]) == (marcos.id, [str(portion.id)])


async def test_reprinting_writes_the_declared_cook(client, db_session, portioned, as_device, marcos):
    """Operational 04 · case 6."""
    portion = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == portioned.id, StockLotPortion.number == 1))
    body = {"portion_ids": [str(portion.id)], "operator_id": str(marcos.id)}

    response = await client.post(f"{API}/inventory/lots/{portioned.id}/label-prints", json=body, headers=as_device)

    assert response.status_code == 201, response.text
    printed = await db_session.scalar(select(StockLotLabelPrint).where(StockLotLabelPrint.lot_id == portioned.id))
    assert (printed.created_by, printed.printed_by_name) == (marcos.id, "Marcos")


# --- refusals (cases 7, 11 and 12) ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("setup", "code"),
    [
        pytest.param({"role": "stockist"}, "OPERATOR_NOT_ALLOWED", id="stockist"),
        pytest.param({"is_active": False}, "OPERATOR_NOT_ALLOWED", id="inactive"),
        pytest.param({"pin": None}, "PIN_NOT_SET", id="no-pin"),
        pytest.param({"other_company": True}, "OPERATOR_NOT_ALLOWED", id="other-company"),
    ],
)
async def test_unfit_declared_cook_is_refused_and_nothing_is_written(
    client, db_session, portioned, device, as_device, make_cook, company_b, setup, code
):
    """Operational 04 · case 7."""
    if setup.pop("other_company", False):
        setup["company"] = company_b
    declared = await make_cook("Fulano", **setup)

    response = await _separate(client, as_device, portioned, declared)

    assert response.status_code == 403
    assert error(response)["code"] == code
    assert await db_session.scalar(select(func.count()).select_from(StockSeparation)) == 0
    assert await _events(db_session, device[0].id) == []
    assert await _selections(db_session, device[0].id) == []


@pytest.mark.parametrize("extra", ["company_id", "device_id"])
async def test_body_with_company_or_device_is_refused(client, portioned, as_device, marcos, extra):
    """Operational 04 · case 11."""
    body = {"lot_id": str(portioned.id), "portion_numbers": [1], "operator_id": str(marcos.id), extra: str(uuid.uuid4())}

    response = await client.post(f"{API}/inventory/separations", json=body, headers=as_device)

    assert response.status_code == 422


async def test_revoked_device_writes_nothing(client, db_session, portioned, make_device, marcos):
    """Operational 04 · case 12."""
    _, token = await make_device(name="Copa", status="revoked")

    response = await _separate(client, device_cookie(token), portioned, marcos)

    assert error(response)["code"] == "DEVICE_REVOKED"
    assert await db_session.scalar(select(func.count()).select_from(StockSeparation)) == 0


async def test_foreign_origin_is_refused(client, portioned, as_device, marcos):
    """Operational 04 §4: every write of the device checks the origin (decision 38)."""
    body = {"lot_id": str(portioned.id), "portion_numbers": [1], "operator_id": str(marcos.id)}

    response = await client.post(f"{API}/inventory/separations", json=body, headers=as_device | {"Origin": "https://evil.example.com"})

    assert response.status_code == 403


# --- PIN block does not stop a declared write (case 8) -----------------------------------------------------


async def test_cook_blocked_by_pin_still_separates(client, db_session, portioned, device, as_device, marcos, company_a):
    """Operational 04 · case 8 (decision 25)."""
    db_session.add(OperatorLockout(user_id=marcos.id, company_id=company_a.id, lock_level=1, locked_until=datetime.now(UTC) + timedelta(minutes=5)))
    device[0].actions_locked_until = datetime.now(UTC) + timedelta(minutes=10)  # the device is blocked too
    await db_session.flush()

    response = await _separate(client, as_device, portioned, marcos)

    assert response.status_code == 201, response.text


# --- the app route stays as before (case 10) ---------------------------------------------------------------


async def test_the_app_route_leaves_the_device_empty(client, db_session, kitchen, as_admin):
    """Operational 04 · case 10."""
    response = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "15")), headers=as_admin)

    order = await db_session.scalar(select(ProductionOrder).where(ProductionOrder.id == uuid.UUID(response.json()["data"][0]["id"])))
    assert order.opened_device_id is None
    assert await db_session.scalar(select(func.count()).select_from(OperationalDeviceEvent)) == 0


# --- LIFO only on success (case 9): real sessions, the request rollback is the real one -------------------------


async def test_selection_changes_only_when_the_write_succeeds(db_engine):
    """Operational 04 · case 9."""
    from src.core.database.session import get_db
    from src.main import app

    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with factory() as session:
        company = await create_company(session, "Seleção Real")
        admin, _ = await create_member(session, company, name="Admin S", role="admin")
        cook, _ = await create_member(session, company, name="Marcos", role="cook")
        await give_pin(session, cook, company)
        device, token = await insert_device(session, company, admin.id)
        await session.commit()

    async def real_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = real_db
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            body = {"lot_id": str(uuid.uuid4()), "portion_numbers": [1], "operator_id": str(cook.id)}
            response = await client.post(f"{API}/inventory/separations", json=body, headers=device_cookie(token))
        async with factory() as fresh:
            selections = await _selections(fresh, device.id)
            events = await _events(fresh, device.id)
        assert response.status_code == 404  # the lot does not exist: the write is refused
        assert selections == []
        assert events == []
    finally:
        app.dependency_overrides.pop(get_db, None)
        async with factory() as cleanup:
            await cleanup.execute(delete(OperatorSelection).where(OperatorSelection.company_id == company.id))
            await purge_operational(cleanup, company.id)
            await cleanup.execute(delete(User).where(User.id.in_([admin.id, cook.id])))
            await cleanup.execute(delete(Company).where(Company.id == company.id))
            await cleanup.commit()
