"""Fixtures of the operational module tests.

Companies, roles and headers come from the inventory tests (imported by name, which registers
them in this folder too). The counter session (wrong pairing codes, PIN counters) is bound to
the rolled-back test session, except in the tests that prove it survives the rollback: those
use real sessions and clean up what they wrote.
"""

import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.security.password import _hash
from src.modules.operational import security
from src.modules.operational.database.model import (
    OperationalDevice,
    OperationalDeviceEvent,
    OperationalPairingAttempt,
    OperationalPairingCode,
    OperatorLockout,
    OperatorPin,
)
from src.modules.operational.services.devices import OperationalDeviceContext

# Fixtures of the inventory tests reused here
from tests.modules.inventory.conftest import (  # noqa: F401
    admin_a,
    admin_b,
    as_admin,
    as_admin_b,
    as_cook,
    as_stockist,
    company_a,
    company_b,
    cook_a,
    error,
    stockist_a,
)
from tests.modules.production.conftest import *  # noqa: F401,F403 - kitchen, recipes, lots and orders
from tests.modules.production.conftest import ORDERS_URL, open_order, selection  # noqa: F401
from tests.modules.team.conftest import bearer, create_company, create_member  # noqa: F401

API ="/api/v1/operational"
COOKIE = "ristoapp_device"


@pytest.fixture(autouse=True)
def counter_on_test_session(db_session):
    """The counter session is the test session: what it commits is rolled back after the test."""
    from src.main import app
    from src.modules.operational.dependencies import get_counter_session

    async def override() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_counter_session] = override
    yield
    app.dependency_overrides.pop(get_counter_session, None)


async def insert_device(
    session: AsyncSession,
    company,
    created_by: uuid.UUID,
    *,
    name: str = "Bancada quente",
    status: str = "active",
    last_seen_at: datetime | None = None,
) -> tuple[OperationalDevice, str | None]:
    """A device straight in the database; an active or revoked one gets a token."""
    token = security.generate_device_token() if status != "pending" else None
    device = OperationalDevice(
        company_id=company.id,
        created_by=created_by,
        name=name,
        status=status,
        token_hash=security.hash_device_token(token) if token else None,
        paired_at=datetime.now(UTC) if token else None,
        revoked_at=datetime.now(UTC) if status == "revoked" else None,
        last_seen_at=last_seen_at,
    )
    session.add(device)
    await session.flush()
    return device, token


async def insert_code(
    session: AsyncSession, device: OperationalDevice, created_by: uuid.UUID, *, code: str = "K7QM9X", **columns
) -> OperationalPairingCode:
    row = OperationalPairingCode(
        company_id=device.company_id,
        created_by=created_by,
        device_id=device.id,
        code_hash=security.hash_pairing_code(code),
        expires_at=columns.pop("expires_at", datetime.now(UTC) + timedelta(minutes=10)),
        **columns,
    )
    session.add(row)
    await session.flush()
    return row


@pytest.fixture
def make_device(db_session, company_a, admin_a, admin_b):
    """make_device(company=None, **columns) -> (device, token), company A by default."""

    async def factory(company=None, **columns):
        company = company or company_a
        creator = admin_a[0].id if company.id == company_a.id else admin_b[0].id
        return await insert_device(db_session, company, creator, **columns)

    return factory


def device_cookie(token: str | None) -> dict[str, str]:
    return {"Cookie": f"{COOKIE}={token}"} if token else {}


@pytest.fixture
async def client_at(db_session):
    """client_at(ip): an HTTP client whose requests come from that IP."""
    from src.core.database.session import get_db
    from src.main import app

    async def override_get_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    clients: list[AsyncClient] = []

    def factory(ip: str) -> AsyncClient:
        client = AsyncClient(transport=ASGITransport(app=app, client=(ip, 50000)), base_url="http://test")
        clients.append(client)
        return client

    try:
        yield factory
    finally:
        for client in clients:
            await client.aclose()
        app.dependency_overrides.pop(get_db, None)


async def events_of(session: AsyncSession, device_id: uuid.UUID) -> list[OperationalDeviceEvent]:
    rows = await session.scalars(
        select(OperationalDeviceEvent)
        .where(OperationalDeviceEvent.device_id == device_id)
        .order_by(OperationalDeviceEvent.created_at, OperationalDeviceEvent.id)
    )
    return list(rows)


async def purge_operational(session: AsyncSession, company_id: uuid.UUID) -> None:
    """Remove the operational rows of a company committed by a test (test code only)."""
    await session.execute(delete(OperatorPin).where(OperatorPin.company_id == company_id))
    await session.execute(delete(OperatorLockout).where(OperatorLockout.company_id == company_id))
    await session.execute(delete(OperationalDeviceEvent).where(OperationalDeviceEvent.company_id == company_id))
    await session.execute(delete(OperationalPairingCode).where(OperationalPairingCode.company_id == company_id))
    await session.execute(delete(OperationalDevice).where(OperationalDevice.company_id == company_id))


async def purge_attempts(session: AsyncSession, ips: list[str]) -> None:
    await session.execute(delete(OperationalPairingAttempt).where(OperationalPairingAttempt.ip.in_(ips)))


PIN = "4821"
PASSWORD = "Senha@2026"


@lru_cache
def hashed(secret: str) -> str:
    """Argon2id hash computed once per value: the suite does not pay one hash per test."""
    return _hash(secret)


async def give_pin(session: AsyncSession, user, company, pin: str = PIN) -> None:
    session.add(OperatorPin(user_id=user.id, company_id=company.id, pin_hash=hashed(pin)))
    await session.flush()


def context_of(device: OperationalDevice) -> OperationalDeviceContext:
    return OperationalDeviceContext(device_id=device.id, company_id=device.company_id, device_name=device.name)


@pytest.fixture
def make_cook(db_session, company_a):
    """make_cook(name, company=None, pin=PIN | None, **member) -> user, with a PIN unless pin=None."""

    async def factory(name: str = "Marcos", company=None, *, pin: str | None = PIN, **member):
        company = company or company_a
        member.setdefault("password_hash", hashed(PASSWORD))
        user, _ = await create_member(db_session, company, name=name, role=member.pop("role", "cook"), **member)
        if pin is not None:
            await give_pin(db_session, user, company, pin)
        return user

    return factory
