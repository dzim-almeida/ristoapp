"""A reading inside an order against its closing, under real concurrency (Production 20 · case 12).

Real sessions and commits; the order is locked first by both, so a reading either enters before
the closing or finds the order closed.
"""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import ConservationMode, StockLabelUse, StockLot, StockLotPortion, StockMovement
from src.modules.inventory import public as inventory_public
from src.modules.production.database import repository as production_repository
from tests.modules.production.conftest import ORDERS_URL, seed_committed_molho, selection

pytestmark = pytest.mark.anyio


@pytest.fixture
def slow_order_lock(monkeypatch):
    """The order lock is held a while; the reading waits a while before it writes."""
    original, reading = production_repository.get_order, inventory_public.use_label

    async def slow(*args, **kwargs):
        order = await original(*args, **kwargs)
        if kwargs.get("for_update"):
            await asyncio.sleep(0.3)
        return order

    async def slow_reading(*args, **kwargs):
        await asyncio.sleep(0.4)
        return await reading(*args, **kwargs)

    monkeypatch.setattr(production_repository, "get_order", slow)
    monkeypatch.setattr(inventory_public, "use_label", slow_reading)


async def _label(setup, molho) -> StockLot:
    """A lot of the Molho itself, in 2 portions, to be read inside another order."""
    async with setup["factory"]() as session:
        mode = await session.scalar(select(ConservationMode).where(ConservationMode.company_id == setup["company"].id))
        now = datetime.now(UTC)
        lot = StockLot(
            company_id=setup["company"].id, created_by=setup["admin_id"], item_id=molho.inventory_item_id, code="OP-2026-900",
            origin="production", reference_id=uuid.uuid4(), conservation_mode_id=mode.id, conservation_mode_name=mode.name,
            temperature_range=mode.temperature_range, shelf_life_hours=72, produced_at=now - timedelta(hours=1),
            expires_at=now + timedelta(hours=48), origin_unlotted=False, initial_quantity=Decimal(1000), balance=Decimal(1000),
            portioning="portions", portion_quantity=Decimal(500), portion_count=2, created_by_name="Admin C",
        )  # fmt: skip
        session.add(lot)
        await session.flush()
        session.add(
            StockMovement(
                company_id=setup["company"].id, created_by=setup["admin_id"], item_id=molho.inventory_item_id,
                movement_type="initial_balance", input_quantity=Decimal(1000), input_unit="ml", applied_factor=Decimal(1),
                quantity=Decimal(1000), total_value=Decimal("10.00"), unit_cost=Decimal("0.01"),
                average_cost_after=Decimal("0.01"), actor_name="Admin C", balance_after=Decimal(1000),
            )
        )  # fmt: skip
        for number in (1, 2):
            session.add(StockLotPortion(company_id=setup["company"].id, lot_id=lot.id, number=number, kind="portion", quantity=Decimal(500), status="stored"))
        await session.commit()
    return lot


@pytest.mark.parametrize("closing", ["completion", "cancellation"])
async def test_a_reading_and_a_closing(committed_production_company, slow_order_lock, closing):
    setup = committed_production_company
    molho = await seed_committed_molho(setup)
    body = {"actual_quantity": "3"} if closing == "completion" else {"kind": "unused", "justification": "Mudança no cardápio do dia"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        opened = await client.post(ORDERS_URL, json=selection((molho, "3")), headers=setup["admin"])
        order_id = opened.json()["data"][0]["id"]
        lot = await _label(setup, molho)
        reading = {"lot_id": str(lot.id), "portion_number": 1}
        read, closed = await asyncio.wait_for(
            asyncio.gather(
                client.post(f"{ORDERS_URL}/{order_id}/label-uses", json=reading, headers=setup["cook"]),
                client.post(f"{ORDERS_URL}/{order_id}/{closing}", json=body, headers=setup["admin"]),
            ),
            timeout=30,
        )

    async with setup["factory"]() as session:
        uses = await session.scalar(select(func.count()).select_from(StockLabelUse).where(StockLabelUse.reference_id == uuid.UUID(order_id)))
    if read.status_code == 201:
        assert closed.status_code == (200 if closing == "completion" else 409), closed.text
        assert uses == 1
    else:
        assert (read.status_code, read.json()["error"]["code"], closed.status_code) == (409, "ORDER_NOT_PENDING", 200)
        assert uses == 0
