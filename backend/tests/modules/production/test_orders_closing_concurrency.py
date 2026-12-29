"""Two closings of the same order under real concurrency (Production 02 · cases 21 and 22).

Real sessions and commits; each action pauses 0.2 s right after reading the order, so
without the order lock both would see it pending.
"""

import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import StockMovement
from src.modules.production.database import repository
from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL, seed_committed_molho, selection

pytestmark = pytest.mark.anyio

UNUSED = {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}


@pytest.fixture
def slow_order_read(monkeypatch):
    original = repository.get_order

    async def slow(*args, **kwargs):
        order = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return order

    monkeypatch.setattr(repository, "get_order", slow)


@pytest.fixture
async def opened(committed_production_company):
    """Molho 15 L opened and committed."""
    setup = committed_production_company
    molho = await seed_committed_molho(setup)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(ORDERS_URL, json=selection((molho, "15")), headers=setup["admin"])
    assert response.status_code == 201, response.text
    return setup | {"order_id": response.json()["data"][0]["id"]}


async def _outputs(setup) -> int:
    async with setup["factory"]() as session:
        return await session.scalar(
            select(func.count())
            .select_from(StockMovement)
            .where(
                StockMovement.reference_id == uuid.UUID(setup["order_id"]),
                StockMovement.movement_type == "production_output",
            )
        )


async def test_two_completions_close_the_order_once(opened, slow_order_read):
    """Case 21."""
    url = f"{ORDERS_URL}/{opened['order_id']}/completion"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        responses = await asyncio.gather(
            client.post(url, json={"actual_quantity": "15"}, headers=opened["admin"]),
            client.post(url, json={"actual_quantity": "14"}, headers=opened["admin"]),
        )

    assert sorted(response.status_code for response in responses) == [200, 409]
    refused = next(response for response in responses if response.status_code == 409)
    assert refused.json()["error"]["code"] == "ORDER_NOT_PENDING"
    assert await _outputs(opened) == 1


async def test_a_completion_and_a_cancellation_never_both_win(opened, slow_order_read):
    """Case 22: the order follows the winner; ledger lines only if the completion won."""
    base = f"{ORDERS_URL}/{opened['order_id']}"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        completion, cancellation = await asyncio.gather(
            client.post(f"{base}/completion", json={"actual_quantity": "15"}, headers=opened["admin"]),
            client.post(f"{base}/cancellation", json=UNUSED, headers=opened["admin"]),
        )

    assert sorted([completion.status_code, cancellation.status_code]) == [200, 409]
    async with opened["factory"]() as session:
        order = await session.get(ProductionOrder, uuid.UUID(opened["order_id"]))
    if completion.status_code == 200:
        assert (order.status, await _outputs(opened)) == ("completed", 1)
    else:
        assert (order.status, order.cancel_kind, await _outputs(opened)) == ("cancelled", "unused", 0)
