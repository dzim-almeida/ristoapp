"""Purchases by item and supplier, and the last one before a moment (Inventory 67 §10, cases 01 to 17)."""

import uuid
from collections import defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D

import pytest
from sqlalchemy import event

from src.modules.inventory.database.model import StockOrigin
from src.modules.inventory.public import (
    InventoryContractError,
    PurchaseRequest,
    StockReference,
    get_cycle_ledger_totals,
    get_item_lineage,
    get_purchase_totals,
    get_supplier_last_purchases,
    post_purchase_entry,
)

pytestmark = pytest.mark.anyio

B0 = datetime(2026, 11, 2, 12, tzinfo=UTC)
B1 = datetime(2026, 11, 9, 12, tzinfo=UTC)
B2 = datetime(2026, 11, 16, 12, tzinfo=UTC)
DAY, SECOND = timedelta(days=1), timedelta(seconds=1)


@pytest.fixture
def buy(add_movement):
    """An Entrada straight in the ledger: R$ `value` for `quantity` base units, at `at`."""

    async def factory(item, value: str, quantity: str, at: datetime, supplier=None):
        return await add_movement(
            item, movement_type="purchase", quantity=quantity, input_unit=item.base_unit, total_value=D(value),
            unit_cost=(D(value) / D(quantity)).quantize(D("0.00000001")), effective_at=at,
            supplier_id=supplier.id if supplier else None,
        )  # fmt: skip

    return factory


@pytest.fixture
def undo(add_movement):
    """The reversal of a line, dated as the line or at `at`."""

    async def factory(item, line, at: datetime | None = None):
        return await add_movement(
            item, movement_type="reversal", reversal_of_id=line.id, quantity=str(-line.quantity), input_unit=item.base_unit,
            total_value=-line.total_value, reason="Lançada errada", effective_at=at or line.effective_at,
        )  # fmt: skip

    return factory


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


@contextmanager
def statements_of(db_session) -> Iterator[list[str]]:
    engine = db_session.sync_session.get_bind()
    statements: list[str] = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(engine, "before_cursor_execute", record)


def table(rows) -> dict[tuple, tuple]:
    """{(segment, item, supplier): (received value, priced value, priced quantity)}; one row per key."""
    found = {
        (row.segment, row.item_id, row.supplier_id): (row.received_value, row.priced_value, row.priced_quantity)
        for row in rows
    }
    assert len(found) == len(rows)
    return found


# --- totals ------------------------------------------------------------------------------------


async def test_entradas_around_the_breaks(db_session, count_ctx, flour, buy):
    """Case 01: the start of a segment is out of it and the end is in."""
    for value, at in (
        ("1.00", B0 - DAY), ("2.00", B0), ("4.00", B0 + SECOND), ("8.00", B1), ("16.00", B1 + SECOND), ("32.00", B1 + DAY),
    ):  # fmt: skip
        await buy(flour, value, "100", at)

    rows = await get_purchase_totals(db_session, count_ctx, breaks=[B0, B1])

    assert table(rows) == {
        (0, flour.id, None): (D(3), D(3), D(200)),
        (1, flour.id, None): (D(12), D(12), D(200)),
    }


async def test_one_row_for_each_supplier_and_one_without(db_session, count_ctx, flour, buy, make_supplier):
    """Case 02."""
    north, south = await make_supplier(name="Norte"), await make_supplier(name="Sul")
    await buy(flour, "10.00", "1000", B0, north)
    await buy(flour, "12.00", "1000", B0, south)
    await buy(flour, "7.00", "500", B0)

    rows = await get_purchase_totals(db_session, count_ctx, breaks=[B0])

    assert table(rows) == {
        (0, flour.id, north.id): (D(10), D(10), D(1000)),
        (0, flour.id, south.id): (D(12), D(12), D(1000)),
        (0, flour.id, None): (D(7), D(7), D(500)),
    }


async def test_an_entrada_reversed_on_its_date(db_session, count_ctx, flour, buy, undo, make_supplier):
    """Case 03."""
    north = await make_supplier(name="Norte")
    await undo(flour, await buy(flour, "10.00", "1000", B0, north))

    rows = await get_purchase_totals(db_session, count_ctx, breaks=[B0])

    assert table(rows) == {(0, flour.id, north.id): (D(0), D(0), D(0))}


