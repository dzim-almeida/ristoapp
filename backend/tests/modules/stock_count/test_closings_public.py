"""The complete counts as the dashboard reads them: which exist, what each one required and the days of
sales of a cycle (Stock-Count 73 §10). The closings are real, with the cut moved; see `cycle_world.py`."""

import uuid
from datetime import timedelta

import pytest
from sqlalchemy import update

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.stock_count import public
from src.modules.stock_count.database.model import StockCountExecutionGroup
from tests.item_replacement import recorded_statements, replace
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.stock_count.conftest import cancelled
from tests.modules.stock_count.cycle_world import (
    at,
    close_at,
    confirm_sales_day,
    day,
    late_at_book,
    move_cut,
    partial_at,
    put,
    switch_sales,
)
from tests.modules.stock_count.test_reversal_api import reverse

pytestmark = pytest.mark.anyio


@pytest.fixture
async def items(make_item, make_item_group):
    """Two items of the group of the tests and one of the system group."""
    system = await make_item_group(name="Preparos", is_system=True)
    return {
        "Carne": await make_item(name="Carne"),
        "Sal": await make_item(name="Sal"),
        "Molho": await make_item(name="Molho", kind="semi_prepared", group=system),
    }


@pytest.fixture
async def stocked(items, add_movement):
    for item in items.values():
        await put(add_movement, item, "initial_balance", "100.00", 0, cost="0.01")
    return items


@pytest.fixture
def close(client, as_admin, db_session, stocked):
    async def factory(n: int, *, exclude=()) -> dict:
        return await close_at(client, as_admin, db_session, stocked, n, exclude=exclude)

    return factory


def ids(*closings: dict) -> list[uuid.UUID]:
    return [uuid.UUID(closing["id"]) for closing in closings]


async def test_the_complete_counts_by_cut(client, as_admin, db_session, count_ctx, stocked, close):
    """Case 01: a partial count between them is out."""
    first = await close(1)
    await partial_at(client, as_admin, db_session, stocked["Carne"], 4)
    second = await close(8)

    found = await public.get_closings(db_session, count_ctx)

    assert [(c.execution_id, c.code, c.day) for c in found] == [
        (uuid.UUID(first["id"]), first["code"], day(1)), (uuid.UUID(second["id"]), second["code"], day(8)),
    ]  # fmt: skip
    assert [c.cut_at for c in found] == [at(1, 22), at(8, 22)]
    assert [(c.complete, c.missing_items, c.last_sales_day) for c in found] == [(True, 0, None)] * 2


async def test_items_without_a_measurement(client, as_admin, db_session, count_ctx, stocked, close):
    """Cases 02 and 03."""
    closing = await close(1, exclude=("Carne", "Sal"))
    [before] = await public.get_closings(db_session, count_ctx)
    await late_at_book(client, as_admin, db_session, stocked, closing, "Carne", "Sal")
    [after] = await public.get_closings(db_session, count_ctx)

    assert (before.complete, before.missing_items) == (False, 2)
    assert (after.complete, after.missing_items) == (True, 0)


async def test_a_reversed_closing_stays_incomplete(client, admin_password, db_session, count_ctx, close):  # noqa: F811
    """Case 04 (D1)."""
    closing = await close(1)
    assert (await reverse(client, admin_password["headers"], closing)).status_code == 200

    [found] = await public.get_closings(db_session, count_ctx)

    assert (found.complete, found.missing_items) == (False, 3)


async def test_the_operational_day_and_the_sales_day(client, as_admin, db_session, count_ctx, monkeypatch, close):
    """Case 05: a cut at 2 a.m. is of the day before."""
    switch_sales(monkeypatch, True)  # the count answers its day of sales only with the comparison on
    closing = await close(5)
    await confirm_sales_day(client, as_admin, closing)
    await move_cut(db_session, closing, 5, 2)

    [found] = await public.get_closings(db_session, count_ctx)

    assert found.day == day(4)
    assert found.last_sales_day is not None


async def test_open_and_cancelled_closings_are_out(db_session, count_ctx, admin_a, make_execution):
    """Case 06."""
    await make_execution(kind="closing")
    await make_execution(kind="closing", **cancelled(admin_a))

    assert await public.get_closings(db_session, count_ctx) == []


async def test_a_missing_item_that_changed_its_unit_counts_once(db_session, count_ctx, stocked, close):
    """Case 07."""
    await close(1, exclude=("Carne",))
    await replace(db_session, count_ctx, stocked["Carne"], "un", 1000, 5, handlers=[])

    [found] = await public.get_closings(db_session, count_ctx)

    assert (found.complete, found.missing_items) == (False, 1)


async def test_the_group_each_count_recorded(db_session, count_ctx, stocked, group_a, make_item_group, close):
    """Cases 08 and 09: an item that changes its group keeps the one of the older count."""
    first = await close(1)
    drinks = await make_item_group(name="Bebidas")
    stocked["Sal"].group_id = drinks.id
    await db_session.flush()
    second = await close(8)

    found = await public.get_closing_items(db_session, count_ctx, ids(first, second))

    old, new = (found[each] for each in ids(first, second))
    beef, salt = stocked["Carne"].id, stocked["Sal"].id
    assert set(old) == set(new) == {item.id for item in stocked.values()}
    assert (old[beef], new[beef]) == (public.RecordedGroup(group_a.id, group_a.name),) * 2
    assert (old[salt].id, new[salt]) == (group_a.id, public.RecordedGroup(drinks.id, "Bebidas"))


