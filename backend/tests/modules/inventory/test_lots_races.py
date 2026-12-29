"""Races between the writes of a lot (Inventory 17 to 19, production decision 20 of the inventory).

Real sessions and commits; every request pauses right after reading the lot, so without the
item lock both writes would see the same lot state. Each test was proved with the row locks
switched off: it fails (double loss, duplicated leftover, stored stock taken twice).
"""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import assert_lot_invariants, seed_committed_lot

pytestmark = pytest.mark.anyio


@pytest.fixture
def slow_lot_read(monkeypatch):
    original = repository.get_lot

    async def slow(*args, **kwargs):
        lot = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return lot

    monkeypatch.setattr(repository, "get_lot", slow)


async def _both(company_data, *calls):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return await asyncio.gather(*(client.post(url, json=body, headers=company_data[who]) for url, body, who in calls))


async def _wastes(company_data, item) -> int:
    async with company_data["factory"]() as session:
        return await session.scalar(
            select(func.count()).select_from(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "waste")
        )


async def test_two_discards_of_the_same_lot_post_one_loss(committed_company, slow_lot_read):
    """Two "Descartar lote" at once (decision 69; the cook left with Inventory 39): one loss, the other sees the lot depleted."""
    item, lot = await seed_committed_lot(committed_company, expires_in=-1)
    url = f"/api/v1/inventory/lots/{lot.id}/discard"

    responses = await _both(committed_company, (url, {"justification": "Validade vencida na câmara"}, "admin"), (url, {"justification": "Validade vencida na câmara"}, "admin"))

    assert sorted(r.status_code for r in responses) == [200, 409]
    assert next(r for r in responses if r.status_code == 409).json()["error"]["code"] == "LOT_DEPLETED"
    assert await _wastes(committed_company, item) == 1
    async with committed_company["factory"]() as session:
        await assert_lot_invariants(session, item)
