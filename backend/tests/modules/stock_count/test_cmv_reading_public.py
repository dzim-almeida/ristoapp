"""The CMV of the closed cycles as the dashboard reads it (Stock-Count 74 §10): the items, the path, what the
sales said and the stock at each complete count. The ledger is written by hand; see `cycle_world.py`."""

import uuid
from decimal import Decimal as D

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import InventoryItem
from src.modules.stock_count import public
from tests.item_replacement import recorded_statements, replace
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.production.test_nested_semi_use import make_order  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.cycle_world import (
    at,
    close_at,
    cmv_of,
    confirm_sales_day,
    late_at_book,
    move_cut,
    put,
    sales_on,
    switch_sales,
)
from tests.modules.stock_count.test_item_replacement_cmv import _close, _line, _new

pytestmark = pytest.mark.anyio

COST = "0.01"
KINDS = {"start": "initial_balance", "buy": "purchase", "count": "count_consumption", "make": "production_output", "read": "label_use"}


@pytest.fixture
async def preparations(make_item_group):
    return await make_item_group(name="Preparos", is_system=True)


@pytest.fixture
async def items(make_item, preparations):
    """Two raw items and two semi-prepared ones. Without lines an item is still required by the counts."""
    return {
        "Carne": await make_item(name="Carne"),
        "Sal": await make_item(name="Sal"),
        "Caldo": await make_item(name="Caldo", kind="semi_prepared", group=preparations),
        "Molho": await make_item(name="Molho", kind="semi_prepared", group=preparations),
    }


@pytest.fixture
def write(add_movement, items):
    """Lines of (item, kind, R$ signed, day)."""

    async def factory(*lines) -> None:
        for name, kind, value, n in lines:
            await put(add_movement, items[name], KINDS.get(kind, kind), value, n, cost=COST)

    return factory


@pytest.fixture
def close(client, as_admin, db_session, items):
    async def factory(n: int, **kwargs) -> uuid.UUID:
        return uuid.UUID((await close_at(client, as_admin, db_session, items, n, **kwargs))["id"])

    return factory


@pytest.fixture
def read(db_session, count_ctx):
    async def factory(*cycles: uuid.UUID, stocks=()):
        return await public.get_cmv_reading(db_session, count_ctx, cycles=cycles, stocks=stocks)

    return factory


def by_name(cycle) -> dict:
    return {item.name: item for item in cycle.items}


def adds_up(cycle) -> bool:
    path = cycle.path
    parts = path.production + path.losses + path.adjustments + path.unexplained
    return parts == path.total == sum(item.cmv for item in cycle.items)


async def test_the_numbers_of_the_count_screen(client, as_admin, write, close, read, monkeypatch):
    """Case 01: total, items and stock of two cycles, as GET /stock-count/cmv answers them."""
    switch_sales(monkeypatch, False)
    await write(("Carne", "start", "2000.00", 0), ("Carne", "count", "-300.00", 5), ("Sal", "start", "50.00", 0))
    first = await close(1)
    second = await close(8)
    await write(("Carne", "buy", "500.00", 9), ("Carne", "waste", "-40.00", 10), ("Carne", "count", "-200.00", 12))
    third = await close(15)
    shown = {uuid.UUID(c["end"]["execution"]["id"]): c for c in (await cmv_of(client, as_admin, 1, 15))["cycles"]}

    found = await read(second, third, stocks=(first, second, third))

    assert set(found.cycles) == set(shown) == {second, third}
    for closing_id, cycle in found.cycles.items():
        assert cycle.path.total == D(shown[closing_id]["total"])
        assert sum(found.stocks[closing_id].values()) == D(shown[closing_id]["closing_value"])
        assert adds_up(cycle)
    beef = by_name(found.cycles[third])["Carne"]
    assert (beef.opening, beef.purchases, beef.losses, beef.closing, beef.cmv) == (1700, 500, 40, 1960, 240)
    assert (found.cycles[third].start.execution_id, found.cycles[third].end.complete) == (second, True)
    assert sum(found.stocks[first].values()) == 2050


