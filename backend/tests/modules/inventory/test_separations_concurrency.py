"""Separation under real concurrency (Inventory 18 · cases 43 and 44).

Real sessions and commits; the critical read pauses, so without the item lock both writes
would see the same portion (or the same separated stock) free.
"""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    ConservationMode,
    InventoryItem,
    LotPortionKind,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    StockMovement,
    StockReservation,
    StockSeparation,
)
from src.modules.inventory.public import (
    SeparatedStockInsufficientError,
    StockOrigin,
    StockReference,
    post_production_completion,
)
from tests.modules.inventory.conftest import assert_lot_invariants

# Deactivated in the app (Operational 09 rev. 2): the dormant router is mounted for these tests
pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("separation_routes")]


def _item(company, admin_id, category_id, name: str, kind: str = "semi_prepared") -> InventoryItem:
    return InventoryItem(
        company_id=company.id,
        created_by=admin_id,
        category_id=category_id,
        name=name,
        normalized_name=name.lower(),
        base_unit="ml",
        unit="l",
        min_stock=Decimal(0),
        max_stock=Decimal(100000),
        kind=kind,
    )


async def _scene(company_data) -> dict:
    """Molho with OP-2026-001 (4 L in 2 portions of 2 L); Caldo (raw) with 10 L at cost."""
    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        molho = _item(company, admin_id, company_data["category"].id, "Molho")
        caldo = _item(company, admin_id, company_data["category"].id, "Caldo", kind="raw")
        output = _item(company, admin_id, company_data["category"].id, "Lasanha base")
        mode = ConservationMode(
            company_id=company.id, created_by=admin_id, name="Refrigerado", normalized_name="refrigerado",
            temperature_range="até 4 °C", default_shelf_life_hours=72,
        )
        session.add_all([molho, caldo, output, mode])
        await session.flush()
        now = datetime.now(UTC)
        reference_id = uuid.uuid4()
        lot = StockLot(
            company_id=company.id, created_by=admin_id, item_id=molho.id, code="OP-2026-001", origin="production",
            reference_id=reference_id, conservation_mode_id=mode.id, conservation_mode_name=mode.name,
            temperature_range=mode.temperature_range, shelf_life_hours=72, produced_at=now - timedelta(hours=1),
            expires_at=now + timedelta(hours=48), origin_unlotted=False, initial_quantity=Decimal(4000),
            balance=Decimal(4000), portioning="portions", portion_quantity=Decimal(2000), portion_count=2,
            created_by_name="Admin C",
        )
        session.add(lot)
        await session.flush()
        common = {"company_id": company.id, "created_by": admin_id, "input_unit": "ml", "applied_factor": Decimal(1), "actor_name": "Admin C"}
        entry = StockMovement(
            **common, item_id=molho.id, movement_type="production_output", input_quantity=Decimal(4000), quantity=Decimal(4000),
            total_value=Decimal("40.00"), unit_cost=Decimal("0.01"), average_cost_after=Decimal("0.01"), balance_after=Decimal(4000),
            origin="production", reference_id=reference_id, reference_code="OP-2026-001", lot_id=lot.id,
        )
        raw = StockMovement(
            **common, item_id=caldo.id, movement_type="initial_balance", input_quantity=Decimal(10000), quantity=Decimal(10000),
            total_value=Decimal("100.00"), unit_cost=Decimal("0.01"), average_cost_after=Decimal("0.01"), balance_after=Decimal(10000),
        )
        session.add_all([entry, raw])
        await session.flush()
        session.add(StockLotAllocation(company_id=company.id, movement_id=entry.id, lot_id=lot.id, quantity=Decimal(4000)))
        session.add_all(
            StockLotPortion(company_id=company.id, lot_id=lot.id, number=n, kind=LotPortionKind.PORTION, quantity=Decimal(2000))
            for n in (1, 2)
        )
        await session.commit()
    return {"molho": molho, "caldo": caldo, "output": output, "lot": lot}


@pytest.fixture
def slow(monkeypatch):
    def install(name: str):
        original = getattr(repository, name)

        async def slowed(*args, **kwargs):
            result = await original(*args, **kwargs)
            await asyncio.sleep(0.2)
            return result

        monkeypatch.setattr(repository, name, slowed)

    return install


async def _purge_separations(company_data) -> None:
    async with company_data["factory"]() as session:
        await session.execute(StockSeparation.__table__.delete().where(StockSeparation.company_id == company_data["company"].id))
        await session.execute(StockReservation.__table__.delete().where(StockReservation.company_id == company_data["company"].id))
        await session.commit()


async def test_two_readings_of_the_same_portion(committed_company, slow):
    """Inventory 18 · case 43: one separates, the other gets PORTION_ALREADY_SEPARATED."""
    scene = await _scene(committed_company)
    slow("portions_for_update")
    body = {"lot_id": str(scene["lot"].id), "portion_numbers": [1]}
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            responses = await asyncio.gather(
                client.post("/api/v1/inventory/separations", json=body, headers=committed_company["admin"]),
                client.post("/api/v1/inventory/separations", json=body, headers=committed_company["cook"]),
            )

        assert sorted(r.status_code for r in responses) == [201, 409]
        refused = next(r for r in responses if r.status_code == 409)
        assert refused.json()["error"]["code"] == "PORTION_ALREADY_SEPARATED"
        async with committed_company["factory"]() as session:
            count = await session.scalar(select(func.count()).select_from(StockSeparation).where(StockSeparation.lot_id == scene["lot"].id))
        assert count == 1
    finally:
        await _purge_separations(committed_company)


async def test_two_orders_completing_with_the_same_separated(committed_company, slow):
    """Inventory 18 · case 44: 2 L separated, two orders of 2 L each: the second is refused."""
    scene = await _scene(committed_company)
    company, admin_id = committed_company["company"], committed_company["admin_id"]
    ctx = SecurityContext(user_id=admin_id, company_id=company.id, role=CompanyRole.ADMIN, name="Admin C")
    references = [StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code=f"OP-2026-01{n}") for n in (1, 2)]
    async with committed_company["factory"]() as session:
        portion = await session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == scene["lot"].id, StockLotPortion.number == 1))
        portion.status = "separated"
        session.add(
            StockSeparation(
                company_id=company.id, created_by=admin_id, item_id=scene["molho"].id, lot_id=scene["lot"].id,
                portion_id=portion.id, quantity=Decimal(2000), remaining=Decimal(2000), status="active", created_by_name="Admin C",
            )
        )
        for reference in references:
            for item, quantity in ((scene["molho"], 2000), (scene["caldo"], 1000)):
                session.add(
                    StockReservation(
                        company_id=company.id, created_by=admin_id, item_id=item.id, quantity=Decimal(quantity), status="active",
                        origin="production", reference_id=reference.id, reference_code=reference.code,
                    )
                )
        await session.commit()
    slow("separated_figures")

    async def complete(reference):
        async with committed_company["factory"]() as session:
            try:
                await post_production_completion(
                    session, ctx, reference, output_item_id=scene["output"].id, output_quantity=Decimal(3000),
                    reason=None, use_separated=True,
                )
                await session.commit()
                return "ok"
            except SeparatedStockInsufficientError:
                await session.rollback()
                return "short"

    try:
        results = await asyncio.gather(*(complete(reference) for reference in references))

        assert sorted(results) == ["ok", "short"]
        async with committed_company["factory"]() as session:
            await assert_lot_invariants(session, scene["molho"])
    finally:
        await _purge_separations(committed_company)