async def test_an_entrada_reversed_in_the_next_segment(db_session, count_ctx, flour, buy, undo, make_supplier):
    """Case 04: the reversal has no supplier of its own; it takes the one of the Entrada."""
    north = await make_supplier(name="Norte")
    await undo(flour, await buy(flour, "10.00", "1000", B0, north), B1)

    rows = await get_purchase_totals(db_session, count_ctx, breaks=[B0, B1])

    assert table(rows) == {
        (0, flour.id, north.id): (D(10), D(0), D(0)),
        (1, flour.id, north.id): (D(-10), D(0), D(0)),
    }


async def test_what_is_not_a_purchase_is_out(db_session, count_ctx, flour, add_movement, undo, replace_item):
    """Case 05: initial balance, cost adjustment, loss (and its reversal) and change of unit."""
    await add_movement(
        flour, quantity="1000", total_value=D(10), unit_cost=D("0.01"), average_cost_after=D("0.01"), effective_at=B0
    )
    await add_movement(
        flour, movement_type="cost_adjustment", quantity="0", input_quantity=D(0), total_value=D(5), reason="Nota corrigida",
        unit_cost=D("0.015"), average_cost_after=D("0.015"), effective_at=B0,
    )  # fmt: skip
    loss = await add_movement(
        flour, movement_type="waste", quantity="-100", total_value=D("-1.50"), reason="Caiu",
        average_cost_after=D("0.015"), effective_at=B0,
    )  # fmt: skip
    await undo(flour, loss)
    await replace_item(flour, "un", "1000", "1")

    assert await get_purchase_totals(db_session, count_ctx, breaks=[datetime.now(UTC) + DAY]) == []


async def _receive(db_session, ctx, item, value: str, kilos: str):
    """The Entrada of a Pedido, as the purchasing module writes it."""
    request = PurchaseRequest.model_validate(
        {"movement_type": "purchase", "item_id": str(item.id), "quantity": kilos, "unit": "kg", "cost": {"total_value": value}}
    )
    reference = StockReference(origin=StockOrigin.PURCHASING, id=uuid.uuid4(), code="PD-0001")
    return await post_purchase_entry(db_session, ctx, request, reference=reference)


async def test_the_entrada_of_a_pedido_and_the_manual_one(db_session, count_ctx, flour, buy):
    """Case 06."""
    await buy(flour, "30.00", "1000", B0)
    await _receive(db_session, count_ctx, flour, "70.00", "2")

    [row] = await get_purchase_totals(db_session, count_ctx, breaks=[datetime.now(UTC) + DAY])

    assert (row.received_value, row.priced_value, row.priced_quantity) == (D(100), D(100), D(3000))


async def test_a_changed_unit_is_one_item(db_session, count_ctx, flour, buy, replace_item, make_supplier):
    """Case 07: 10 kg are 50 un; 4 kg before the change and 10 un after it."""
    north = await make_supplier(name="Norte")
    await buy(flour, "80.00", "4000", B0, north)
    units = await replace_item(flour, "un", "10000", "50")
    await buy(units, "45.00", "10", B0, north)

    rows = await get_purchase_totals(db_session, count_ctx, breaks=[B0])

    assert table(rows) == {(0, units.id, north.id): (D(125), D(125), D(30))}


async def test_how_many_purchases_gave_the_price(db_session, count_ctx, flour, buy, undo, replace_item, make_supplier):
    """Inventory 72 · cases 18 and 19: the ones never reversed, before and after a change of unit."""
    north = await make_supplier(name="Norte")
    await buy(flour, "80.00", "4000", B0, north)
    await undo(flour, await buy(flour, "10.00", "1000", B0, north), B1)
    [before] = await get_purchase_totals(db_session, count_ctx, breaks=[B0])
    units = await replace_item(flour, "un", "10000", "50")
    await buy(units, "45.00", "10", B0, north)
    [after] = await get_purchase_totals(db_session, count_ctx, breaks=[B0])

    assert (before.purchases, after.purchases) == (1, 2)


