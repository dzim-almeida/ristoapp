"""The reversal of a sale posting under real concurrency (Transactions 18 §10, cases 13 to 15).

Real sessions and commits (committed_company); each balance read pauses 0.2 s.
"""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.public import (
    SaleConsumptionRequest,
    SaleReversalConflictError,
    StockOrigin,
    StockReference,
    post_sale_consumption,
    reverse_sale_posting,
)
from tests.modules.inventory.test_sale_ledger_concurrency import _ctx, _raw_item, slow_balance_read  # noqa: F401

pytestmark = pytest.mark.anyio

MOVEMENTS_URL = "/api/v1/inventory/movements"
REASON = "Arquivo do período errado"


def _ref(code: str) -> StockReference:
    return StockReference(origin=StockOrigin.SALES, id=uuid.uuid4(), code=code)


async def _post(company_data, reference: StockReference, requests: list[tuple[uuid.UUID, int]]) -> None:
    async with company_data["factory"]() as session:
        await post_sale_consumption(
            session,
            _ctx(company_data),
            reference,
            [SaleConsumptionRequest(item_id=item_id, quantity=Decimal(quantity)) for item_id, quantity in requests],
            reason="Vendas",
        )
        await session.commit()


async def _reverse(company_data, reference: StockReference) -> str:
    async with company_data["factory"]() as session:
        try:
            await reverse_sale_posting(session, _ctx(company_data), reference, reason=REASON)
        except SaleReversalConflictError:
            await session.rollback()
            return "conflict"
        await session.commit()
        return "reversed"


async def _last(company_data, item_id: uuid.UUID) -> StockMovement:
    async with company_data["factory"]() as session:
        return await session.scalar(
            select(StockMovement).where(StockMovement.item_id == item_id).order_by(StockMovement.entry_number.desc()).limit(1)
        )


async def test_two_concurrent_reversals_reverse_once(committed_company, slow_balance_read):
    """Case 13: the unique index is the last defence (D4)."""
    item = await _raw_item(committed_company, "Tomate", grams=10000)
    reference = _ref("VD-2026-001")
    await _post(committed_company, reference, [(item.id, 4000)])

    results = await asyncio.gather(_reverse(committed_company, reference), _reverse(committed_company, reference))

    assert sorted(results) == ["conflict", "reversed"]
    async with committed_company["factory"]() as session:
        reversals = await session.scalar(
            select(func.count()).where(StockMovement.item_id == item.id, StockMovement.movement_type == "reversal")
        )
    assert reversals == 1
    assert (await _last(committed_company, item.id)).balance_after == Decimal(10000)


async def test_a_reversal_and_an_entrada_at_once(committed_company, slow_balance_read):
    """Case 14: whatever the order, the last average is the replay without the posting, with the Entrada."""
    item = await _raw_item(committed_company, "Tomate", grams=10000)
    reference = _ref("VD-2026-001")
    await _post(committed_company, reference, [(item.id, 4000)])
    purchase = {
        "movement_type": "purchase",
        "item_id": str(item.id),
        "quantity": "6000",
        "unit": "g",
        "cost": {"total_value": "120.00"},
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        result, response = await asyncio.gather(
            _reverse(committed_company, reference),
            client.post(MOVEMENTS_URL, json=purchase, headers=committed_company["admin"]),
        )

    assert (result, response.status_code) == ("reversed", 201), response.text
    last = await _last(committed_company, item.id)
    assert (last.balance_after, last.average_cost_after) == (Decimal(16000), Decimal("0.01375000"))


async def test_a_reversal_and_a_posting_on_the_same_items_do_not_deadlock(committed_company, slow_balance_read):
    """Case 15: both lock the items in id order."""
    first = await _raw_item(committed_company, "Tomate", grams=10000)
    second = await _raw_item(committed_company, "Cebola", grams=10000)
    reference = _ref("VD-2026-001")
    await _post(committed_company, reference, [(first.id, 4000), (second.id, 4000)])

    await asyncio.wait_for(
        asyncio.gather(
            _reverse(committed_company, reference),
            _post(committed_company, _ref("VD-2026-002"), [(second.id, 3000), (first.id, 3000)]),
        ),
        timeout=20,
    )

    for item in (first, second):
        assert (await _last(committed_company, item.id)).balance_after == Decimal(7000)
