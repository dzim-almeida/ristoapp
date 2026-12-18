"""What the purchasing module reads of the stock count (Stock-Count 39 §10, cases 01 to 16).

Counts are written straight into the database (execution, count item, round with its marker) and
the ledger lines between them with `add_movement`, in chronological order: a round's marker is the
last entry of the ledger when the count is made, as the validation takes it.
"""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, func, select, text

from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.public import LedgerTotal, MovementType
from src.modules.stock_count import public
from src.modules.stock_count.database.model import StockCountItem, StockCountRound
from src.modules.stock_count.services.consumption import consumed_quantity, consumed_value
from tests.modules.stock_count.conftest import completed

pytestmark = pytest.mark.anyio

T0 = datetime(2026, 11, 1, 15, tzinfo=UTC)
DAYS = 14


def at(days: float) -> datetime:
    return T0 + timedelta(days=days)


@pytest.fixture
def world(db_session, admin_a, make_execution, make_item, add_movement):
    """A tiny builder: `count(items, days)` makes a validated count; `line(item, kind, grams)` a ledger line."""

    class World:
        async def marker(self) -> int:
            return await db_session.scalar(select(func.max(StockMovement.entry_number)))

        async def line(self, item, kind: str, grams, *, of=None):
            fields = {"movement_type": kind, "quantity": str(grams), "total_value": Decimal(str(grams)) / 100}
            if kind in ("count_consumption", "count_surplus"):
                fields |= {"origin": "stock_count", "reference_id": uuid.uuid4(), "reference_code": "CT-9999"}
            elif kind in ("waste", "stock_adjustment", "reversal"):
                fields["reason"] = "Planejado"
            if of is not None:
                fields["reversal_of_id"] = of.id
            return await add_movement(item, **fields)

        async def count(self, items, days: float, *, reverse: bool = False, excluded=(), company=None, user=None):
            """A completed count of the items, marked `days` after T0, its marker the ledger's last entry."""
            user = user or admin_a
            columns = completed(user)
            if reverse:
                columns |= {
                    "reversed_at": datetime.now(UTC), "reversed_by": user[0].id,
                    "reversed_by_name": user[0].name, "reversal_reason": "Contagem errada",
                }  # fmt: skip
            execution = await make_execution(company, **columns)
            marker = await self.marker()
            for position, item in enumerate(items):
                gone = item in excluded
                row = StockCountItem(
                    company_id=execution.company_id, execution_id=execution.id, item_id=item.id, position=position,
                    item_name=item.name, category_name="Secos", kind=item.kind, unit=item.unit, base_unit=item.base_unit,
                    status="excluded" if gone else "counted",
                    **({"excluded_at": datetime.now(UTC), "excluded_by": user[0].id, "excluded_by_name": "x", "excluded_reason": "Fora"} if gone else {}),
                )  # fmt: skip
                db_session.add(row)
                await db_session.flush()
                db_session.add(
                    StockCountRound(
                        company_id=execution.company_id, count_item_id=row.id, number=1, kind="initial", status="submitted",
                        reference_balance=Decimal(0), ledger_marker_start=0, ledger_marker_end=marker, marker_balance=Decimal(0),
                        marker_entry=marker, marked_at=at(days), submitted_at=at(days),
                    )
                )  # fmt: skip
            await db_session.flush()
            return execution

    return World()


@pytest.fixture
async def item(make_item, add_movement):
    created = await make_item(name="Farinha")
    await add_movement(created, quantity="100000")  # initial balance
    return created


async def read(db_session, ctx, *, days=DAYS, item_ids=None):
    return await public.get_item_consumption(db_session, ctx, min_window_days=days, item_ids=item_ids)


async def test_never_counted_item_is_absent(db_session, count_ctx, item):
    """Case 01."""
    assert await read(db_session, count_ctx) == {}


async def test_item_counted_once_is_absent(db_session, count_ctx, item, world):
    """Case 02."""
    await world.count([item], 0)

    assert await read(db_session, count_ctx) == {}