async def test_purchases_and_initial_balances_apart(write, close, read):
    """Case 02: an item registered with stock in the middle of the cycle."""
    await write(("Carne", "start", "100.00", 0))
    await close(1)
    await write(("Sal", "start", "70.00", 3), ("Sal", "buy", "30.00", 4), ("Sal", "count", "-20.00", 5))
    final = await close(8)

    cycle = (await read(final)).cycles[final]

    salt = by_name(cycle)["Sal"]
    assert (salt.opening, salt.purchases, salt.initial_balance, salt.closing, salt.cmv) == (0, 30, 70, 80, 20)


@pytest.mark.parametrize("value", ["15.00", "-15.00"])
async def test_the_cost_adjustment(add_movement, items, write, close, read, value):
    """Case 03."""
    await write(("Carne", "start", "100.00", 0))
    await close(1)
    await _line(add_movement, items["Carne"], "cost_adjustment", 0, value, COST, 3)
    await write(("Carne", "count", "-30.00", 5))
    final = await close(8)

    beef = by_name((await read(final)).cycles[final])["Carne"]

    assert (beef.opening, beef.cost_adjustments, beef.closing, beef.cmv) == (100, D(value), 70 + D(value), 30)


async def test_a_semi_prepared_item(write, close, read):
    """Case 04: made, read, lost and taken out by the count."""
    await write(("Molho", "start", "10.00", 0))
    await close(1)
    await write(("Molho", "make", "90.00", 2), ("Molho", "read", "-50.00", 3), ("Molho", "waste", "-8.00", 4), ("Molho", "count", "-12.00", 5))
    final = await close(8)

    cycle = (await read(final)).cycles[final]

    sauce = by_name(cycle)["Molho"]
    assert (sauce.is_semi_prepared, sauce.produced, sauce.losses, sauce.closing, sauce.cmv) == (True, 90, 8, 30, -20)
    assert (cycle.path.production, cycle.path.losses, cycle.path.total) == (62, 8, -20)
    assert adds_up(cycle)


@pytest.fixture
def nested(db_session, write, close, make_order, items):  # noqa: F811
    """Production 27 §6.4: R$ 100 of raw items make stock; R$ 40 of it and R$ 60 of raw items make sauce."""

    async def factory() -> uuid.UUID:
        await write(("Carne", "start", "500.00", 0))
        await close(1)
        await write(
            ("Carne", "count", "-160.00", 7), ("Caldo", "make", "100.00", 2), ("Caldo", "read", "-40.00", 3),
            ("Molho", "make", "100.00", 3), ("Molho", "read", "-80.00", 4),
        )  # fmt: skip
        order = await make_order([(items["Caldo"], "40.00"), (items["Carne"], "60.00")], at=at(3))
        items["Molho da casa"] = await db_session.get(InventoryItem, order.output_item_id)
        return await close(8)

    return factory


async def test_the_semi_prepared_used_in_another_one(nested, read):
    """Case 05: it counts once."""
    final = await nested()

    cycle = (await read(final)).cycles[final]

    assert (cycle.path.production, cycle.path.unexplained, cycle.path.total) == (80, 0, 80)
    assert adds_up(cycle)


async def test_the_preparations_out_of_the_cmv(nested, read, preparations, db_session):
    """Case 06: nothing leaves as a preparation, so nothing is taken out of it."""
    preparations.counts_in_cmv = False
    await db_session.flush()
    final = await nested()

    cycle = (await read(final)).cycles[final]

    assert (cycle.path.production, cycle.path.unexplained, cycle.path.total) == (0, 160, 160)
    assert not {"Caldo", "Molho"} & set(by_name(cycle))


async def test_adjustments_and_other_exits(write, close, read):
    """Case 07: a surplus lowers them."""
    await write(("Carne", "start", "500.00", 0))
    await close(1)
    await write(
        ("Carne", "stock_adjustment", "-30.00", 2), ("Carne", "production_use", "-20.00", 3), ("Carne", "count_surplus", "5.00", 7),
    )  # fmt: skip
    final = await close(8)

    path = (await read(final)).cycles[final].path

    assert (path.adjustments, path.unexplained, path.total) == (45, 0, 45)


