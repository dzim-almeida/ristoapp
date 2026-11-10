"""Races between the writes of a lot (Inventory 17 to 19, production decision 20 of the inventory).

Real sessions and commits; every request pauses right after reading the lot, so without the
item lock both writes would see the same lot state. Each test was proved with the row locks
switched off: it fails (double loss, duplicated leftover, stored stock taken twice).
"""

import asyncio
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockLot, StockLotPortion, StockMovement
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
    """Two "Descartar lote" at once (decision 69): one loss, the other sees the lot depleted."""
    item, lot = await seed_committed_lot(committed_company, expires_in=-1)
    url = f"/api/v1/inventory/lots/{lot.id}/discard"

    responses = await _both(committed_company, (url, None, "admin"), (url, None, "cook"))

    assert sorted(r.status_code for r in responses) == [200, 409]
    assert next(r for r in responses if r.status_code == 409).json()["error"]["code"] == "LOT_DEPLETED"
    assert await _wastes(committed_company, item) == 1
    async with committed_company["factory"]() as session:
        await assert_lot_invariants(session, item)


async def test_separation_and_a_saida_with_lot_never_take_the_same_stored(committed_company, slow_lot_read):
    """2 L stored in a whole lot: separating 1.5 L and a Saída of 1.5 L from it at once (decision 62)."""
    item, lot = await seed_committed_lot(committed_company, quantity=2000)

    responses = await _both(
        committed_company,
        ("/api/v1/inventory/separations", {"lot_id": str(lot.id), "quantity": "1.5"}, "cook"),
        (
            "/api/v1/inventory/movements",
            {"movement_type": "production_use", "item_id": str(item.id), "quantity": "1.5", "unit": "l", "reason": "Serviço", "lot_id": str(lot.id)},
            "admin",
        ),
    )

    codes = sorted(r.status_code for r in responses)
    assert codes == [201, 409]
    refused = next(r for r in responses if r.status_code == 409).json()["error"]["code"]
    assert refused in {"INSUFFICIENT_STORED_STOCK", "SEPARATED_STOCK_LOCKED"}
    async with committed_company["factory"]() as session:
        stored = await session.scalar(select(StockLot.balance).where(StockLot.id == lot.id))
        separated = (await repository.separated_by_lot(session, company_id=lot.company_id, lot_ids=[lot.id])).get(lot.id, Decimal(0))
        assert stored - separated >= 0
        await assert_lot_invariants(session, item)


async def test_two_returns_of_the_same_lot_leave_one_leftover(committed_company, slow_lot_read):
    """Two partial returns of the same pot at once (decision 80): one leftover, the other is refused."""
    item, lot = await seed_committed_lot(committed_company, quantity=4000, portions=(2, 2000), separated=2000)
    async with committed_company["factory"]() as session:
        portion = await session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 1))
    body = {"lot_id": str(lot.id), "portions": [{"portion_id": str(portion.id), "outcome": "intact"}]}

    responses = await _both(
        committed_company, ("/api/v1/inventory/separations/returns", body, "admin"), ("/api/v1/inventory/separations/returns", body, "cook")
    )

    assert sorted(r.status_code for r in responses) == [201, 409]
    assert next(r for r in responses if r.status_code == 409).json()["error"]["code"] == "NOTHING_SEPARATED"


async def test_two_expired_losses_of_the_same_separated_post_one_loss(committed_company, slow_lot_read):
    """Two expired losses of the same separated at once (decision 64)."""
    item, lot = await seed_committed_lot(committed_company, quantity=2000, expires_in=-1, separated=2000)
    body = {"lot_id": str(lot.id)}

    responses = await _both(
        committed_company,
        ("/api/v1/inventory/separations/expired-losses", body, "admin"),
        ("/api/v1/inventory/separations/expired-losses", body, "cook"),
    )

    assert sorted(r.status_code for r in responses) == [201, 409]
    assert await _wastes(committed_company, item) == 1
    async with committed_company["factory"]() as session:
        await assert_lot_invariants(session, item)