async def test_an_old_purchase_all_reversed_keeps_zero(db_session, count_ctx, flour, buy, undo, replace_item):
    """§6.3: a quantity of zero is not converted into the smallest step."""
    await undo(flour, await buy(flour, "80.00", "4000", B0), B1)
    await buy(flour, "20.00", "1000", B2)
    units = await replace_item(flour, "un", "10000", "50")

    rows = await get_purchase_totals(db_session, count_ctx, breaks=[B0, B1])

    assert table(rows) == {(0, units.id, None): (D(80), D(0), D(0)), (1, units.id, None): (D(-80), D(0), D(0))}


async def test_another_company_never_appears(
    db_session, count_ctx, flour, buy, make_item, make_category, make_supplier, company_b
):
    """Case 08."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"), name="Farinha")
    await buy(flour, "10.00", "1000", B0)
    await buy(other, "99.00", "1000", B0, await make_supplier(company_b, name="Fornecedor B"))

    rows = await get_purchase_totals(db_session, count_ctx, breaks=[B0])

    assert table(rows) == {(0, flour.id, None): (D(10), D(10), D(1000))}


async def test_the_purchases_close_with_the_cmv(
    db_session, count_ctx, flour, buy, undo, add_movement, replace_item, make_item, make_supplier
):
    """Case 09: by segment and item, the same R$ of the purchase type of the cycle reads."""
    north, south = await make_supplier(name="Norte"), await make_supplier(name="Sul")
    rice = await make_item(name="Arroz")
    await add_movement(
        flour, quantity="5000", total_value=D(50), unit_cost=D("0.01"), average_cost_after=D("0.01"), effective_at=B0 - DAY
    )
    await buy(flour, "10.00", "1000", B0, north)
    await undo(flour, await buy(flour, "33.33", "700", B0, south))
    await undo(flour, await buy(flour, "41.17", "900", B1, south), B2)
    await buy(rice, "12.34", "1000", B1)
    await buy(rice, "5.00", "300", B2 + SECOND, north)
    units = await replace_item(flour, "un", "10000", "50")
    await buy(units, "45.00", "10", B1, north)
    await _receive(db_session, count_ctx, rice, "70.00", "2")
    breaks = [B0, B1, B2, datetime.now(UTC) + DAY]

    mine: dict = defaultdict(D)
    for row in await get_purchase_totals(db_session, count_ctx, breaks=breaks):
        mine[row.segment, row.item_id] += row.received_value
    lineage = await get_item_lineage(db_session, count_ctx)
    cycles: dict = defaultdict(D)
    for total in await get_cycle_ledger_totals(db_session, count_ctx, breaks=breaks):
        if total.movement_type == "purchase":
            cycles[total.segment, lineage.newest(total.item_id)] += total.value

    assert dict(mine) == dict(cycles)
    assert mine[2, units.id] == D("-41.17")
    assert len(mine) == 5


@pytest.mark.parametrize("breaks", [[], [B1, B0], [B0, B0], [datetime(2026, 11, 2, 12)]])  # noqa: DTZ001
async def test_invalid_breaks(db_session, count_ctx, breaks):
    """Case 10."""
    with pytest.raises(InventoryContractError):
        await get_purchase_totals(db_session, count_ctx, breaks=breaks)


# --- the last purchase from each supplier --------------------------------------------------------


async def test_the_last_purchase_follows_the_date_of_the_fact(db_session, count_ctx, flour, buy, make_supplier):
    """Cases 02 and 11: the older one was written later."""
    north = await make_supplier(name="Norte")
    newer = await buy(flour, "36.00", "1000", B0, north)
    await buy(flour, "30.00", "1000", B0 - DAY, north)
    alone = await buy(flour, "5.00", "200", B0 - 2 * DAY)

    found = await get_supplier_last_purchases(db_session, count_ctx, [flour.id], until=B1)

    assert {(p.supplier_id, p.unit_cost, p.quantity_base, p.received_at, p.entry_number) for p in found} == {
        (north.id, D("0.036"), D(1000), B0, newer.entry_number),
        (None, D("0.025"), D(200), B0 - 2 * DAY, alone.entry_number),
    }
    assert {p.item_id for p in found} == {flour.id}


async def test_a_tie_of_dates_goes_to_the_latest_line(db_session, count_ctx, flour, buy):
    """Case 12."""
    await buy(flour, "36.00", "1000", B0)
    second = await buy(flour, "30.00", "1000", B0)

    [last] = await get_supplier_last_purchases(db_session, count_ctx, [flour.id], until=B1)

    assert (last.unit_cost, last.entry_number) == (D("0.03"), second.entry_number)


async def test_the_moment_itself_is_in(db_session, count_ctx, flour, buy):
    """Case 13."""
    await buy(flour, "30.00", "1000", B0)
    await buy(flour, "36.00", "1000", B0 + SECOND)

    [last] = await get_supplier_last_purchases(db_session, count_ctx, [flour.id], until=B0)

    assert (last.unit_cost, last.received_at) == (D("0.03"), B0)


async def test_a_purchase_reversed_later_gives_no_price(db_session, count_ctx, flour, buy, undo):
    """Case 14."""
    await buy(flour, "30.00", "1000", B0 - DAY)
    await undo(flour, await buy(flour, "36.00", "1000", B0), B2)

    [last] = await get_supplier_last_purchases(db_session, count_ctx, [flour.id], until=B0)

    assert last.unit_cost == D("0.03")


async def test_the_last_purchase_in_the_old_unit(db_session, count_ctx, flour, buy, replace_item, make_supplier):
    """Case 15: 10 kg are 50 un, so R$ 0.02 per gram is R$ 4.00 per unit."""
    north, south = await make_supplier(name="Norte"), await make_supplier(name="Sul")
    await buy(flour, "80.00", "4000", B0, north)
    await buy(flour, "60.00", "4000", B0 - DAY, south)
    units = await replace_item(flour, "un", "10000", "50")
    await buy(units, "35.00", "10", B0 + SECOND, south)

    by_new = await get_supplier_last_purchases(db_session, count_ctx, [units.id], until=B1)
    by_old = await get_supplier_last_purchases(db_session, count_ctx, [flour.id], until=B1)

    assert by_new == by_old
    assert {(p.item_id, p.supplier_id, p.unit_cost, p.quantity_base) for p in by_new} == {
        (units.id, north.id, D(4), D(20)),
        (units.id, south.id, D("3.5"), D(10)),
    }


async def test_absent_items_and_an_empty_list(db_session, count_ctx, flour, buy, make_item, make_category, company_b):
    """Case 16."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"), name="Farinha")
    await buy(other, "10.00", "1000", B0)

    assert await get_supplier_last_purchases(db_session, count_ctx, [other.id, flour.id, uuid.uuid4()], until=B1) == []
    with statements_of(db_session) as statements:
        assert await get_supplier_last_purchases(db_session, count_ctx, [], until=B1) == []
    assert statements == []