async def test_one_cycle(db_session, count_ctx, item, world):
    """Case 03."""
    await world.count([item], 0)
    await world.line(item, "count_consumption", -3500)
    last = await world.count([item], 7)

    result = (await read(db_session, count_ctx))[item.id]

    assert result.consumed == Decimal(3500)
    assert (result.days, result.cycles) == (Decimal("7.0000"), 1)
    assert (result.window_start, result.window_end) == (at(0), at(7))
    assert (result.last_execution_id, result.last_execution_code) == (last.id, f"CT-{last.code_number:04d}")


async def test_window_covers_cycles_up_to_the_minimum(db_session, count_ctx, item, world):
    """Case 04."""
    await world.count([item], 0)
    await world.line(item, "count_consumption", -3000)
    await world.count([item], 7)
    await world.line(item, "count_consumption", -2000)
    await world.count([item], 14)

    result = (await read(db_session, count_ctx))[item.id]

    assert (result.consumed, result.cycles, result.days) == (Decimal(5000), 2, Decimal("14.0000"))
    assert (result.window_start, result.window_end) == (at(0), at(14))


async def test_window_starts_at_the_latest_count_old_enough(db_session, count_ctx, item, world):
    """Case 05."""
    for week in range(5):
        if week:
            await world.line(item, "count_consumption", -1000 * week)
        await world.count([item], 7 * week)

    result = (await read(db_session, count_ctx))[item.id]

    assert (result.window_start, result.window_end, result.cycles) == (at(14), at(28), 2)
    assert result.consumed == Decimal(3000 + 4000)


async def test_purchases_and_their_reversals_are_not_consumption(db_session, count_ctx, item, world):
    """Case 06."""
    await world.count([item], 0)
    purchase = await world.line(item, "purchase", 5000)
    await world.line(item, "reversal", -5000, of=purchase)
    await world.line(item, "purchase", 2000)
    await world.line(item, "count_consumption", -3000)
    await world.count([item], 7)

    assert (await read(db_session, count_ctx))[item.id].consumed == Decimal(3000)


async def test_manual_exit_counts_and_losses_do_not(db_session, count_ctx, item, world):
    """Case 07 (Q1 C)."""
    await world.count([item], 0)
    await world.line(item, "count_consumption", -3000)
    await world.line(item, "stock_adjustment", -500)
    waste = await world.line(item, "waste", -1000)
    await world.line(item, "reversal", 1000, of=waste)
    await world.line(item, "waste", -700)
    await world.count([item], 7)

    assert (await read(db_session, count_ctx))[item.id].consumed == Decimal(3500)


async def test_net_surplus_is_negative(db_session, count_ctx, item, world):
    """Case 08."""
    await world.count([item], 0)
    await world.line(item, "count_consumption", -500)
    await world.line(item, "count_surplus", 2000)
    await world.count([item], 7)

    assert (await read(db_session, count_ctx))[item.id].consumed == Decimal(-1500)


async def test_partial_count_cuts_only_the_items_it_counted(db_session, count_ctx, item, make_item, add_movement, world):
    """Case 09."""
    other = await make_item(name="Açúcar")
    await add_movement(other, quantity="100000")
    await world.count([item, other], 0)
    await world.count([item], 7)
    await world.count([item, other], 14)

    result = await read(db_session, count_ctx, days=7)

    assert (result[item.id].window_start, result[item.id].cycles) == (at(7), 1)
    assert (result[other.id].window_start, result[other.id].cycles) == (at(0), 1)


async def test_excluded_item_is_not_a_cut(db_session, count_ctx, item, world):
    """Case 10."""
    await world.count([item], 0)
    await world.count([item], 7, excluded=[item])
    await world.count([item], 14)

    result = (await read(db_session, count_ctx, days=7))[item.id]

    assert (result.window_start, result.cycles) == (at(0), 1)


