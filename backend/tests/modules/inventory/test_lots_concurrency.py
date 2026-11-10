"""Two Saídas of the same semi-prepared item under real concurrency (Inventory 17 · case 41).

Real sessions and commits; each request pauses right after reading the lots, so without the
item lock both would take the same lot balance.
"""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    ConservationMode,
    InventoryItem,
    LotPortionKind,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    StockMovement,
)
from tests.modules.inventory.conftest import assert_lot_invariants

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
def slow_lot_read(monkeypatch):
    original = repository.lots_with_balance

    async def slow(*args, **kwargs):
        lots = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return lots

    monkeypatch.setattr(repository, "lots_with_balance", slow)


async def _semi_with_lots(company_data) -> InventoryItem:
    """Molho (g shown in kg) with OP-001 (2 kg, expires first) and OP-002 (5 kg)."""
    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        item = InventoryItem(
            company_id=company.id,
            created_by=admin_id,
            category_id=company_data["category"].id,
            name="Molho Base",
            normalized_name="molho base",
            base_unit="g",
            unit="kg",
            min_stock=Decimal(0),
            max_stock=Decimal(10000),
            kind="semi_prepared",
        )
        mode = ConservationMode(
            company_id=company.id,
            created_by=admin_id,
            name="Refrigerado",
            normalized_name="refrigerado",
            temperature_range="até 4 °C",
            default_shelf_life_hours=72,
        )
        session.add_all([item, mode])
        await session.flush()
        now = datetime.now(UTC)
        balance = Decimal(0)
        for code, quantity, hours in (("OP-2026-001", 2000, 24), ("OP-2026-002", 5000, 48)):
            reference_id = uuid.uuid4()
            lot = StockLot(
                company_id=company.id,
                created_by=admin_id,
                item_id=item.id,
                code=code,
                origin="production",
                reference_id=reference_id,
                conservation_mode_id=mode.id,
                conservation_mode_name=mode.name,
                temperature_range=mode.temperature_range,
                shelf_life_hours=72,
                produced_at=now - timedelta(hours=1),
                expires_at=now + timedelta(hours=hours),
                origin_unlotted=False,
                initial_quantity=Decimal(quantity),
                balance=Decimal(quantity),
                portioning="whole",
                created_by_name="Admin C",
            )
            session.add(lot)
            await session.flush()
            balance += quantity
            movement = StockMovement(
                company_id=company.id,
                created_by=admin_id,
                item_id=item.id,
                movement_type="production_output",
                input_quantity=Decimal(quantity),
                input_unit="g",
                applied_factor=Decimal(1),
                quantity=Decimal(quantity),
                total_value=Decimal(quantity) * Decimal("0.01"),
                unit_cost=Decimal("0.01"),
                average_cost_after=Decimal("0.01"),
                actor_name="Admin C",
                balance_after=balance,
                origin="production",
                reference_id=reference_id,
                reference_code=code,
                lot_id=lot.id,
            )
            session.add(movement)
            await session.flush()
            session.add_all(
                [
                    StockLotAllocation(company_id=company.id, movement_id=movement.id, lot_id=lot.id, quantity=Decimal(quantity)),
                    StockLotPortion(company_id=company.id, lot_id=lot.id, number=1, kind=LotPortionKind.WHOLE, quantity=Decimal(quantity)),
                ]
            )
        await session.commit()
    return item


async def test_two_outgoing_movements_never_take_the_same_lot_balance(committed_company, slow_lot_read):
    """Inventory 17 · case 41: 7 kg in two lots, two Saídas of 3 kg at once."""
    item = await _semi_with_lots(committed_company)
    outgoing = {"movement_type": "production_use", "item_id": str(item.id), "quantity": "3", "unit": "kg", "reason": "Uso"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        responses = await asyncio.gather(
            *(client.post(URL, json=outgoing, headers=committed_company["admin"]) for _ in range(2))
        )

    assert [response.status_code for response in responses] == [201, 201]
    async with committed_company["factory"]() as session:
        rows = (await session.execute(select(StockLot.code, StockLot.balance).where(StockLot.item_id == item.id))).all()
        balances = {code: balance for code, balance in rows}
        assert balances == {"OP-2026-001": Decimal(0), "OP-2026-002": Decimal(1000)}
        await assert_lot_invariants(session, item)