async def test_the_moment_needs_a_time_zone(db_session, count_ctx, flour):
    """§6.2."""
    with pytest.raises(InventoryContractError):
        await get_supplier_last_purchases(db_session, count_ctx, [flour.id], until=datetime(2026, 11, 2, 12))  # noqa: DTZ001


async def test_the_number_of_queries_is_fixed(db_session, count_ctx, buy, make_item, make_supplier):
    """Case 17: 3 and 40 items; nothing is locked."""
    north = await make_supplier(name="Norte")
    items = []

    async def measure() -> tuple[int, int]:
        with statements_of(db_session) as totals:
            assert len(await get_purchase_totals(db_session, count_ctx, breaks=[B0])) == len(items)
        with statements_of(db_session) as latest:
            found = await get_supplier_last_purchases(db_session, count_ctx, [item.id for item in items], until=B0)
        assert len(found) == len(items)
        assert not [sql for sql in totals + latest if "FOR UPDATE" in sql or "FOR SHARE" in sql]
        return len(totals), len(latest)

    sizes = []
    for size in (3, 40):
        while len(items) < size:
            items.append(await make_item(name=f"Insumo {len(items)}"))
            await buy(items[-1], "10.00", "1000", B0, north)
        sizes.append(await measure())

    assert sizes == [(2, 2), (2, 2)]
