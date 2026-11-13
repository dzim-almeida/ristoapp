"""Operational 02: the cook's PIN, its check, the counters and the blocks."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.errors import AppError
from src.modules.auth.database.model import Company, User
from src.modules.operational.database.model import (
    DevicePinFailure,
    OperationalDeviceEvent,
    OperatorLockout,
    OperatorPin,
)
from src.modules.operational.public import get_valid_operator, verify_operator_pin
from src.modules.operational.services import pins as pins_service
from tests.modules.operational.conftest import (
    API,
    PASSWORD,
    PIN,
    bearer,
    context_of,
    create_company,
    create_member,
    error,
    give_pin,
    insert_device,
    purge_operational,
)

pytestmark = pytest.mark.anyio

MY_PIN = f"{API}/me/pin"
ALERTS = f"{API}/devices/alerts"


async def _verify(device, operator, pin, session):
    try:
        return await verify_operator_pin(context_of(device), operator.id, pin, session)
    except AppError as exc:
        return exc


def _detail(exc: AppError, field: str) -> str:
    return next(detail.message for detail in exc.details if detail.field == field)


async def _lockout(session, user) -> OperatorLockout | None:
    return await session.scalar(
        select(OperatorLockout).where(OperatorLockout.user_id == user.id).execution_options(populate_existing=True)
    )


async def _events(session, company, type: str) -> list[OperationalDeviceEvent]:
    rows = await session.scalars(
        select(OperationalDeviceEvent).where(OperationalDeviceEvent.company_id == company.id, OperationalDeviceEvent.type == type)
    )
    return list(rows)


@pytest.fixture
def clock(monkeypatch):
    """clock.advance(minutes): the time the PIN service sees."""

    class Clock:
        now = datetime.now(UTC)

        def advance(self, minutes: float) -> None:
            self.now += timedelta(minutes=minutes)

    current = Clock()
    monkeypatch.setattr(pins_service, "now_utc", lambda: current.now)
    return current


# --- "Meu PIN" (cases 1 to 5 and 15) -----------------------------------------------------------------


async def test_set_pin_with_the_right_password_stores_only_the_hash(client, make_cook, company_a, db_session):
    """Operational 02 · case 1."""
    cook = await make_cook(pin=None)

    response = await client.put(MY_PIN, json={"password": PASSWORD, "pin": "1357"}, headers=bearer(cook, company_a, "cook"))

    assert response.status_code == 200
    assert response.json()["data"]["unlocked"] is False
    assert "1357" not in response.text
    row = await db_session.scalar(select(OperatorPin).where(OperatorPin.user_id == cook.id))
    assert row.pin_hash.startswith("$argon2id$")
    assert "1357" not in row.pin_hash
    events = await _events(db_session, company_a, "pin_changed")
    assert len(events) == 1 and events[0].device_id is None
    assert "1357" not in str(events[0].details)


async def test_wrong_password_does_not_change_the_pin(client, make_cook, company_a, db_session):
    """Operational 02 · case 2."""
    cook = await make_cook()
    before = (await db_session.scalar(select(OperatorPin).where(OperatorPin.user_id == cook.id))).pin_hash

    response = await client.put(MY_PIN, json={"password": "errada", "pin": "1357"}, headers=bearer(cook, company_a, "cook"))

    assert response.status_code == 422
    assert error(response)["code"] == "INVALID_PASSWORD"
    assert error(response)["field"] == "password"
    after = await db_session.scalar(
        select(OperatorPin.pin_hash).where(OperatorPin.user_id == cook.id).execution_options(populate_existing=True)
    )
    assert after == before


@pytest.mark.parametrize("pin", ["123", "12345", "12a4", "", " 1234"])
async def test_pin_must_have_exactly_four_digits(client, make_cook, company_a, pin):
    """Operational 02 · case 3."""
    cook = await make_cook(pin=None)

    response = await client.put(MY_PIN, json={"password": PASSWORD, "pin": pin}, headers=bearer(cook, company_a, "cook"))

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("role", ["admin", "stockist"])
async def test_admin_and_stockist_cannot_set_a_pin(client, make_cook, company_a, role):
    """Operational 02 · case 4."""
    user = await make_cook(role=role, pin=None)

    response = await client.put(MY_PIN, json={"password": PASSWORD, "pin": "1357"}, headers=bearer(user, company_a, role))

    assert response.status_code == 403
    assert error(response)["code"] == "OPERATOR_NOT_ALLOWED"


async def test_account_with_temporary_password_cannot_set_a_pin(client, make_cook, company_a, db_session):
    """Operational 02 · case 5."""
    cook = await make_cook(pin=None, pending=True)

    response = await client.put(MY_PIN, json={"password": PASSWORD, "pin": "1357"}, headers=bearer(cook, company_a, "cook"))

    assert response.status_code == 422
    assert await db_session.scalar(select(OperatorPin).where(OperatorPin.user_id == cook.id)) is None


async def test_changing_the_pin_lifts_the_block_and_records_it(client, make_cook, make_device, company_a, db_session, clock):
    """Operational 02 · case 15."""
    device, _ = await make_device()
    cook = await make_cook()
    for _ in range(5):
        await _verify(device, cook, "0000", db_session)
    assert (await _lockout(db_session, cook)).locked_until > datetime.now(UTC)

    response = await client.put(MY_PIN, json={"password": PASSWORD, "pin": "1357"}, headers=bearer(cook, company_a, "cook"))

    assert response.json()["data"]["unlocked"] is True
    lockout = await _lockout(db_session, cook)
    assert (lockout.failed_count, lockout.lock_level, lockout.locked_until) == (0, 0, None)
    assert isinstance(await _verify(device, cook, "1357", db_session), pins_service.ValidatedOperator)


# --- check (cases 6 to 12) -------------------------------------------------------------------------------


async def test_right_pin_returns_the_operator_and_zeroes_the_count(make_cook, make_device, db_session, clock):
    """Operational 02 · case 6."""
    device, _ = await make_device()
    cook = await make_cook()
    await _verify(device, cook, "0000", db_session)

    operator = await _verify(device, cook, PIN, db_session)

    assert operator.user_id == cook.id
    assert operator.name == "Marcos"
    assert operator.role == "cook"
    assert operator.company_id == device.company_id
    assert (await _lockout(db_session, cook)).failed_count == 0


async def test_four_errors_count_down_and_the_fifth_blocks(make_cook, make_device, db_session, clock):
    """Operational 02 · case 7."""
    device, _ = await make_device()
    cook = await make_cook()

    results = [await _verify(device, cook, "0000", db_session) for _ in range(5)]

    assert [exc.code for exc in results] == ["INVALID_PIN"] * 4 + ["OPERATOR_BLOCKED"]
    assert [_detail(exc, "remaining_attempts") for exc in results[:4]] == ["4", "3", "2", "1"]
    assert results[0].status_code == 403
    assert results[4].status_code == 423
    assert datetime.fromisoformat(_detail(results[4], "locked_until")) == clock.now + timedelta(minutes=5)


async def test_blocked_cook_is_refused_even_with_the_right_pin(make_cook, make_device, db_session, clock):
    """Operational 02 · case 8."""
    device, _ = await make_device()
    cook = await make_cook()
    for _ in range(5):
        await _verify(device, cook, "0000", db_session)

    result = await _verify(device, cook, PIN, db_session)

    assert result.code == "OPERATOR_BLOCKED"
    clock.advance(5.1)
    assert (await _verify(device, cook, PIN, db_session)).user_id == cook.id


async def test_blocks_escalate_and_a_right_pin_resets_the_level(make_cook, make_device, db_session, clock):
    """Operational 02 · case 9."""
    device, _ = await make_device()
    cook = await make_cook()
    durations = []
    for _ in range(3):
        for _ in range(5):
            last = await _verify(device, cook, "0000", db_session)
        until = datetime.fromisoformat(_detail(last, "locked_until"))
        durations.append(round((until - clock.now).total_seconds() / 60))
        clock.advance(durations[-1] + 1)

    assert durations == [5, 15, 60]
    assert (await _lockout(db_session, cook)).lock_level == 3
    for _ in range(5):
        last = await _verify(device, cook, "0000", db_session)
    assert round((datetime.fromisoformat(_detail(last, "locked_until")) - clock.now).total_seconds() / 60) == 60
    clock.advance(61)
    await _verify(device, cook, PIN, db_session)
    assert (await _lockout(db_session, cook)).lock_level == 0


async def test_twenty_errors_in_ten_minutes_block_the_device(make_cook, make_device, db_session, company_a, clock):
    """Operational 02 · case 10."""
    device, _ = await make_device()
    cooks = [await make_cook(f"Cozinheiro {n}") for n in range(4)]
    results = [await _verify(device, cook, "0000", db_session) for cook in cooks for _ in range(5)]

    assert results[-1].code == "DEVICE_BLOCKED"
    assert datetime.fromisoformat(_detail(results[-1], "locked_until")) == clock.now + timedelta(minutes=10)
    other = await make_cook("Bruno")
    assert (await _verify(device, other, PIN, db_session)).code == "DEVICE_BLOCKED"
    assert len(await _events(db_session, company_a, "device_blocked")) == 1
    clock.advance(10.1)
    assert (await _verify(device, other, PIN, db_session)).user_id == other.id


async def test_old_device_errors_leave_the_window(make_cook, make_device, db_session, clock):
    """Operational 02 · case 10: an error older than 10 minutes does not count."""
    device, _ = await make_device()
    cook = await make_cook()
    db_session.add_all([DevicePinFailure(device_id=device.id, failed_at=clock.now - timedelta(minutes=11)) for _ in range(19)])
    await db_session.flush()

    assert (await _verify(device, cook, "0000", db_session)).code == "INVALID_PIN"


@pytest.mark.parametrize(
    ("setup", "code"),
    [
        pytest.param({"pin": None}, "PIN_NOT_SET", id="no-pin"),
        pytest.param({"is_active": False}, "OPERATOR_NOT_ALLOWED", id="inactive"),
        pytest.param({"role": "stockist"}, "OPERATOR_NOT_ALLOWED", id="stockist"),
    ],
)
async def test_unfit_operator_is_refused_without_counting(make_cook, make_device, db_session, setup, code, clock):
    """Operational 02 · case 11 (and §9: wrong role)."""
    device, _ = await make_device()
    operator = await make_cook(**setup)

    result = await _verify(device, operator, "0000", db_session)

    assert result.code == code
    assert result.status_code == 403
    assert await _lockout(db_session, operator) is None
    assert await db_session.scalar(select(func.count()).select_from(DevicePinFailure)) == 0


async def test_cook_of_another_company_is_not_allowed(make_cook, make_device, company_b, db_session, clock):
    """Operational 02 · case 12."""
    device, _ = await make_device()
    foreign = await make_cook(company=company_b)

    result = await _verify(device, foreign, PIN, db_session)

    assert result.code == "OPERATOR_NOT_ALLOWED"
    with pytest.raises(AppError):
        await get_valid_operator(db_session, device.company_id, foreign.id)


async def test_pin_never_appears_in_events(make_cook, make_device, db_session, company_a, clock):
    """Operational 02 §9: no event carries the PIN."""
    device, _ = await make_device()
    cook = await make_cook()
    for _ in range(5):
        await _verify(device, cook, "9753", db_session)

    dump = str([(event.type, event.details) for event in await _events(db_session, company_a, "pin_invalid")])
    dump += str([(event.type, event.details) for event in await _events(db_session, company_a, "operator_blocked")])
    assert "9753" not in dump and PIN not in dump
    assert "pin_invalid" in dump and "operator_blocked" in dump


# --- alerts (case 16) ---------------------------------------------------------------------------------------


async def test_blocks_show_in_the_alerts_of_the_last_seven_days(client, as_admin, as_admin_b, make_cook, make_device, db_session, company_a, clock):
    """Operational 02 · case 16."""
    device, _ = await make_device()
    cook = await make_cook()
    for _ in range(5):
        await _verify(device, cook, "0000", db_session)
    db_session.add_all(
        [OperationalDeviceEvent(company_id=company_a.id, device_id=device.id, type="device_blocked", details={"locked_until": clock.now.isoformat()})]
    )
    await db_session.flush()
    db_session.add(
        OperationalDeviceEvent(
            company_id=company_a.id,
            device_id=device.id,
            type="device_blocked",
            details={"locked_until": clock.now.isoformat()},
            created_at=datetime.now(UTC) - timedelta(days=8),
        )
    )
    await db_session.flush()

    response = await client.get(ALERTS, headers=as_admin)
    foreign = await client.get(ALERTS, headers=as_admin_b)

    rows = response.json()["data"]
    assert sorted(row["type"] for row in rows) == ["device_blocked", "operator_blocked"]
    blocked = next(row for row in rows if row["type"] == "operator_blocked")
    assert blocked["operator_name"] == "Marcos"
    assert blocked["device_name"] == "Bancada quente"
    assert foreign.json()["data"] == []


# --- the counter outlives the rollback, concurrency (cases 13 and 14) ------------------------------------


@pytest.fixture
async def committed_kitchen(db_engine):
    """A company, a device and cooks with PIN, committed for real (cleaned afterwards)."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    async with factory() as session:
        company = await create_company(session, "Cozinha Real")
        admin, _ = await create_member(session, company, name="Admin R", role="admin")
        cook, _ = await create_member(session, company, name="Marcos", role="cook")
        await give_pin(session, cook, company)
        device, _ = await insert_device(session, company, admin.id)
        await session.commit()
    try:
        yield {"factory": factory, "company": company, "cook": cook, "device": device}
    finally:
        async with factory() as session:
            await purge_operational(session, company.id)
            await session.execute(delete(User).where(User.id.in_([admin.id, cook.id])))
            await session.execute(delete(Company).where(Company.id == company.id))
            await session.commit()


