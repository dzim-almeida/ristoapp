"""Sale postings under real concurrency (Inventory 23 §10, cases 17 to 20).

Real sessions and commits (committed_company); each balance read pauses 0.2 s, so without the
item lock two postings would read the same balance.
"""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, StockLot, StockMovement
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.public import (
    SaleConsumption,
    SaleConsumptionRequest,
    StockOrigin,
    StockReference,
    post_sale_consumption,
)
from tests.modules.inventory.conftest import assert_lot_invariants, seed_committed_lot

pytestmark = pytest.mark.anyio

MOVEMENTS_URL = "/api/v1/inventory/movements"


@pytest.fixture
def slow_balance_read(monkeypatch):
    original = repository.latest_line

    async def slow(*args, **kwargs):
        line = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return line

    monkeypatch.setattr(repository, "latest_line", slow)


def _ctx(company_data) -> SecurityContext:
    return SecurityContext(
        user_id=company_data["admin_id"], company_id=company_data["company"].id, role=CompanyRole.ADMIN, name="Admin C"
    )


async def _raw_item(company_data, name: str, grams: int = 50000) -> InventoryItem:
    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        item = InventoryItem(
            company_id=company.id,
            created_by=admin_id,
            category_id=company_data["category"].id,
            name=name,
            normalized_name=normalize_name(name),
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
                created_by=admin_id,
                item_id=item.id,
                movement_type="initial_balance",
                input_quantity=Decimal(grams),
                input_unit="g",
                applied_factor=Decimal(1),
                quantity=Decimal(grams),
                total_value=(Decimal(grams) * Decimal("0.01")).quantize(Decimal("0.01")),
                unit_cost=Decimal("0.01"),
                average_cost_after=Decimal("0.01"),
                actor_name="Admin C",
                balance_after=Decimal(grams),
            )
        )
        await session.commit()
    return item


async def _post(company_data, code: str, requests: list[tuple[uuid.UUID, int]]) -> SaleConsumption:
    reference = StockReference(origin=StockOrigin.SALES, id=uuid.uuid4(), code=code)
    async with company_data["factory"]() as session:
        result = await post_sale_consumption(
            session,
            _ctx(company_data),
            reference,
            [SaleConsumptionRequest(item_id=item_id, quantity=Decimal(quantity)) for item_id, quantity in requests],
            reason="Vendas",
        )
        await session.commit()
    return result


async def _balance(company_data, item_id: uuid.UUID) -> tuple[Decimal, Decimal, int]:
    """(last balance, sum of the lines, number of sale lines)."""
    async with company_data["factory"]() as session:
        in_item = StockMovement.item_id == item_id
        last = await session.scalar(
            select(StockMovement.balance_after).where(in_item).order_by(StockMovement.entry_number.desc()).limit(1)
        )
        total = await session.scalar(select(func.sum(StockMovement.quantity)).where(in_item))
        sales = await session.scalar(
            select(func.count()).where(in_item, StockMovement.movement_type == "sale_consumption")
        )
    return last, total, sales


async def test_two_concurrent_postings_never_take_more_than_the_balance(committed_company, slow_balance_read):
    """Case 17."""
    item = await _raw_item(committed_company, "Tomate")

    results = await asyncio.gather(
        _post(committed_company, "VD-2026-001", [(item.id, 30000)]),
        _post(committed_company, "VD-2026-002", [(item.id, 30000)]),
    )

    lines = sorted((result.lines[0] for result in results), key=lambda line: line.posted)
    assert [(line.posted, line.shortfall) for line in lines] == [
        (Decimal(20000), Decimal(10000)),
        (Decimal(30000), Decimal(0)),
    ]
    assert await _balance(committed_company, item.id) == (Decimal(0), Decimal(0), 2)


async def test_postings_with_items_in_opposite_orders_do_not_deadlock(committed_company, slow_balance_read):
    """Case 18: the items are locked one at a time in id order."""
    first = await _raw_item(committed_company, "Tomate")
    second = await _raw_item(committed_company, "Cebola")

    await asyncio.wait_for(
        asyncio.gather(
            _post(committed_company, "VD-2026-001", [(first.id, 10000), (second.id, 10000)]),
            _post(committed_company, "VD-2026-002", [(second.id, 10000), (first.id, 10000)]),
        ),
        timeout=20,
    )

    for item in (first, second):
        assert await _balance(committed_company, item.id) == (Decimal(30000), Decimal(30000), 2)


async def test_two_concurrent_postings_share_a_lot_without_going_below_zero(committed_company, slow_balance_read):
    """Case 19."""
    item, lot = await seed_committed_lot(committed_company, code="OP-2026-090", quantity=5000)

    results = await asyncio.gather(
        _post(committed_company, "VD-2026-001", [(item.id, 3000)]),
        _post(committed_company, "VD-2026-002", [(item.id, 3000)]),
    )

    allocated = sum((a.quantity for result in results for a in result.lines[0].allocations), Decimal(0))
    assert allocated == Decimal(5000)
    assert sorted(result.lines[0].shortfall for result in results) == [Decimal(0), Decimal(1000)]
    async with committed_company["factory"]() as session:
        assert (await session.get(StockLot, lot.id)).balance == Decimal(0)
        await assert_lot_invariants(session, item)


async def test_a_posting_and_a_manual_saida_never_take_more_than_the_balance(committed_company, slow_balance_read):
    """Case 20."""
    item = await _raw_item(committed_company, "Tomate")
    outgoing = {"movement_type": "production_use", "item_id": str(item.id), "quantity": "30", "unit": "kg", "reason": "Uso"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        posting, response = await asyncio.gather(
            _post(committed_company, "VD-2026-001", [(item.id, 30000)]),
            client.post(MOVEMENTS_URL, json=outgoing, headers=committed_company["admin"]),
        )

    assert response.status_code in (201, 409), response.text
    saida = Decimal(30000) if response.status_code == 201 else Decimal(0)
    if response.status_code == 409:
        assert response.json()["error"]["code"] == "INSUFFICIENT_STOCK"
    last, total, _ = await _balance(committed_company, item.id)
    assert last == total == Decimal(50000) - posting.lines[0].posted - saida
    assert last >= 0
    assert posting.lines[0].posted + saida <= Decimal(50000)