# --- the sales ------------------------------------------------------------------------------------


@pytest.fixture
def sold(client, as_admin, db_session, write, make_posting, items):  # noqa: F811
    """Closings of days 1 and 8 with their days of sales confirmed, and R$ 300 of beef out. `days`: the ones a
    posting of R$ 1.000 covers, with R$ 60 of beef and R$ 40 of sauce expected."""

    async def factory(*days: tuple[int, int], confirm: bool = True, revenue: str | None = "1000.00", twice: bool = False, **columns) -> uuid.UUID:
        await write(("Carne", "start", "2000.00", 0), ("Molho", "start", "100.00", 0), ("Carne", "count", "-300.00", 5))
        closings = []
        for n in (1, 8):
            closing = await close_at(client, as_admin, db_session, items, None)
            await move_cut(db_session, closing, n)
            if confirm:
                await confirm_sales_day(client, as_admin, closing, n)
            closings.append(closing)
        for first, last in days * (2 if twice else 1):
            await sales_on(
                db_session, make_posting, first, last, revenue,
                lines={items["Carne"]: ("1000", "60.00"), items["Molho"]: ("500", "40.00")}, **columns,
            )  # fmt: skip
        return uuid.UUID(closings[1]["id"])

    return factory


async def test_with_the_comparison_off(monkeypatch, sold, read):
    """Case 08: the rest of the answer is the same."""
    switch_sales(monkeypatch, True)
    final = await sold((2, 8))
    on = (await read(final)).cycles[final]
    switch_sales(monkeypatch, False)
    off = (await read(final)).cycles[final]

    assert off.sales is None and on.sales is not None
    assert (off.items, off.path, off.start, off.end) == (on.items, on.path, on.start, on.end)


async def test_without_asking_for_the_sales(monkeypatch, sold, db_session, count_ctx):
    """Dashboard 03: who does not use them does not read them; the default still does."""
    switch_sales(monkeypatch, True)
    final = await sold((2, 8))

    async def read(**options):
        return (await public.get_cmv_reading(db_session, count_ctx, cycles=[final], **options)).cycles[final]

    default, without = await read(), await read(with_sales=False)

    assert default.sales is not None and without.sales is None
    assert (without.items, without.path) == (default.items, default.path)


async def test_what_the_recipes_expected(monkeypatch, sold, read):
    """Case 09: "Vendas" is only of raw items; the forecast has the preparations too."""
    switch_sales(monkeypatch, True)
    final = await sold((2, 8))

    sales = (await read(final)).cycles[final].sales

    assert (sales.expected_raw, sales.forecast, sales.revenue) == (60, 100, 1000)
    assert sales.detail.reasons == []


@pytest.mark.parametrize(
    ("days", "options", "reason"),
    [
        (((2, 6),), {}, public.SalesReason.MISSING_DAYS),
        (((2, 8),), {"confirm": False}, public.SalesReason.SALES_DAY_UNCONFIRMED),
        (((2, 8),), {"twice": True}, public.SalesReason.UNCONFIRMED_OVERLAP),
    ],
    ids=["missing days", "unconfirmed day", "the same week twice"],
)
async def test_days_that_cannot_be_compared(monkeypatch, sold, read, days, options, reason):
    """Case 10."""
    switch_sales(monkeypatch, True)
    final = await sold(*days, **options)

    sales = (await read(final)).cycles[final].sales

    assert sales.detail.reasons == [reason]
    assert (sales.expected_raw, sales.forecast, sales.revenue) == (None, None, None)


async def test_a_posting_without_value(monkeypatch, sold, read):
    """Case 11: only the revenue is missing."""
    switch_sales(monkeypatch, True)
    final = await sold((2, 8), revenue=None)

    sales = (await read(final)).cycles[final].sales

    assert (sales.revenue, sales.expected_raw, sales.forecast) == (None, 60, 100)
    assert sales.detail.reasons == [public.SalesReason.MISSING_VALUE]