async def test_the_old_name_of_the_system_group(db_session, count_ctx, stocked, close):
    """Case 10: the same id, with the name of that time."""
    closing = await close(1)
    system_id = stocked["Molho"].group_id
    await db_session.execute(
        update(StockCountExecutionGroup)
        .where(StockCountExecutionGroup.inventory_group_id == system_id)
        .values(group_name="Produção")
    )

    [found] = (await public.get_closing_items(db_session, count_ctx, ids(closing))).values()

    assert found[stocked["Molho"].id] == public.RecordedGroup(system_id, "Produção")


async def test_a_count_divided_by_the_old_count_groups(db_session, count_ctx, stocked, make_group, close):
    """Case 11: without an item group recorded."""
    closing = await close(1)
    old_group = await make_group(name="Câmara fria")
    await db_session.execute(
        update(StockCountExecutionGroup)
        .where(StockCountExecutionGroup.execution_id == uuid.UUID(closing["id"]), StockCountExecutionGroup.group_name != "Preparos")
        .values(inventory_group_id=None, group_id=old_group.id)
    )

    [found] = (await public.get_closing_items(db_session, count_ctx, ids(closing))).values()

    assert found[stocked["Carne"].id] is None
    assert found[stocked["Molho"].id].name == "Preparos"


async def test_an_item_that_changed_its_unit_comes_by_the_new_id(db_session, count_ctx, stocked, group_a, close):
    """Case 12."""
    closing = await close(1)
    replaced = await replace(db_session, count_ctx, stocked["Carne"], "un", 1000, 5, handlers=[])

    [found] = (await public.get_closing_items(db_session, count_ctx, ids(closing))).values()

    assert found[replaced.new.id].id == group_a.id
    assert stocked["Carne"].id not in found


def closing_ref(n: int, sales_day: int | None) -> public.ClosingRef:
    return public.ClosingRef(
        execution_id=uuid.uuid4(), code="CT-0001", cut_at=at(n), day=day(n), complete=True, missing_items=0,
        last_sales_day=None if sales_day is None else day(sales_day),
    )  # fmt: skip


async def test_the_days_of_sales_of_a_cycle():
    """Case 13 (sales decision 206)."""
    window = public.sales_window(closing_ref(1, 1), closing_ref(8, 7))

    assert (window.start, window.end) == (day(2), day(7))
    assert public.sales_window(closing_ref(1, None), closing_ref(8, 7)) is None
    assert public.sales_window(closing_ref(1, 1), closing_ref(8, None)) is None


async def test_the_days_of_sales_of_the_open_cycle():
    """Case 14: up to a day before the start there is no day."""
    window = public.open_sales_window(closing_ref(1, 1), day(5))

    assert (window.start, window.end) == (day(2), day(5))
    assert public.open_sales_window(closing_ref(1, 1), day(1)).end < day(2)
    assert public.open_sales_window(closing_ref(1, None), day(5)) is None


async def test_another_company_reads_nothing(db_session, count_ctx, admin_b, company_b, close):
    """Case 15."""
    closing = await close(1)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert len(await public.get_closings(db_session, count_ctx)) == 1
    assert await public.get_closings(db_session, other) == []
    assert await public.get_closing_items(db_session, other, ids(closing)) == {}
    assert await public.get_closing_items(db_session, count_ctx, [uuid.uuid4()]) == {}


async def test_the_queries_do_not_grow(db_session, count_ctx, admin_a, make_execution, close):
    """Case 16: more counts, the same queries, and none with a lock; no id, no query."""
    await close(1, exclude=("Carne",))

    async def cost() -> list[str]:
        with recorded_statements() as statements:
            refs = await public.get_closings(db_session, count_ctx)
            await public.get_closing_items(db_session, count_ctx, [ref.execution_id for ref in refs])
        return statements

    few = await cost()
    for n in range(2, 8):
        await make_execution(
            kind="closing", status="completed", submitted_at=at(n), cut_at=at(n), validated_at=at(n),
            validated_by=admin_a[0].id, validated_by_name="Admin A",
        )  # fmt: skip
    many = await cost()

    assert len(many) == len(few) == 5
    assert not any("FOR UPDATE" in statement or "FOR SHARE" in statement for statement in many)
    with recorded_statements() as none:
        assert await public.get_closing_items(db_session, count_ctx, []) == {}
    assert none == []


async def test_the_switch_of_the_sales(monkeypatch):
    """Case 17."""
    switch_sales(monkeypatch, True)
    assert public.sales_comparison_on() is True
    switch_sales(monkeypatch, False)
    assert public.sales_comparison_on() is False


async def test_the_day_is_the_one_of_the_count():
    assert public.operational_day(at(5, 3)) == day(5) - timedelta(days=1)
