"""Counts under real concurrency (Inventory 28 §10, cases 45 to 47).

Real sessions and commits (committed_company); each balance read pauses 0.2 s.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.schemas.lots import DiscardRequest
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, StockLot, StockLotPortion, StockMovement
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.public import (
    CountBalanceNegativeError,
    CountLabelStateError,
    CountReversalConflictError,
    post_stock_count,
    reverse_stock_count,
)
from src.modules.inventory.services import lots
from tests.modules.inventory.conftest import seed_committed_lot
from tests.modules.inventory.test_count_ledger_public import CUT, line, reference

pytestmark = pytest.mark.anyio


@pytest.fixture
def slow_balance_read(monkeypatch):
    original = repository.latest_line

    async def slow(*args, **kwargs):
        row = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return row

    monkeypatch.setattr(repository, "latest_line", slow)


def _ctx(company) -> SecurityContext:
    return SecurityContext(user_id=company["admin_id"], company_id=company["company"].id, role=CompanyRole.ADMIN, name="Admin C")


async def _raw_item(company, name: str, grams: int) -> InventoryItem:
    async with company["factory"]() as session:
        item = InventoryItem(
            company_id=company["company"].id, created_by=company["admin_id"], category_id=company["category"].id, group_id=company["group"].id, name=name,
            normalized_name=normalize_name(name), base_unit="g", unit="kg", min_stock=Decimal(0), max_stock=Decimal(60000),
        )  # fmt: skip
        session.add(item)
        await session.flush()
        session.add(
            StockMovement(
                company_id=item.company_id, created_by=item.created_by, item_id=item.id, movement_type="initial_balance",
                input_quantity=Decimal(grams), input_unit="g", applied_factor=Decimal(1), quantity=Decimal(grams),
                total_value=Decimal(grams) / 100, unit_cost=Decimal("0.01"), average_cost_after=Decimal("0.01"),
                actor_name="Admin C", balance_after=Decimal(grams),
            )  # fmt: skip
        )
        await session.commit()
    return item


async def _run(company, call):
    """The call in its own session: its result, or the exception of the contract it raised."""
    async with company["factory"]() as session:
        try:
            result = await call(session)
            await session.commit()
            return result
        except (CountBalanceNegativeError, CountReversalConflictError, CountLabelStateError) as exc:
            await session.rollback()
            return exc


async def _balance(company, item) -> Decimal:
    async with company["factory"]() as session:
        return await session.scalar(
            select(StockMovement.balance_after).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number.desc()).limit(1)
        )


async def test_two_counts_of_the_same_items(committed_company, slow_balance_read):
    """Case 45: the same items in opposite orders."""
    company = committed_company
    rice, beans = await _raw_item(company, "Arroz", 1000), await _raw_item(company, "Feijão", 1000)

    def call(items, code):
        return lambda session: post_stock_count(
            session, _ctx(company), reference(code=code), [line(item, "-600") for item in items], reason="Contagem", cut_at=CUT
        )

    results = await asyncio.wait_for(
        asyncio.gather(_run(company, call([rice, beans], "CT-0001")), _run(company, call([beans, rice], "CT-0002"))), timeout=30
    )

    assert sorted(type(result).__name__ for result in results) == ["CountBalanceNegativeError", "CountPosting"]
    assert await _balance(company, rice) == await _balance(company, beans) == Decimal(400)


async def test_two_reversals(committed_company, slow_balance_read):
    """Case 46."""
    company = committed_company
    rice = await _raw_item(company, "Arroz", 1000)
    ref = reference()
    await _run(company, lambda s: post_stock_count(s, _ctx(company), ref, [line(rice, "-600")], reason="Contagem", cut_at=CUT))

    def call(session):
        return reverse_stock_count(session, _ctx(company), ref, reason="Contagem errada", previous_counted_at={rice.id: None})

    results = await asyncio.wait_for(asyncio.gather(_run(company, call), _run(company, call)), timeout=30)

    assert sorted(type(result).__name__ for result in results) == ["CountReversal", "CountReversalConflictError"]
    assert await _balance(company, rice) == Decimal(1000)


async def test_a_missing_label_and_the_discard_of_its_lot(committed_company, slow_balance_read):
    """Case 47."""
    company = committed_company
    sauce, lot = await seed_committed_lot(company, quantity=2000, expires_in=-1, portions=(4, 500))
    async with company["factory"]() as session:
        label = await session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 1))

    results = await asyncio.wait_for(
        asyncio.gather(
            _run(
                company,
                lambda s: post_stock_count(
                    s, _ctx(company), reference(), [line(sauce, missing_portions=(label.id,))], reason="Contagem", cut_at=CUT
                ),
            ),
            _run(company, lambda s: lots.discard_lot(s, _ctx(company), lot.id, DiscardRequest(justification="Validade vencida na câmara"))),
        ),
        timeout=30,
    )

    assert await _balance(company, sauce) == Decimal(0)
    async with company["factory"]() as session:
        balance = await session.scalar(select(StockLot.balance).where(StockLot.id == lot.id))
        left = await session.scalar(
            select(func.sum(StockMovement.quantity)).where(StockMovement.item_id == sauce.id, StockMovement.quantity < 0)
        )
    assert (balance, left) == (Decimal(0), Decimal(-2000)), results
    assert CUT < datetime.now(UTC) - timedelta(hours=1)