async def test_a_preparation_sold_out_of_the_cmv(monkeypatch, sold, read, preparations, db_session):
    """Case 12: what it took of raw items is in the CMV, so it stays in the forecast."""
    switch_sales(monkeypatch, True)
    preparations.counts_in_cmv = False
    await db_session.flush()
    final = await sold((2, 8))

    cycle = (await read(final)).cycles[final]

    assert "Molho" not in by_name(cycle)
    assert (cycle.sales.expected_raw, cycle.sales.forecast) == (60, 100)


# --- what is asked and what is answered -------------------------------------------------------------


async def test_a_single_count(write, close, read, items):
    """Case 13: no cycle yet, but there is stock."""
    await write(("Carne", "start", "100.00", 0), ("Sal", "start", "7.00", 0))
    only = await close(1)

    found = await read(only, stocks=(only,))

    assert found.cycles == {}
    assert {k: v for k, v in found.stocks[only].items() if v} == {items["Carne"].id: 100, items["Sal"].id: 7}


async def test_incomplete_cycles_and_counts_are_absent(client, as_admin, db_session, write, items, read):
    """Cases 14 and 15: a late count brings them back."""
    await write(("Carne", "start", "100.00", 0), ("Sal", "start", "7.00", 0))
    first = await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8, exclude=("Sal",))
    ids = [uuid.UUID(each["id"]) for each in (first, second)]
    before = await read(*ids, stocks=ids)
    await late_at_book(client, as_admin, db_session, items, second, "Sal")
    after = await read(*ids, stocks=ids)

    assert (set(before.cycles), set(before.stocks)) == (set(), {ids[0]})
    assert (set(after.cycles), set(after.stocks)) == ({ids[1]}, set(ids))


async def test_an_item_that_changed_its_unit_in_the_cycle(client, as_admin, db_session, count_ctx, add_movement, items, read):
    """Case 16: one line, by the new id."""
    beef = items["Carne"]
    await _line(add_movement, beef, "initial_balance", 10000, "500.00", "0.05", 0)
    await _close(client, as_admin, db_session, 1)
    await _line(add_movement, beef, "waste", -2000, "-100.00", "0.05", 3)
    replaced = await replace(db_session, count_ctx, beef, "un", 8000, 40, handlers=[public.stock_count_replacement])
    await _line(add_movement, await _new(db_session, replaced), "count_consumption", -15, "-150.00", 10, 5)
    final = uuid.UUID((await _close(client, as_admin, db_session, 8))["id"])

    [item] = [each for each in (await read(final)).cycles[final].items if each.opening or each.closing]

    assert (item.item_id, item.opening, item.losses, item.closing, item.cmv) == (replaced.new.id, 500, 100, 250, 250)


async def test_the_counts_of_another_company_are_absent(db_session, admin_b, company_b, write, close):
    """Case 17."""
    await write(("Carne", "start", "100.00", 0))
    first, second = await close(1), await close(8)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    found = await public.get_cmv_reading(db_session, other, cycles=(second,), stocks=(first, second))

    assert (dict(found.cycles), dict(found.stocks)) == ({}, {})


async def test_the_queries_do_not_grow_with_the_cycles(monkeypatch, client, as_admin, db_session, write, items, read):
    """Case 18: with the sales on, none with a lock."""
    switch_sales(monkeypatch, True)
    await write(("Carne", "start", "2000.00", 0))
    closings = []

    async def one_more(n: int) -> None:
        closing = await close_at(client, as_admin, db_session, items, n)
        await confirm_sales_day(client, as_admin, closing, n)
        closings.append(uuid.UUID(closing["id"]))

    async def cost() -> list[str]:
        with recorded_statements() as statements:
            found = await read(*closings, stocks=closings)
        assert len(found.cycles) == len(closings) - 1
        return statements

    await one_more(1)
    await one_more(3)
    few = await cost()
    for n in (5, 7, 9, 11):
        await one_more(n)
    many = await cost()

    assert len(many) == len(few)
    assert not any("FOR UPDATE" in statement or "FOR SHARE" in statement for statement in many)