async def test_counter_survives_the_rollback_of_the_route_session(committed_kitchen):
    """Operational 02 · case 13."""
    factory, device, cook = committed_kitchen["factory"], committed_kitchen["device"], committed_kitchen["cook"]

    async with factory() as route_session, factory() as counter_session:
        await route_session.execute(text("SELECT 1"))  # the action's transaction is open
        result = await _verify(device, cook, "0000", counter_session)
        await route_session.rollback()  # the action fails and rolls back

    async with factory() as fresh:
        lockout = await _lockout(fresh, cook)
        failures = await fresh.scalar(select(func.count()).select_from(DevicePinFailure).where(DevicePinFailure.device_id == device.id))
    assert result.code == "INVALID_PIN"
    assert lockout.failed_count == 1
    assert failures == 1


async def test_simultaneous_wrong_pins_block_once_and_never_count_above_five(committed_kitchen):
    """Operational 02 · case 14."""
    factory, device, cook = committed_kitchen["factory"], committed_kitchen["device"], committed_kitchen["cook"]

    async def attempt():
        async with factory() as counter_session:
            return await _verify(device, cook, "0000", counter_session)

    results = await asyncio.gather(*(attempt() for _ in range(10)))

    async with factory() as fresh:
        lockout = await _lockout(fresh, cook)
        blocks = await _events(fresh, committed_kitchen["company"], "operator_blocked")
    codes = sorted(result.code for result in results)
    assert codes.count("INVALID_PIN") == 4
    assert codes.count("OPERATOR_BLOCKED") == 6
    assert len(blocks) == 1
    assert (lockout.failed_count, lockout.lock_level) == (0, 1)

