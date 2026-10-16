"""Two outgoing movements of the same item under real concurrency (Transactions 02 · case 25).

Real sessions and commits; each request pauses 0.2 s right after reading the balance, so
without the item lock both would read 10 kg.
"""

import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import ITEMS_URL

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
def slow_balance_read(monkeypatch):
    original = repository.latest_line

    async def slow(*args, **kwargs):
        line = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return line

    monkeypatch.setattr(repository, "latest_line", slow)


async def test_two_outgoing_movements_never_read_the_same_balance(committed_company, item_payload, slow_balance_read):
    """Transactions 02 · case 25: 10 kg, two outgoing movements of 7 kg at once."""
    admin, factory = committed_company["admin"], committed_company["factory"]
    body = item_payload(
        category_id=str(committed_company["category"].id),
        packages=[],
        initial_stock={"quantity": "10", "unit": "kg"},
        initial_cost={"total_value": "100.00"},
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post(ITEMS_URL, json=body, headers=admin)
        assert created.status_code == 201, created.text
        item_id = created.json()["data"]["id"]
        outgoing = {"movement_type": "production_use", "item_id": item_id, "quantity": "7", "unit": "kg", "reason": "Uso"}

        responses = await asyncio.gather(*(client.post(URL, json=outgoing, headers=admin) for _ in range(2)))

    assert sorted(response.status_code for response in responses) == [201, 409]
    refused = next(response for response in responses if response.status_code == 409)
    assert refused.json()["error"]["code"] == "INSUFFICIENT_STOCK"
    async with factory() as session:
        in_item = StockMovement.item_id == uuid.UUID(item_id)
        total = await session.scalar(select(func.sum(StockMovement.quantity)).where(in_item))
        last = await session.scalar(
            select(StockMovement.balance_after).where(in_item).order_by(StockMovement.entry_number.desc()).limit(1)
        )
    assert total == last == 3000