async def test_reversed_count_is_not_a_cut_and_its_lines_cancel(db_session, count_ctx, item, world):
    """Case 11."""
    await world.count([item], 0)
    baixa = await world.line(item, "count_consumption", -3000)
    await world.count([item], 7, reverse=True)
    await world.line(item, "reversal", 3000, of=baixa)
    await world.line(item, "count_consumption", -1000)
    await world.count([item], 14)

    result = (await read(db_session, count_ctx))[item.id]

    assert (result.window_start, result.window_end, result.consumed, result.cycles) == (at(0), at(14), Decimal(1000), 1)


async def test_last_count_reversed_moves_the_end_back(db_session, count_ctx, item, world):
    """Case 11 (the last one)."""
    await world.count([item], 0)
    await world.line(item, "count_consumption", -3000)
    first_end = await world.count([item], 7)
    await world.line(item, "count_consumption", -1000)
    await world.count([item], 14, reverse=True)

    result = (await read(db_session, count_ctx))[item.id]

    assert (result.window_end, result.consumed, result.last_execution_id) == (at(7), Decimal(3000), first_end.id)


async def test_another_company_is_invisible(db_session, count_ctx, item, make_item, make_category, company_b, admin_b, world):
    """Case 12."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    await world.count([other], 0, company=company_b, user=admin_b)
    await world.count([other], 7, company=company_b, user=admin_b)

    assert await read(db_session, count_ctx) == {}
    assert await read(db_session, count_ctx, item_ids=[other.id]) == {}


async def test_dates_do_not_depend_on_the_session_time_zone(db_session, count_ctx, item, world):
    """Case 13: counts near the local midnight, the database session in America/Sao_Paulo."""
    await db_session.execute(text("SET LOCAL TIME ZONE 'America/Sao_Paulo'"))
    await world.count([item], -0.5)  # 03:00 UTC = midnight in Sao Paulo
    await world.line(item, "count_consumption", -3500)
    await world.count([item], 6.5)

    result = (await read(db_session, count_ctx))[item.id]

    assert (result.days, result.consumed) == (Decimal("7.0000"), Decimal(3500))


async def test_number_of_queries_does_not_grow_with_the_items(db_session, count_ctx, item, make_item, add_movement, world):
    """Case 14."""
    queries: list[str] = []
    engine = db_session.sync_session.get_bind()

    def count_query(conn, cursor, statement, *args):
        queries.append(statement)

    async def run(items):
        queries.clear()
        event.listen(engine, "before_cursor_execute", count_query)
        try:
            await read(db_session, count_ctx, item_ids=[each.id for each in items])
        finally:
            event.remove(engine, "before_cursor_execute", count_query)
        return len(queries)

    items = [item]
    for index in range(29):
        other = await make_item(name=f"Insumo {index}")
        await add_movement(other, quantity="100000")
        items.append(other)
    await world.count(items, 0)
    await world.line(item, "count_consumption", -1000)
    await world.count(items, 7)

    assert await run(items[:3]) == await run(items) == 2


def test_report_sums_are_the_same_as_before():
    """Case 15: the report's real consumption and value (entries out, reversals netted); the whole
    report is covered by the Stock-Count 18 and 30 suites."""
    item_id = uuid.uuid4()

    def total(kind, quantity, value, reversal=False):
        return LedgerTotal(item_id=item_id, movement_type=kind, reversal=reversal, quantity=Decimal(quantity), value=Decimal(value))

    lines = [
        total(MovementType.PURCHASE, 5000, 50),
        total(MovementType.INITIAL_BALANCE, 1000, 10),
        total(MovementType.PRODUCTION_OUTPUT, 2000, 20),
        total(MovementType.COUNT_CONSUMPTION, -3000, -30),
        total(MovementType.WASTE, -1000, -10),
        total(MovementType.WASTE, 400, 4, reversal=True),
    ]

    assert (consumed_quantity(lines), consumed_value(lines)) == (Decimal(3600), Decimal(36))
    assert consumed_quantity(lines, without_losses=True) == Decimal(3000)


async def test_counts_less_than_a_day_apart_are_left_out(db_session, count_ctx, item, world):
    """Case 16."""
    await world.count([item], 0)
    await world.count([item], 0.5)

    assert await read(db_session, count_ctx) == {}
