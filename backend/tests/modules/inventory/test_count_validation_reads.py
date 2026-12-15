"""What the validation of a count reads (Inventory 28 §10, cases 48 to 51)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.inventory.public import (
    InventoryContractError,
    MovementType,
    StockOrigin,
    get_lines_since,
    get_stock_markers,
    lock_stock_items,
)

pytestmark = pytest.mark.anyio


async def _marker(session, ctx, item) -> int:
    return (await get_stock_markers(session, ctx, [item.id]))[item.id].entry_number


async def test_lines_after_the_marker(db_session, count_ctx, make_item, with_cost, add_movement):
    """Case 48."""
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    marker = await _marker(db_session, count_ctx, item)
    received = datetime.now(UTC) - timedelta(days=1)
    purchase = await add_movement(item, movement_type="purchase", quantity="5000", total_value=Decimal("40.00"), effective_at=received)
    order = {"origin": "production", "reference_id": uuid.uuid4(), "reference_code": "OP-2026-001"}
    use = await add_movement(item, movement_type="production_use", quantity="-1000", reason="Produção", **order)
    reversal = await add_movement(item, movement_type="reversal", quantity="-5000", reversal_of_id=purchase.id)

    lines = (await get_lines_since(db_session, count_ctx, {item.id: marker}))[item.id]

    assert [line.movement_id for line in lines] == [purchase.id, use.id, reversal.id]
    assert [line.movement_type for line in lines] == [MovementType.PURCHASE, MovementType.PRODUCTION_USE, MovementType.REVERSAL]
    assert (lines[0].effective_at, lines[0].reversed, lines[1].reversed) == (received, True, False)
    assert (lines[1].origin, lines[1].reference_code, lines[1].reason) == (StockOrigin.PRODUCTION, "OP-2026-001", "Produção")
    assert (lines[2].reversal_of_id, lines[2].quantity) == (purchase.id, Decimal(-5000))


async def test_without_new_lines(db_session, count_ctx, make_item, with_cost, company_b, make_category):
    """Case 49."""
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")
    theirs = await make_item(company_b, await make_category(company_b, name="Secos B"), name="Tomate B")
    await with_cost(theirs, 10000, "0.008")

    result = await get_lines_since(
        db_session, count_ctx, {item.id: await _marker(db_session, count_ctx, item), theirs.id: 0, uuid.uuid4(): 0}
    )
    everything = await get_lines_since(db_session, count_ctx, {item.id: 0})

    assert result == {item.id: []}
    assert len(everything[item.id]) == 1
    assert await get_lines_since(db_session, count_ctx, {}) == {}


async def test_a_fixed_number_of_queries(db_engine, db_session, count_ctx, make_item, with_cost):
    """Case 50: one for the markers, one for the lines."""
    items = [await make_item(name=f"Insumo {n}") for n in range(10)]
    for item in items:
        await with_cost(item, 1000, "0.01")
    statements: list[str] = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", record)
    try:
        result = await get_lines_since(db_session, count_ctx, {item.id: 0 for item in items})
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", record)

    assert len(result) == 10
    assert len(statements) == 2


async def test_locks_in_id_order(db_engine, db_session, count_ctx, make_item):
    """Case 51."""
    items = [await make_item(name=f"Insumo {n}") for n in range(4)]
    locked: list[uuid.UUID] = []

    def record(conn, cursor, statement, parameters, *args):
        if "FOR UPDATE" in statement:
            locked.extend(value for value in parameters.values() if value in {item.id for item in items})

    event.listen(db_engine.sync_engine, "before_cursor_execute", record)
    try:
        await lock_stock_items(db_session, count_ctx, sorted((item.id for item in items), reverse=True))
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", record)

    assert locked == sorted(item.id for item in items)
    with pytest.raises(InventoryContractError):
        await lock_stock_items(db_session, count_ctx, [items[0].id, uuid.uuid4()])
