"""Two reservations of the same item under real concurrency (Inventory 14 · case 19).

Real sessions and commits; each call pauses 0.2 s right after reading the reserved stock,
so without the item lock both would see 50 kg free.
"""

import asyncio
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, StockMovement, StockReservation
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.public import (
    InsufficientFreeStockError,
    ReservationLine,
    ReservationRequest,
    StockOrigin,
    StockReference,
    reserve_stock,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def slow_reserved_read(monkeypatch):
    original = repository.reserved_by_item

    async def slow(*args, **kwargs):
        reserved = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return reserved

    monkeypatch.setattr(repository, "reserved_by_item", slow)


async def test_two_concurrent_reservations_never_share_the_free_stock(committed_company, slow_reserved_read):
    factory, company = committed_company["factory"], committed_company["company"]
    ctx = SecurityContext(
        user_id=committed_company["admin_id"], company_id=company.id, role=CompanyRole.ADMIN, name="Admin C"
    )
    async with factory() as session:
        item = InventoryItem(
            company_id=company.id,
            created_by=ctx.user_id,
            category_id=committed_company["category"].id,
            name="Tomate",
            normalized_name=normalize_name("Tomate"),
            base_unit="g",
            unit="kg",
            min_stock=Decimal(5000),
            max_stock=Decimal(60000),
        )
        session.add(item)
        await session.flush()
        session.add(
            StockMovement(
                company_id=company.id,
                created_by=ctx.user_id,
                item_id=item.id,
                movement_type="initial_balance",
                input_quantity=Decimal(50000),
                input_unit="g",
                applied_factor=Decimal(1),
                quantity=Decimal(50000),
                total_value=Decimal("500.00"),
                unit_cost=Decimal("0.01"),
                average_cost_after=Decimal("0.01"),
                actor_name="Admin C",
                balance_after=Decimal(50000),
            )
        )
        await session.commit()

    async def reserve(code: str) -> str:
        request = ReservationRequest(
            reference=StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code=code),
            lines=[ReservationLine(item_id=item.id, quantity=Decimal(30000))],
        )
        async with factory() as session:
            try:
                await reserve_stock(session, ctx, [request])
            except InsufficientFreeStockError:
                await session.rollback()
                return "refused"
            await session.commit()
            return "reserved"

    results = await asyncio.gather(reserve("OP-2026-001"), reserve("OP-2026-002"))

    assert sorted(results) == ["refused", "reserved"]
    async with factory() as session:
        total = await session.scalar(
            select(func.sum(StockReservation.quantity)).where(StockReservation.item_id == item.id)
        )
    assert total == Decimal(30000)
