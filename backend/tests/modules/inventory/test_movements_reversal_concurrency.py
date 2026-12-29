"""Two reversals of the same line under real concurrency (Transactions 04 · case 25).

Real sessions and commits; each request pauses 0.2 s right after checking "already
reversed", so without the item lock both would pass that check.
"""

import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, update

from src.main import app
from src.modules.auth.database.model import User
from src.modules.auth.security.password import hash_password
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
def slow_reversed_check(monkeypatch):
    original = repository.is_reversed

    async def slow(*args, **kwargs):
        reversed_ = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return reversed_

    monkeypatch.setattr(repository, "is_reversed", slow)


@pytest.fixture
async def purchase(committed_company, item_payload) -> str:
    """An admin with a real password, an item with 10 kg and a purchase of 2 kg."""
    async with committed_company["factory"]() as session:
        await session.execute(
            update(User)
            .where(User.id == committed_company["admin_id"])
            .values(password_hash=await hash_password(ADMIN_PASSWORD))
        )
        await session.commit()
    admin = committed_company["admin"]
    body = item_payload(
        category_id=str(committed_company["category"].id), group_id=str(committed_company["group"].id),
        packages=[],
        initial_stock={"quantity": "10", "unit": "kg"},
        initial_cost={"total_value": "100.00"},
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        item = await client.post(ITEMS_URL, json=body, headers=admin)
        assert item.status_code == 201, item.text
        line = await client.post(
            URL,
            json={"movement_type": "purchase", "item_id": item.json()["data"]["id"], "quantity": "2", "unit": "kg", "cost": {"total_value": "20.00"}},
            headers=admin,
        )
        assert line.status_code == 201, line.text
    return line.json()["data"]["id"]


async def test_two_reversals_of_the_same_line(committed_company, purchase, slow_reversed_check):
    """Transactions 04 · case 25."""
    body = {"password": ADMIN_PASSWORD, "reason": "Lançado em duplicidade pelo turno da noite."}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        responses = await asyncio.gather(
            *(
                client.post(f"{URL}/{purchase}/reversal", json=body, headers=committed_company["admin"])
                for _ in range(2)
            )
        )

    assert sorted(response.status_code for response in responses) == [201, 409]
    refused = next(response for response in responses if response.status_code == 409)
    assert refused.json()["error"]["code"] == "MOVEMENT_ALREADY_REVERSED"
    async with committed_company["factory"]() as session:
        reversals = await session.scalar(
            select(func.count()).select_from(StockMovement).where(StockMovement.reversal_of_id == uuid.UUID(purchase))
        )
    assert reversals == 1
