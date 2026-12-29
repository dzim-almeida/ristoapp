"""Database checks and contract guard of the sales origin (Transactions 16 §10, cases 08 to 12)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import insert, update
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import StockLot, StockMovement
from src.modules.inventory.services.labels import movement_label

pytestmark = pytest.mark.anyio


@pytest.fixture
async def item(make_item, with_cost):
    tomato = await make_item(name="Tomate")
    await with_cost(tomato, 50000, "0.008")
    return tomato


def _line(item, **fields) -> dict:
    return {
        "company_id": item.company_id,
        "created_by": item.created_by,
        "item_id": item.id,
        "input_quantity": Decimal(-1),
        "input_unit": "g",
        "applied_factor": Decimal(1),
        "quantity": Decimal(-1),
        "actor_name": "Admin A",
        "balance_after": Decimal(49999),
    } | fields


SALES = {"origin": "sales", "reference_id": uuid.uuid4(), "reference_code": "VD-2026-001"}


async def test_the_database_refuses_inconsistent_sale_lines(db_session, item):
    """Case 08."""
    invalid = [
        {"movement_type": "sale_consumption"},
        {"movement_type": "sale_consumption", "origin": "production", "reference_id": uuid.uuid4(), "reference_code": "X"},
        {"movement_type": "stock_adjustment"} | SALES,
        {"movement_type": "purchase"} | SALES,
    ]

    for fields in invalid:
        with pytest.raises(IntegrityError):
            async with db_session.begin_nested():
                await db_session.execute(insert(StockMovement).values(**_line(item, **fields)))


async def test_the_database_accepts_a_sale_line_and_its_reversal(db_session, item):
    """Case 09."""
    consumption = _line(item, movement_type="sale_consumption", **SALES)
    result = await db_session.execute(insert(StockMovement).values(**consumption).returning(StockMovement.id))
    original = result.scalar_one()
    reversal = _line(
        item,
        movement_type="reversal",
        reversal_of_id=original,
        quantity=Decimal(1),
        input_quantity=Decimal(1),
        balance_after=Decimal(50000),
        **SALES,
    )

    await db_session.execute(insert(StockMovement).values(**reversal))


async def test_lots_stay_production_only(db_session, make_lot, make_item):
    """Case 10 (the reservations left with the Stock-Count 22)."""
    semi = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(semi, code="OP-2026-090", quantity=1000)

    with pytest.raises(IntegrityError):
        async with db_session.begin_nested():
            await db_session.execute(update(StockLot).where(StockLot.id == lot.id).values(origin="sales"))


def test_the_labels_of_the_sale_lines():
    """Case 12."""
    assert movement_label("sale_consumption", "sales") == "Consumo por venda"
    assert movement_label("reversal", "sales") == "Estorno"
    assert movement_label("production_use", "production") == "Consumo em OP"
