"""Labels under real concurrency (Inventory 30 §10, cases 37 to 40).

Real sessions and commits (committed_company); each balance read pauses 0.2 s.
"""

import asyncio
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import StockLot, StockLotPortion, StockMovement
from src.modules.inventory.public import post_stock_count
from tests.modules.inventory.conftest import seed_committed_lot
from tests.modules.inventory.test_count_ledger_concurrency import _ctx, _run, slow_balance_read  # noqa: F401
from tests.modules.inventory.test_count_ledger_public import CUT, line, reference

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/label-uses"


async def _post_all(company, *calls: tuple[str, dict]) -> list:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        return await asyncio.wait_for(
            asyncio.gather(*(http.post(url, json=body, headers=company["cook"]) for url, body in calls)), timeout=30
        )


async def _state(company, item, lot) -> tuple[Decimal, Decimal, int]:
    """(item balance, lot balance, readings in the ledger)."""
    async with company["factory"]() as session:
        item_balance = await session.scalar(
            select(StockMovement.balance_after).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number.desc()).limit(1)
        )
        lot_balance = await session.scalar(select(StockLot.balance).where(StockLot.id == lot.id))
        readings = await session.scalar(
            select(func.count()).where(StockMovement.item_id == item.id, StockMovement.movement_type == "label_use")
        )
    return item_balance, lot_balance, readings


def _body(lot, **fields) -> dict:
    return {"lot_id": str(lot.id), "portion_number": 1} | fields


async def test_two_readings_of_a_portion(committed_company, slow_balance_read):  # noqa: F811
    """Case 37."""
    company = committed_company
    item, lot = await seed_committed_lot(company, quantity=2000, portions=(4, 500))

    responses = await _post_all(company, (URL, _body(lot)), (URL, _body(lot)))

    assert sorted(r.status_code for r in responses) == [201, 409], [r.text for r in responses]
    assert next(r for r in responses if r.status_code == 409).json()["error"]["code"] == "LABEL_ALREADY_USED"
    assert await _state(company, item, lot) == (Decimal(1500), Decimal(1500), 1)


async def test_two_readings_of_a_pot(committed_company, slow_balance_read):  # noqa: F811
    """Case 38."""
    company = committed_company
    item, lot = await seed_committed_lot(company, quantity=2000)

    responses = await _post_all(company, (URL, _body(lot, quantity="1.5")), (URL, _body(lot, quantity="1.5")))

    assert sorted(r.status_code for r in responses) == [201, 409]
    assert await _state(company, item, lot) == (Decimal(500), Decimal(500), 1)


async def test_returning_twice_and_reading_again(committed_company, slow_balance_read):  # noqa: F811
    """Case 39."""
    company = committed_company
    item, lot = await seed_committed_lot(company, quantity=2000, portions=(4, 500))
    [first] = await _post_all(company, (URL, _body(lot)))
    use_id = first.json()["data"]["id"]

    responses = await _post_all(
        company, (f"{URL}/{use_id}/return", {}), (f"{URL}/{use_id}/return", {}), (URL, _body(lot))
    )

    returns = [r.status_code for r in responses[:2]]
    again = 1 if responses[2].status_code == 201 else 0
    assert sorted(returns) == [201, 409], [r.text for r in responses]
    expected = Decimal(2000) - 500 * again
    assert await _state(company, item, lot) == (expected, expected, 1 + again)


async def test_a_count_and_a_reading(committed_company, slow_balance_read):  # noqa: F811
    """Case 40: the label leaves once, by one or by the other."""
    company = committed_company
    item, lot = await seed_committed_lot(company, quantity=2000, portions=(4, 500))
    async with company["factory"]() as session:
        label = await session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 1))

    async def count():
        return await _run(
            company,
            lambda s: post_stock_count(
                s, _ctx(company), reference(), [line(item, missing_portions=(label.id,))], reason="Contagem", cut_at=CUT
            ),
        )

    await asyncio.gather(count(), _post_all(company, (URL, _body(lot))))

    item_balance, lot_balance, _ = await _state(company, item, lot)
    assert (item_balance, lot_balance) == (Decimal(1500), Decimal(1500))
