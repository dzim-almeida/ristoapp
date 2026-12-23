"""The CMV, the consumption and the report when the unit of an item changes (Stock-Count 44 §10, cases 11 to
20): the older item and the new one are one item."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from sqlalchemy import func, select

from src.modules.inventory.conversion import ItemLineage, ReplacementLink
from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.inventory.public import CycleLedgerTotal, ItemKind, LedgerTotal, MovementType, Unit, to_display
from src.modules.production.services.item_replacement import production_replacement
from src.modules.recipes.public import recipe_replacement
from src.modules.stock_count import public
from src.modules.stock_count.database.model import StockCountItem
from src.modules.stock_count.services.cmv import ClosingInfo, build_cycles
from src.modules.stock_count.services.lineage import merge_cycle_totals, merge_quantities, merge_scope
from tests.item_replacement import conversion_of, replace
from tests.modules.production.conftest import kitchen, open_order  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.stock_count.conftest import start_count, unit
from tests.modules.stock_count.count_world import CountWorld
from tests.modules.stock_count.cycle_world import CMV_URL, at, cmv_of, move_cut
from tests.modules.stock_count.test_closings_api import start_closing
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.test_report_api import complete_order, report_of, row_of
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, measured, validate

pytestmark = pytest.mark.anyio


async def _book(session, item_id) -> Decimal:
    stmt = select(StockMovement.balance_after).where(StockMovement.item_id == item_id).order_by(StockMovement.entry_number.desc()).limit(1)
    return await session.scalar(stmt) or Decimal(0)


async def _close(client, headers, session, n: int | None) -> dict:
    """A closing with every item measured at its book, in its unit; its cut moved to day n (None: now)."""
    execution, rows = await start_closing(client, headers)
    for row in rows:
        stored = await session.get(StockCountItem, uuid.UUID(row["id"]), populate_existing=True)
        book = to_display(await _book(session, stored.item_id), Unit(stored.unit))
        await measured(client, headers, execution, row, unit(str(book), stored.unit))
    await submit(client, headers, execution)
    response = await validate(client, headers, execution)
    assert response.status_code == 200, response.text
    if n is not None:
        await move_cut(session, execution, n)
    return response.json()["data"]


async def _line(add_movement, item, kind: str, quantity, value, cost, n: int, **extra):
    fields = {"origin": "stock_count", "reference_id": uuid.uuid4(), "reference_code": "CT-9999"} if kind.startswith("count") else {}
    if kind in ("waste", "cost_adjustment"):
        fields["reason"] = "Planejado"
    if kind == "cost_adjustment":
        fields |= {"input_quantity": Decimal(0), "input_unit": item.unit, "applied_factor": Decimal(1)}
    return await add_movement(
        item, movement_type=kind, quantity=str(quantity), total_value=Decimal(str(value)), unit_cost=Decimal(str(cost)),
        average_cost_after=Decimal(str(cost)), effective_at=at(n), **fields, **extra,
    )  # fmt: skip


async def _new(session, replaced) -> InventoryItem:
    return await session.get(InventoryItem, replaced.new.id)


async def _cycle(client, headers, closing) -> dict:
    response = await client.get(f"{CMV_URL}/cycles/{closing['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _figures(cycle: dict) -> tuple:
    names = ("opening_value", "entries_value", "cost_adjustments_value", "closing_value", "total")
    return tuple(Decimal(cycle[name]) for name in names)


@pytest.fixture
async def cheese(make_item, add_movement):
    """10 kg at R$ 50.00/kg: R$ 500.00."""
    item = await make_item(name="Queijo")
    await _line(add_movement, item, "initial_balance", 10000, "500.00", "0.05", 0)
    return item


async def test_the_cycle_of_the_change(client, db_session, count_ctx, as_admin, add_movement, cheese):
    """Cases 11 and 16: R$ 500 at the opening, R$ 100 lost in kg, R$ 150 consumed in un, R$ 250 at the closing."""
    await _close(client, as_admin, db_session, 1)
    await _line(add_movement, cheese, "waste", -2000, "-100.00", "0.05", 3)
    replaced = await replace(db_session, count_ctx, cheese, "un", 8000, 40, handlers=[public.stock_count_replacement])
    await _line(add_movement, await _new(db_session, replaced), "count_consumption", -15, "-150.00", 10, 5)
    closing = await _close(client, as_admin, db_session, None)

    [listed] = (await cmv_of(client, as_admin, 1, 40))["cycles"]
    cycle = await _cycle(client, as_admin, closing)

    assert _figures(listed) == _figures(cycle) == (500, 0, 0, 250, 250)
    assert (Decimal(cycle["parts"]["losses"]), Decimal(cycle["parts"]["raw_counted"]), Decimal(cycle["parts"]["others"])) == (100, 150, 0)
    assert cycle["revisions"] == []
    [item] = cycle["items"]
    assert (item["item_id"], item["name"], item["unit"], Decimal(item["cmv"])) == (str(replaced.new.id), "Queijo", "un", 250)


async def test_the_cycles_closed_before_do_not_change(client, db_session, count_ctx, as_admin, add_movement, cheese):
    """Case 12: the whole answer, but the id and the unit of the item."""
    await _close(client, as_admin, db_session, 1)
    await _line(add_movement, cheese, "purchase", 2000, "120.00", "0.05166667", 3)
    await _line(add_movement, cheese, "count_consumption", -3000, "-155.00", "0.05166667", 5)
    await _close(client, as_admin, db_session, 8)
    await _line(add_movement, cheese, "waste", -1000, "-51.67", "0.05166667", 10)
    last = await _close(client, as_admin, db_session, 15)
    before, detail = await cmv_of(client, as_admin, 1, 15), await _cycle(client, as_admin, last)
    assert len(before["cycles"]) == 2

    replaced = await replace(db_session, count_ctx, cheese, "un", 8000, 40, handlers=[public.stock_count_replacement])

    assert await cmv_of(client, as_admin, 1, 15) == before
    after = await _cycle(client, as_admin, last)
    for item in detail["items"]:
        item |= {"item_id": str(replaced.new.id), "unit": "un"}
    assert after == detail


async def test_purchases_before_and_after_the_change(client, db_session, count_ctx, as_admin, add_movement, cheese):
    """Cases 13 and 14: two changes in the same cycle, a purchase in each unit."""
    await _close(client, as_admin, db_session, 1)
    await _line(add_movement, cheese, "purchase", 2000, "100.00", "0.05", 2)
    first = await replace(db_session, count_ctx, cheese, "un", 12000, 60, handlers=[public.stock_count_replacement])
    middle = await _new(db_session, first)
    await _line(add_movement, middle, "purchase", 5, "50.00", 10, 3)
    second = await replace(db_session, count_ctx, middle, "l", 65, 13000, handlers=[public.stock_count_replacement])
    last = await _new(db_session, second)
    await _line(add_movement, last, "purchase", 1000, "50.00", "0.05", 4)
    await _line(add_movement, last, "count_consumption", -4000, "-200.00", "0.05", 5)
    cycle = await _cycle(client, as_admin, await _close(client, as_admin, db_session, None))
    assert _figures(cycle) == (500, 200, 0, 500, 200)
    assert [item["item_id"] for item in cycle["items"]] == [str(last.id)]
    assert cycle["revisions"] == []


async def test_a_purchase_dated_in_a_closed_cycle_is_a_revision(client, db_session, count_ctx, as_admin, add_movement, cheese):
    """Case 15: written in the new item, it revises the cycle as it would without the change."""
    await _close(client, as_admin, db_session, 1)
    closing = await _close(client, as_admin, db_session, 8)
    replaced = await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=[public.stock_count_replacement])
    assert (await _cycle(client, as_admin, closing))["revisions"] == []
    new = await _new(db_session, replaced)
    await _line(add_movement, new, "purchase", 5, "50.00", 10, 3)
    await _line(add_movement, new, "count_consumption", -2, "-20.00", 10, 4)
    cycle = await _cycle(client, as_admin, closing)
    assert _figures(cycle) == (500, 50, 0, 530, 20)
    [revision] = cycle["revisions"]
    assert (revision["kind"], revision["item"], revision["movement_type"], Decimal(revision["value"])) == (
        "changed_since_validation", {"id": str(new.id), "name": "Queijo"}, "count_consumption", 20,
    )  # fmt: skip


async def test_cost_adjustments_on_both_sides(client, db_session, count_ctx, as_admin, add_movement, cheese):
    """Case 17: the compensation of a reversal (Transactions 25) is a cost adjustment, before or after the change."""
    await _close(client, as_admin, db_session, 1)
    await _line(add_movement, cheese, "cost_adjustment", 0, "-100.00", "0.04", 2)
    replaced = await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=[public.stock_count_replacement])
    new = await _new(db_session, replaced)
    await _line(add_movement, new, "cost_adjustment", 0, "50.00", 9, 3)
    await _line(add_movement, new, "count_consumption", -10, "-90.00", 9, 4)
    cycle = await _cycle(client, as_admin, await _close(client, as_admin, db_session, None))
    assert _figures(cycle) == (500, 0, -50, 360, 90)
    assert Decimal(cycle["parts"]["others"]) == 0


T0 = datetime(2026, 11, 1, 15, tzinfo=UTC)


@pytest.fixture
def world(db_session, admin_a, make_execution, add_movement):
    return CountWorld(db_session, admin_a, make_execution, add_movement, lambda days: T0 + timedelta(days=days))


async def test_the_consumption_does_not_wait_for_new_counts(db_session, count_ctx, make_item, add_movement, world):
    """Case 18."""
    item, other = await make_item(name="Farinha"), await make_item(name="Arroz")
    for each in (item, other):
        await add_movement(each, quantity="100000")
    await world.count([item, other], 0)
    await world.line(item, "count_consumption", -3500)
    await world.line(item, "waste", -500)
    await world.line(other, "count_consumption", -700)
    await world.count([item, other], 7)

    replaced = await replace(db_session, count_ctx, item, "un", 96000, 960, handlers=[public.stock_count_replacement])
    new = await _new(db_session, replaced)

    async def read(ids=None):
        return await public.get_item_consumption(db_session, count_ctx, min_window_days=14, item_ids=ids)

    found = await read()
    assert (set(found), found[new.id].consumed, found[new.id].cycles) == ({new.id, other.id}, 35, 1)
    assert found[other.id].consumed == 700
    await world.line(new, "count_consumption", -40)
    last = await world.count([new], 14)
    both = (await read([new.id]))[new.id]
    assert (both.item_id, both.consumed, both.cycles, both.days) == (new.id, 75, 2, Decimal("14.0000"))
    assert both.last_execution_id == last.id
    assert await read([item.id]) == {new.id: both}


async def test_the_first_report_of_the_new_item(
    client, db_session, count_ctx, as_admin, add_movement, kitchen  # noqa: F811
):
    """Case 19: from the last count of the old one, everything in un (10 un per kg); and the older report stays."""
    onion = kitchen["cebola"]

    async def count(item, quantity: str, code: str) -> dict:
        execution, [row] = await start_count(client, as_admin, [item])
        await measured(client, as_admin, execution, row, unit(quantity, code))
        await submit(client, as_admin, execution)
        assert (await validate(client, as_admin, execution)).status_code == 200
        return execution

    await count(onion, "8", "kg")
    await complete_order(client, as_admin, kitchen)  # 3 kg by the recipe
    old_count = await count(onion, "7.5", "kg")
    old_report = await report_of(client, as_admin, old_count)
    await complete_order(client, as_admin, kitchen)
    await add_movement(onion, movement_type="waste", quantity="-500", total_value=Decimal("-2.50"), unit_cost=Decimal("0.005"),
                       average_cost_after=Decimal("0.005"), reason="Planejado")  # fmt: skip
    replaced = await replace(
        db_session, count_ctx, onion, "un", 7000, 70,
        handlers=[recipe_replacement, production_replacement, public.stock_count_replacement],
    )  # fmt: skip
    new = await _new(db_session, replaced)
    await add_movement(new, movement_type="purchase", quantity="10", total_value=Decimal("5.00"), unit_cost=Decimal("0.5"),
                       average_cost_after=Decimal("0.5"), input_unit="un")  # fmt: skip
    await complete_order(client, as_admin, kitchen)  # 30 un by the recipe
    new_count = await count(new, "15", "un")

    row = row_of(await report_of(client, as_admin, new_count), "Cebola Branca")
    assert row["window_start"] == row_of(old_report, "Cebola Branca")["window_end"]
    # 80 un in the book, 15 counted, 5 lost before the change; the orders explain 30 + 30
    assert (row["unit"], row["real"], row["real_value"], row["estimated"], row["losses"]) == ("un", "70.000", "35.00", "60.000", "5.000")
    assert (row["unexplained"], row["use"]) == ("5.000", "sub_recipe_only")
    assert await report_of(client, as_admin, old_count) == old_report


async def test_the_warnings_of_the_validation_see_the_older_item(client, db_session, count_ctx, as_admin, kitchen):  # noqa: F811
    """§6.7: the orders of the old item explain what the first count of the new one should find."""
    onion = kitchen["cebola"]
    await complete_order(client, as_admin, kitchen)
    replaced = await replace(
        db_session, count_ctx, onion, "un", 8000, 80,
        handlers=[recipe_replacement, production_replacement, public.stock_count_replacement],
    )  # fmt: skip
    execution, [row] = await start_count(client, as_admin, [replaced.new])
    await measured(client, as_admin, execution, row, unit("79", "un"))
    await submit(client, as_admin, execution)
    warnings = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/pendings", headers=as_admin)).json()["data"]["warnings"]
    [warning] = [each for each in warnings if each["kind"] == "consumption_below_estimate"]
    assert (warning["real"], warning["estimated"]) == ("1.000", "30.000")


# --- the pure functions ---------------------------------------------------------------------------


def _link(old: uuid.UUID, new: uuid.UUID, conversion) -> ReplacementLink:
    return ReplacementLink(old_item_id=old, new_item_id=new, conversion=conversion)


class _Item:
    def __init__(self, base_unit: str) -> None:
        self.base_unit = base_unit


def test_quantities_are_merged_by_the_exact_ratio():
    """10 kg = 30 un, then 30 un = 7 L; nothing is rounded on the way. The item asked rules the unit."""
    a, b, c = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    lineage = ItemLineage([
        _link(a, b, conversion_of(_Item("g"), "un", 10000, 30)), _link(b, c, conversion_of(_Item("un"), "l", 30, 7000)),
    ])  # fmt: skip

    def row(item: uuid.UUID, kind: MovementType, quantity: str) -> LedgerTotal:
        return LedgerTotal(item_id=item, movement_type=kind, reversal=False, quantity=Decimal(quantity), value=Decimal(1))

    totals = {
        a: [row(a, MovementType.WASTE, "-1000"), row(a, MovementType.UNIT_CHANGE, "-9000")],
        b: [row(b, MovementType.UNIT_CHANGE, "27"), row(b, MovementType.WASTE, "-3")],
        c: [row(c, MovementType.WASTE, "-10")],
    }
    merged = merge_quantities(totals, lineage, [b, c])
    assert [each.quantity for each in merged[c]] == [Decimal(-10), Decimal(-700), Decimal(-700)]
    assert [each.quantity for each in merged[b]] == [Decimal(-3), Decimal(-3)]
    assert merge_quantities(totals, ItemLineage(), [a]) == {a: totals[a]}


_ENTRIES = [MovementType.PURCHASE, MovementType.INITIAL_BALANCE, MovementType.COUNT_SURPLUS]
_OUT = [MovementType.COUNT_CONSUMPTION, MovementType.WASTE, MovementType.STOCK_ADJUSTMENT]
_ANY = [MovementType.COST_ADJUSTMENT]


@st.composite
def _books(draw):
    """(closings, lines of one item in order: (segment, type, value), positions where the unit changes)."""
    count = draw(st.integers(2, 6))
    segments = sorted(draw(st.lists(st.integers(0, count - 1), min_size=1, max_size=20)))
    lines = []
    for segment in segments:
        kind = draw(st.sampled_from([*_ENTRIES, *_OUT, *_ANY]))
        value = Decimal(draw(st.integers(1, 100_000))) / 100
        sign = -1 if kind in _OUT or (kind in _ANY and draw(st.booleans())) else 1
        lines.append((segment, kind, sign * value))
    return count, lines, sorted(draw(st.lists(st.integers(0, len(lines)), min_size=1, max_size=3)))


@settings(max_examples=300, derandomize=True, deadline=None)
@given(book=_books())
def test_any_book_has_the_same_cmv_with_the_change_anywhere(book):
    """Case 20: 300 books, with 1 to 3 changes at any point. Without the change, one item; with it, a chain."""
    count, lines, changes = book
    start = datetime(2026, 1, 1, tzinfo=UTC)
    closings = [ClosingInfo(uuid.uuid4(), f"CT-{k:04d}", start + timedelta(days=7 * k), True, None, None) for k in range(count)]
    chain = [uuid.uuid4() for _ in range(len(changes) + 1)]
    lineage = ItemLineage(
        _link(old, new, conversion_of(_Item("g"), "un", 10, 3) if index % 2 == 0 else conversion_of(_Item("un"), "kg", 3, 7))
        for index, (old, new) in enumerate(zip(chain, chain[1:], strict=False))
    )
    single, split, balance, now = [], [], Decimal(0), 0
    for position in range(len(lines) + 1):
        while now < len(changes) and changes[now] == position:
            segment = lines[min(position, len(lines) - 1)][0]
            split.append(CycleLedgerTotal(segment, chain[now], MovementType.UNIT_CHANGE, -balance))
            split.append(CycleLedgerTotal(segment, chain[now + 1], MovementType.UNIT_CHANGE, balance))
            now += 1
        if position < len(lines):
            segment, kind, value = lines[position]
            single.append(CycleLedgerTotal(segment, chain[-1], kind, value))
            split.append(CycleLedgerTotal(segment, chain[now], kind, value))
            balance += value
    # Each closing requires the item the company had then: any member of the chain
    required = {closing.execution_id: {chain[k % len(chain)]} for k, closing in enumerate(closings)}
    scope = merge_scope(required, lineage)
    assert scope == {closing.execution_id: {chain[-1]} for closing in closings}
    kinds = {chain[-1]: ItemKind.RAW}
    assert build_cycles(closings, merge_cycle_totals(split, lineage), kinds, scope) == build_cycles(closings, single, kinds, scope)


async def test_the_replaced_item_keeps_no_balance(db_session, count_ctx, cheese):
    replaced = await replace(db_session, count_ctx, cheese, "un", 10000, 50, handlers=[public.stock_count_replacement])
    assert await _book(db_session, cheese.id) == 0
    total = select(func.sum(StockMovement.total_value)).where(StockMovement.item_id.in_([cheese.id, replaced.new.id]))
    assert await db_session.scalar(total) == 500
