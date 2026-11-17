"""Operational 01: device registration, pairing and revocation."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.modules.auth.database.model import Company, User
from src.modules.operational.database.model import (
    OperationalDevice,
    OperationalPairingAttempt,
    OperationalPairingCode,
)
from src.modules.operational.services import devices as devices_service
from tests.modules.operational.conftest import (
    API,
    COOKIE,
    create_company,
    create_member,
    device_cookie,
    error,
    events_of,
    insert_code,
    insert_device,
    purge_attempts,
    purge_operational,
)

pytestmark = pytest.mark.anyio

DEVICES = f"{API}/devices"
PAIR = f"{API}/pair"
DEVICE = f"{API}/device"


async def _create(client, headers, name="Bancada quente"):
    return await client.post(DEVICES, json={"name": name}, headers=headers)


async def _pair(client, code: str, **headers):
    response = await client.post(PAIR, json={"code": code}, headers=headers or None)
    client.cookies.clear()  # each test sends the device cookie explicitly
    return response


# --- registration (cases 1 and 2) -----------------------------------------------------------------


async def test_create_device_returns_pending_device_and_code(client, as_admin, db_session):
    """Operational 01 · case 1."""
    before = datetime.now(UTC)
    response = await _create(client, as_admin, "  Bancada quente  ")

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["device"]["name"] == "Bancada quente"
    assert data["device"]["status"] == "pending"
    assert data["device"]["paired_at"] is None
    code = data["pairing_code"]
    assert len(code["code"]) == 6
    expires_at = datetime.fromisoformat(code["expires_at"])
    assert before + timedelta(minutes=9) < expires_at <= datetime.now(UTC) + timedelta(minutes=10)
    events = await events_of(db_session, uuid.UUID(data["device"]["id"]))
    assert [event.type for event in events] == ["device_created"]
    assert response.headers["cache-control"] == "no-store"


async def test_create_device_refuses_blank_and_repeated_names(client, as_admin, make_device):
    """Operational 01 · case 2."""
    await make_device(name="Bancada Quente")
    await make_device(name="Copa", status="revoked")

    blank = await _create(client, as_admin, "   ")
    repeated = await _create(client, as_admin, "bancada quente")
    revoked_name = await _create(client, as_admin, "Copa")

    assert blank.status_code == 422
    assert repeated.status_code == 409
    assert error(repeated)["code"] == "DEVICE_NAME_TAKEN"
    assert revoked_name.status_code == 201  # a revoked device frees its name


@pytest.mark.parametrize("role", ["cook", "stockist"])
async def test_device_admin_routes_refuse_other_roles(client, role, as_cook, as_stockist):
    headers = {"cook": as_cook, "stockist": as_stockist}[role]

    assert (await _create(client, headers)).status_code == 403
    assert (await client.get(DEVICES, headers=headers)).status_code == 403


async def test_list_devices_shows_status_and_last_seen(client, as_admin, make_device, company_b):
    seen = datetime.now(UTC) - timedelta(hours=1)
    await make_device(name="Copa", status="pending")
    await make_device(name="Bancada", last_seen_at=seen)
    await make_device(company_b, name="Outra empresa")

    response = await client.get(DEVICES, headers=as_admin)

    assert response.status_code == 200
    rows = response.json()["data"]
    assert [(row["name"], row["status"]) for row in rows] == [("Bancada", "active"), ("Copa", "pending")]
    assert datetime.fromisoformat(rows[0]["last_seen_at"]) == seen
    assert "token_hash" not in rows[0]


# --- pairing (cases 3, 4, 8 and 11) -----------------------------------------------------------------


async def test_pair_sets_the_device_cookie_and_activates(client, as_admin, db_session):
    """Operational 01 · case 3."""
    created = (await _create(client, as_admin)).json()["data"]
    code = created["pairing_code"]["code"]

    response = await _pair(client, f" {code[:3].lower()}-{code[3:]} ")

    assert response.status_code == 200
    assert response.json()["data"] == {"device": {"id": created["device"]["id"], "name": "Bancada quente"}}
    cookie = response.headers["set-cookie"]
    assert cookie.startswith(f"{COOKIE}=odt_")
    for attribute in ("HttpOnly", "Path=/api/v1/operational", "Max-Age=34560000", "SameSite=lax"):
        assert attribute in cookie
    device = await db_session.scalar(select(OperationalDevice).where(OperationalDevice.id == uuid.UUID(created["device"]["id"])))
    assert device.status == "active"
    assert device.paired_at is not None
    # sorted: now() is the same for every row of the single test transaction
    assert sorted(event.type for event in await events_of(db_session, device.id)) == ["device_created", "device_paired"]


@pytest.mark.parametrize("state", ["used", "expired", "invalidated", "unknown", "malformed"])
async def test_pair_refuses_used_expired_and_invalidated_codes_alike(client, make_device, admin_a, db_session, state):
    """Operational 01 · case 4."""
    device, _ = await make_device(status="pending")
    now = datetime.now(UTC)
    columns = {
        "used": {"used_at": now},
        "expired": {"expires_at": now - timedelta(seconds=1)},
        "invalidated": {"invalidated_at": now},
    }.get(state, {})
    await insert_code(db_session, device, admin_a[0].id, code="K7QM9X", **columns)
    typed = {"unknown": "ZZZZZZ", "malformed": "K7QM9"}.get(state, "K7QM9X")

    response = await _pair(client, typed)

    assert response.status_code == 400
    assert error(response) == {
        "code": "INVALID_PAIRING_CODE",
        "message": "Código inválido ou expirado.",
        "field": "code",
        "details": [],
    }
    assert "set-cookie" not in response.headers


async def test_used_code_does_not_pair_again(client, as_admin):
    """Operational 01 §9: a code pairs once."""
    code = (await _create(client, as_admin)).json()["data"]["pairing_code"]["code"]

    assert (await _pair(client, code)).status_code == 200
    assert error(await _pair(client, code))["code"] == "INVALID_PAIRING_CODE"


async def test_token_and_code_never_appear_in_columns_nor_bodies(client, as_admin, db_session):
    """Operational 01 · case 8."""
    created = await _create(client, as_admin)
    code = created.json()["data"]["pairing_code"]["code"]
    paired = await _pair(client, code)
    token = paired.cookies[COOKIE]
    current = await client.get(DEVICE, headers=device_cookie(token))
    listed = await client.get(DEVICES, headers=as_admin)

    for response in (paired, current, listed):
        assert token not in response.text
    assert code not in listed.text
    values = []
    for table in ("operational_devices", "operational_pairing_codes", "operational_device_events"):
        values += [str(value) for row in (await db_session.execute(text(f"SELECT * FROM {table}"))).all() for value in row]
    dump = " ".join(values)
    assert token not in dump
    assert code not in dump


async def test_pair_refuses_a_foreign_origin(client, as_admin):
    """Operational 01 · case 11."""
    code = (await _create(client, as_admin)).json()["data"]["pairing_code"]["code"]

    response = await _pair(client, code, origin="https://evil.example.com")

    assert response.status_code == 403
    assert (await _pair(client, code, origin="http://localhost:5173")).status_code == 200


# --- limits (cases 5 and 6) ---------------------------------------------------------------------------


async def test_ten_failures_block_the_ip_but_not_another(client_at, as_admin, db_session):
    """Operational 01 · case 5."""
    attacker = client_at("198.51.100.7")
    other = client_at("198.51.100.8")
    code = (await _create(attacker, as_admin)).json()["data"]["pairing_code"]["code"]
    for _ in range(10):
        assert error(await _pair(attacker, "ZZZZZZ"))["code"] == "INVALID_PAIRING_CODE"

    blocked = await _pair(attacker, code)  # even the right code

    assert blocked.status_code == 423
    assert error(blocked)["code"] == "PAIRING_BLOCKED"
    until = datetime.fromisoformat(error(blocked)["details"][0]["message"])
    assert error(blocked)["details"][0]["field"] == "locked_until"
    assert datetime.now(UTC) + timedelta(minutes=9) < until <= datetime.now(UTC) + timedelta(minutes=10)
    assert (await _pair(other, code)).status_code == 200


async def test_old_failures_leave_the_window(client_at, as_admin, db_session):
    """Operational 01 §6: only the last 10 minutes count."""
    ip = "198.51.100.9"
    old = datetime.now(UTC) - timedelta(minutes=11)
    db_session.add_all([OperationalPairingAttempt(ip=ip, failed_at=old) for _ in range(10)])
    await db_session.flush()
    client = client_at(ip)
    code = (await _create(client, as_admin)).json()["data"]["pairing_code"]["code"]

    assert (await _pair(client, code)).status_code == 200


async def test_global_ceiling_blocks_every_ip(client_at, as_admin, db_session):
    """Operational 01 · case 6."""
    now = datetime.now(UTC)
    db_session.add_all(
        [OperationalPairingAttempt(ip=f"203.0.113.{n % 250}", failed_at=now - timedelta(seconds=n)) for n in range(200)]
    )
    await db_session.flush()
    client = client_at("192.0.2.1")
    code = (await _create(client, as_admin)).json()["data"]["pairing_code"]["code"]

    response = await _pair(client, code)

    assert response.status_code == 423
    assert error(response)["code"] == "PAIRING_BLOCKED"


async def test_wrong_code_survives_the_rollback_of_the_request(client, db_engine):
    """Operational 01 · case 7: the attempt is committed in a session of its own."""
    from src.main import app
    from src.modules.operational.dependencies import get_counter_session

    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    ip = "127.0.0.1"

    async def real_counter():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_counter_session] = real_counter
    started = datetime.now(UTC)
    try:
        response = await _pair(client, "ZZZZZZ")
        assert response.status_code == 400
        async with factory() as fresh:  # outside the test transaction, which is never committed
            count = await fresh.scalar(
                select(func.count())
                .select_from(OperationalPairingAttempt)
                .where(OperationalPairingAttempt.ip == ip, OperationalPairingAttempt.failed_at >= started)
            )
        assert count == 1
    finally:
        async with factory() as cleanup:
            await cleanup.execute(
                delete(OperationalPairingAttempt).where(
                    OperationalPairingAttempt.ip == ip, OperationalPairingAttempt.failed_at >= started
                )
            )
            await cleanup.commit()


# --- revocation and new code (cases 9, 10 and 12) ---------------------------------------------------------


async def test_revoked_device_gets_device_revoked_and_cannot_be_revoked_twice(client, as_admin, make_device, db_session):
    """Operational 01 · case 9."""
    device, token = await make_device()
    assert (await client.get(DEVICE, headers=device_cookie(token))).status_code == 200

    revoked = await client.post(f"{DEVICES}/{device.id}/revoke", headers=as_admin)
    after = await client.get(DEVICE, headers=device_cookie(token))
    again = await client.post(f"{DEVICES}/{device.id}/revoke", headers=as_admin)

    assert revoked.status_code == 200
    assert revoked.json()["data"]["status"] == "revoked"
    assert revoked.json()["data"]["revoked_at"] is not None
    assert after.status_code == 401
    assert error(after)["code"] == "DEVICE_REVOKED"
    assert again.status_code == 409
    assert error(again)["code"] == "DEVICE_ALREADY_REVOKED"
    assert [event.type for event in await events_of(db_session, device.id)] == ["device_revoked"]


async def test_revocation_invalidates_the_pending_code(client, as_admin):
    created = (await _create(client, as_admin)).json()["data"]

    await client.post(f"{DEVICES}/{created['device']['id']}/revoke", headers=as_admin)

    assert error(await _pair(client, created["pairing_code"]["code"]))["code"] == "INVALID_PAIRING_CODE"


@pytest.mark.parametrize("status", ["active", "revoked"])
async def test_new_code_drops_the_current_device_and_pairs_again(client, as_admin, make_device, admin_a, db_session, status):
    """Operational 01 · case 10."""
    device, token = await make_device(status=status)
    previous = await insert_code(db_session, device, admin_a[0].id, code="ABCDEF")

    issued = await client.post(f"{DEVICES}/{device.id}/pairing-code", headers=as_admin)
    old_cookie = await client.get(DEVICE, headers=device_cookie(token))
    old_code = await _pair(client, "ABCDEF")
    paired = await _pair(client, issued.json()["data"]["code"])

    assert issued.status_code == 201
    assert old_cookie.status_code == 401
    assert error(old_cookie)["code"] == "DEVICE_NOT_PAIRED"
    assert error(old_code)["code"] == "INVALID_PAIRING_CODE"
    await db_session.refresh(previous)
    assert previous.invalidated_at is not None
    assert paired.status_code == 200
    new_cookie = await client.get(DEVICE, headers=device_cookie(paired.cookies[COOKIE]))
    assert new_cookie.json()["data"] == {"id": str(device.id), "name": "Bancada quente", "status": "active"}
    await db_session.refresh(device)
    assert device.revoked_at is None
    assert device.paired_by == admin_a[0].id
    assert sorted(event.type for event in await events_of(db_session, device.id)) == ["device_paired", "pairing_code_issued"]


async def test_device_route_refuses_a_missing_or_unknown_cookie(client):
    """Operational 01 §6: DEVICE_NOT_PAIRED without cookie or with an unknown token."""
    for headers in ({}, device_cookie("odt_unknown")):
        response = await client.get(DEVICE, headers=headers)
        assert response.status_code == 401
        assert error(response)["code"] == "DEVICE_NOT_PAIRED"


async def test_admin_of_another_company_cannot_see_nor_touch_the_device(client, as_admin_b, make_device):
    """Operational 01 · case 12."""
    device, _ = await make_device()

    listed = await client.get(DEVICES, headers=as_admin_b)
    revoked = await client.post(f"{DEVICES}/{device.id}/revoke", headers=as_admin_b)
    issued = await client.post(f"{DEVICES}/{device.id}/pairing-code", headers=as_admin_b)

    assert listed.json()["data"] == []
    assert revoked.status_code == 404
    assert issued.status_code == 404
    assert error(issued)["code"] == "DEVICE_NOT_FOUND"


# --- last_seen_at (case 14) ---------------------------------------------------------------------------------


async def test_last_seen_is_written_at_most_every_five_minutes(client, make_device, db_session):
    """Operational 01 · case 14."""
    device, token = await make_device(last_seen_at=datetime.now(UTC) - timedelta(minutes=6))

    first = await client.get(DEVICE, headers=device_cookie(token))
    await db_session.refresh(device)
    seen = device.last_seen_at
    second = await client.get(DEVICE, headers=device_cookie(token))
    await db_session.refresh(device)

    assert seen > datetime.now(UTC) - timedelta(minutes=1)
    assert device.last_seen_at == seen
    assert f"{COOKIE}=" in first.headers.get("set-cookie", "")  # renewed with last_seen_at
    assert "set-cookie" not in second.headers


# --- race (case 13) -----------------------------------------------------------------------------------------


async def test_two_simultaneous_pairings_with_one_code_have_one_winner(db_engine, monkeypatch):
    """Operational 01 · case 13: the code is locked, the second pairing sees it used."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    ips = ["192.0.2.201", "192.0.2.202"]
    async with factory() as session:
        company = await create_company(session, "Corrida")
        admin, _ = await create_member(session, company, name="Admin C", role="admin")
        device, _ = await insert_device(session, company, admin.id, status="pending")
        await insert_code(session, device, admin.id, code="RACE22")
        await session.commit()

    read_code = devices_service.repository.get_pairing_code_for_update

    async def slow_read(session: AsyncSession, code_hash: str):
        found = await read_code(session, code_hash)
        await asyncio.sleep(0.3)  # both requests hold the code read before either writes
        return found

    monkeypatch.setattr(devices_service.repository, "get_pairing_code_for_update", slow_read)

    async def attempt(ip: str):
        async with factory() as session, factory() as counter:
            try:
                return await devices_service.pair(session, counter, ip=ip, raw_code="RACE22")
            except Exception as exc:  # noqa: BLE001 - the loser's AppError is the result
                return exc

    try:
        results = await asyncio.gather(*(attempt(ip) for ip in ips))
        winners = [result for result in results if isinstance(result, tuple)]
        losers = [result for result in results if not isinstance(result, tuple)]
        assert len(winners) == 1
        assert [getattr(loser, "code", None) for loser in losers] == ["INVALID_PAIRING_CODE"]
    finally:
        async with factory() as cleanup:
            await purge_operational(cleanup, company.id)
            await purge_attempts(cleanup, ips)
            await cleanup.execute(delete(User).where(User.id == admin.id))
            await cleanup.execute(delete(Company).where(Company.id == company.id))
            await cleanup.commit()


async def test_migrated_tables_match_the_models(db_session):
    """Operational 01 §9: the unique name index is partial (revoked devices free their name)."""
    definition = await db_session.scalar(
        text("SELECT indexdef FROM pg_indexes WHERE indexname = 'uq_operational_devices_company_name'")
    )

    assert "lower" in definition and "revoked" in definition
    assert OperationalPairingCode.__tablename__ in (
        await db_session.scalar(text("SELECT string_agg(tablename, ',') FROM pg_tables WHERE tablename LIKE 'operational_%'"))
    )
