"""Database checks of the count and label lines (Inventory 28 §10, cases 07 to 12)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import StockLotAllocation, StockLotPortion, StockMovement
from src.modules.inventory.public import (
    InventoryContractError,
    ReservationLine,
    ReservationRequest,
    StockOrigin,
    StockReference,
    reserve_stock,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
async def item(make_item, with_cost):
    tomato = await make_item(name="Tomate")
    await with_cost(tomato, 50000, "0.008")
    return tomato


def _line(item, **fields) -> dict:
    return {
        "company_id": item.company_id, "created_by": item.created_by, "item_id": item.id, "input_quantity": Decimal(-1),
        "input_unit": "g", "applied_factor": Decimal(1), "quantity": Decimal(-1), "actor_name": "Admin A",
        "balance_after": Decimal(49999),
    } | fields  # fmt: skip


def _origin(origin: str) -> dict:
    return {"origin": origin, "reference_id": uuid.uuid4(), "reference_code": "CT-0001"}


async def _refused(session, values: dict, table=StockMovement) -> str:
    with pytest.raises(IntegrityError) as raised:
        async with session.begin_nested():
            await session.execute(insert(table).values(**values))
    return raised.value.orig.diag.constraint_name


@pytest.mark.parametrize("origin", [None, "sales", "production"])
async def test_a_count_line_needs_the_count_origin(db_session, item, origin):
    """Case 07."""
    values = _line(item, movement_type="count_consumption", **(_origin(origin) if origin else {}))

    # A sales origin breaks its own check too: either refusal is right
    assert await _refused(db_session, values) in (
        "ck_stock_movements_count_types_have_count_origin", "ck_stock_movements_sales_origin_types",
    )  # fmt: skip


@pytest.mark.parametrize("movement_type", ["stock_adjustment", "purchase", "label_use"])
async def test_the_count_origin_has_its_types(db_session, item, movement_type):
    """Case 08."""
    values = _line(item, movement_type=movement_type, **_origin("stock_count"))

    assert await _refused(db_session, values) == "ck_stock_movements_count_origin_types"


@pytest.mark.parametrize(
    ("movement_type", "quantity", "origin", "constraint"),
    [
        ("count_consumption", 1, "stock_count", "count_line_signs"),
        ("count_surplus", -1, "stock_count", "count_line_signs"),
        ("label_use", 1, None, "label_line_signs"),
        ("label_return", -1, None, "label_line_signs"),
    ],
)
async def test_the_signs(db_session, item, movement_type, quantity, origin, constraint):
    """Case 09."""
    values = _line(item, movement_type=movement_type, quantity=Decimal(quantity), **(_origin(origin) if origin else {}))

    assert await _refused(db_session, values) == f"ck_stock_movements_{constraint}"


async def test_what_the_ledger_accepts(db_session, item):
    """Case 10."""
    count = {"id": uuid.uuid4()} | _line(item, movement_type="count_consumption", **_origin("stock_count"))
    for values in (
        count,
        _line(item, movement_type="count_surplus", quantity=Decimal(1), **_origin("stock_count")),
        _line(item, movement_type="label_use"),
        _line(item, movement_type="label_return", quantity=Decimal(1), **_origin("production")),
        _line(item, movement_type="reversal", quantity=Decimal(1), reversal_of_id=count["id"], **_origin("stock_count")),
    ):
        await db_session.execute(insert(StockMovement).values(**values))


async def test_a_reservation_never_comes_from_a_count(db_session, count_ctx, item):
    """Case 11."""
    request = ReservationRequest(
        reference=StockReference(origin=StockOrigin.STOCK_COUNT, id=uuid.uuid4(), code="CT-0001"),
        lines=[ReservationLine(item_id=item.id, quantity=Decimal(1))],
    )

    with pytest.raises(InventoryContractError):
        await reserve_stock(db_session, count_ctx, [request])


async def test_a_label_needs_its_lot(db_session, make_item, make_lot, add_movement):
    """Case 12."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    lot = await make_lot(sauce, code="OP-2026-001", quantity=1000, portions=(2, "500"))
    label = await db_session.scalar(StockLotPortion.__table__.select().where(StockLotPortion.lot_id == lot.id))
    line = await add_movement(sauce, movement_type="label_use", quantity="-500")

    constraint = await _refused(
        db_session,
        {"company_id": sauce.company_id, "movement_id": line.id, "portion_id": label, "quantity": Decimal(-500)},
        StockLotAllocation,
    )

    assert constraint == "ck_stock_lot_allocations_portion_with_lot"
