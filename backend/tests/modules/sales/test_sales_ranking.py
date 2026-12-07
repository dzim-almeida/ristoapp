"""The ranking of the menu and the sales status read by the dashboard (Sales 22 §10, cases 01 to 17 and 26)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.sales import public as sales
from src.modules.sales.database.model import SalePostingProduct
from src.modules.sales.services import status as status_service

pytestmark = pytest.mark.anyio

D0 = date(2026, 11, 2)  # a Monday
WEEK = sales.SalesWindow(start=D0, end=D0 + timedelta(days=6))


def d(n: int) -> date:
    return D0 + timedelta(days=n)


@pytest.fixture
async def dishes(make_recipe):
    pizza = await make_recipe("Pizza")
    acai = await make_recipe("Açaí")
    burger = await make_recipe("Burger")
    return {"pizza": pizza, "acai": acai, "burger": burger}


@pytest.fixture
async def soda(make_item):
    return await make_item(name="Refrigerante", base_unit="un", unit="un", is_resale=True)


@pytest.fixture
def sold(db_session, make_posting):
    """A posting of [start, end] with its products: (target, quantity, revenue[, name])."""

    async def factory(start: date, end: date, products, *, company=None, confirmed_at=None, **columns):
        posting = await make_posting(
            company, period_start=start, period_end=end, confirmed_at=confirmed_at or datetime.now(UTC), **columns
        )
        for position, (target, quantity, revenue, *name) in enumerate(products, start=1):
            kind = "ignore" if target is None else "resale_item" if getattr(target, "is_resale", False) else "recipe"
            db_session.add(
                SalePostingProduct(
                    company_id=posting.company_id, posting_id=posting.id, position=position,
                    product_name=name[0] if name else getattr(target, "name", "Ignorado"), quantity=Decimal(quantity),
                    revenue=Decimal(revenue) if revenue is not None else None, target_kind=kind,
                    recipe_id=target.id if kind == "recipe" else None, item_id=target.id if kind == "resale_item" else None,
                    recipe_name=(name[0] if name else target.name) if kind == "recipe" else None,
                )  # fmt: skip
            )
        await db_session.flush()
        return posting

    return factory


async def ranking(db_session, ctx, window=WEEK, **kwargs):
    return await sales.get_menu_ranking(db_session, ctx, window, **kwargs)


def rows(result) -> list[tuple]:
    return [(group.kind, group.name, group.quantity, group.revenue) for group in result.groups]


async def test_the_same_dish_adds_up(db_session, ctx, dishes, sold):
    """Case 01."""
    await sold(d(0), d(2), [(dishes["pizza"], "3", "90.00")])
    await sold(d(3), d(6), [(dishes["pizza"], "2", "60.00")])

    result = await ranking(db_session, ctx)

    assert rows(result) == [(sales.MenuKind.RECIPE, "Pizza", Decimal("5.000"), Decimal("150.00"))]
    assert (result.counted_postings, result.left_out_postings, result.window) == (2, 0, WEEK)


@pytest.mark.parametrize(("start", "end"), [(-1, 2), (4, 8)])
async def test_a_posting_crossing_an_edge_is_left_out(db_session, ctx, dishes, sold, start, end):
    """Case 02."""
    await sold(d(start), d(end), [(dishes["pizza"], "3", "90.00")])

    result = await ranking(db_session, ctx)

    assert (result.groups, result.counted_postings, result.left_out_postings) == ((), 0, 1)


async def test_a_reversed_posting_does_not_count(db_session, ctx, dishes, sold, admin_a):
    """Case 03."""
    await sold(
        d(0), d(6), [(dishes["pizza"], "3", "90.00")], status="reversed", reversed_at=datetime.now(UTC),
        reversed_by=admin_a[0].id, reversal_reason="Lançamento duplicado",
    )  # fmt: skip

    result = await ranking(db_session, ctx)

    assert (result.groups, result.counted_postings) == ((), 0)


async def test_ignored_out_recipes_and_resale_in(db_session, ctx, dishes, soda, sold):
    """Case 04."""
    await sold(d(0), d(6), [(dishes["pizza"], "3", "90.00"), (None, "9", "9.00"), (soda, "4", "20.00")])

    result = await ranking(db_session, ctx)

    assert [(group.kind, group.target_id) for group in result.groups] == [
        (sales.MenuKind.RESALE, soda.id), (sales.MenuKind.RECIPE, dishes["pizza"].id),
    ]  # fmt: skip


async def test_two_file_products_of_one_recipe_are_one_group(db_session, ctx, dishes, sold):
    """Case 05."""
    await sold(d(0), d(6), [(dishes["pizza"], "3", "90.00", "Pizza G"), (dishes["pizza"], "2", "40.00", "Pizza P")])

    [group] = (await ranking(db_session, ctx)).groups

    assert (group.quantity, group.revenue) == (Decimal("5.000"), Decimal("130.00"))


async def test_the_order(db_session, ctx, dishes, sold):
    """Case 06: quantity desc, then name without accents, then id."""
    await sold(d(0), d(6), [(dishes["burger"], "2", "40.00"), (dishes["acai"], "2", "30.00"), (dishes["pizza"], "5", "90.00")])

    assert [group.name for group in (await ranking(db_session, ctx)).groups] == ["Pizza", "Açaí", "Burger"]


async def test_a_quantity_of_zero_is_left_out(db_session, ctx, dishes, sold):
    """Case 07: a product of 2 and its reversal-like correction are not possible (quantity > 0), so
    a group adds up above zero; a dish not sold has no group."""
    await sold(d(0), d(6), [(dishes["pizza"], "1", "30.00")])

    result = await ranking(db_session, ctx)

    assert all(group.quantity > 0 for group in result.groups)
    assert dishes["burger"].id not in {group.target_id for group in result.groups}


async def test_the_category_filter(db_session, ctx, dishes, soda, sold):
    """Case 08."""
    await sold(d(0), d(6), [(dishes["pizza"], "3", "90.00"), (dishes["acai"], "2", "30.00"), (dishes["burger"], "1", "20.00"), (soda, "4", "20.00")])
    two = [dishes["pizza"].id, dishes["acai"].id]

    with_resale = await ranking(db_session, ctx, recipe_ids=two)
    without_resale = await ranking(db_session, ctx, recipe_ids=two, include_resale=False)
    resale_only = await ranking(db_session, ctx, recipe_ids=[])
    recipes_only = await ranking(db_session, ctx, include_resale=False)

    assert {g.name for g in with_resale.groups} == {"Pizza", "Açaí", "Refrigerante"}
    assert {g.name for g in without_resale.groups} == {"Pizza", "Açaí"}
    assert {g.name for g in resale_only.groups} == {"Refrigerante"}
    assert {g.name for g in recipes_only.groups} == {"Pizza", "Açaí", "Burger"}


async def test_revenue_without_value(db_session, ctx, dishes, sold):
    """Case 09."""
    await sold(d(0), d(2), [(dishes["pizza"], "3", "90.00"), (dishes["acai"], "1", "10.00")])
    await sold(d(3), d(6), [(dishes["pizza"], "2", None)])

    groups = {group.name: group.revenue for group in (await ranking(db_session, ctx)).groups}

    assert groups == {"Pizza": None, "Açaí": Decimal("10.00")}


async def test_the_name_of_the_most_recent_posting(db_session, ctx, dishes, sold):
    """Case 10."""
    now = datetime.now(UTC)
    await sold(d(3), d(6), [(dishes["pizza"], "2", "60.00", "Pizza Nova")], confirmed_at=now)
    await sold(d(0), d(2), [(dishes["pizza"], "3", "90.00", "Pizza Antiga")], confirmed_at=now - timedelta(days=3))

    [group] = (await ranking(db_session, ctx)).groups

    assert group.name == "Pizza Nova"


@pytest.mark.parametrize("window", [sales.SalesWindow(d(3), d(1)), sales.SalesWindow(d(0), d(366))])
async def test_an_invalid_window(db_session, ctx, window):
    """Case 11."""
    with pytest.raises(ValueError):
        await ranking(db_session, ctx, window)


async def test_without_any_posting(db_session, ctx):
    """Case 12."""
    result = await ranking(db_session, ctx)

    assert (result.groups, result.counted_postings, result.left_out_postings) == ((), 0, 0)


async def test_overlapping_postings_add_up(db_session, ctx, dishes, sold):
    """Case 13."""
    await sold(d(0), d(4), [(dishes["pizza"], "3", "90.00")])
    await sold(d(2), d(6), [(dishes["pizza"], "1", "30.00")])

    [group] = (await ranking(db_session, ctx)).groups

    assert group.quantity == Decimal("4.000")


async def test_another_company_is_apart(db_session, ctx, sold, make_recipe, company_b):
    """Case 14."""
    other = await make_recipe("Pizza B", company=company_b)
    await sold(d(0), d(6), [(other, "3", "90.00")], company=company_b)

    assert (await ranking(db_session, ctx)).groups == ()


async def test_two_statements(db_session, db_engine, ctx, dishes, soda, sold):
    """Case 15."""
    for n in range(3):
        await sold(d(n), d(n), [(dishes["pizza"], "1", "30.00"), (dishes["acai"], "1", "10.00"), (soda, "2", "8.00")])
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await ranking(db_session, ctx)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert len(statements) == 2


async def test_the_status_through_the_contract(db_session, ctx, sold, dishes, admin_a):
    """Case 16."""
    assert (await sales.get_sales_status(db_session, ctx)).posted_until is None
    posting = await sold(d(0), d(6), [(dishes["pizza"], "1", "30.00")])
    assert (await sales.get_sales_status(db_session, ctx)).posted_until == d(6)
    posting.status, posting.reversed_at, posting.reversed_by, posting.reversal_reason = (
        "reversed", datetime.now(UTC), admin_a[0].id, "Lançamento duplicado",
    )  # fmt: skip
    await db_session.flush()

    assert (await sales.get_sales_status(db_session, ctx)).posted_until is None


@pytest.mark.parametrize(("behind", "overdue"), [(9, False), (10, True)])
async def test_overdue_by_the_rhythm(db_session, ctx, sold, dishes, monkeypatch, behind, overdue):
    """Case 17: weekly rhythm (the default)."""
    await sold(d(0), d(6), [(dishes["pizza"], "1", "30.00")])
    monkeypatch.setattr(status_service, "today_utc", lambda: d(6) + timedelta(days=behind))

    data = await sales.get_sales_status(db_session, ctx)

    assert (data.rhythm, data.overdue) == (sales.Rhythm.WEEKLY, overdue)


async def test_the_ranking_follows_the_window_of_a_cycle(db_session, ctx, dishes, sold):
    """Case 26 (decision 86): the window of cuts on a Monday at 10:00 is Tuesday to Monday; a posting of Monday
    to Sunday starts before it and is left out."""
    from datetime import time
    from zoneinfo import ZoneInfo

    from src.modules.stock_count.public import CycleEndOut, sales_window_of
    from src.modules.stock_count.schemas.common import CodeRefOut

    def cut(day: date) -> CycleEndOut:
        moment = datetime.combine(day, time(10), tzinfo=ZoneInfo("America/Sao_Paulo"))
        return CycleEndOut(execution=CodeRefOut(id=uuid.uuid4(), code="CT-0001"), cut_at=moment.astimezone(UTC), day=day)

    window = sales_window_of(cut(d(0)), cut(d(7)))
    assert (window.start, window.end) == (d(1), d(7))
    await sold(d(1), d(7), [(dishes["pizza"], "4", "120.00")])  # Tuesday to Monday: whole inside
    await sold(d(0), d(6), [(dishes["burger"], "9", "270.00")])  # Monday to Sunday: crosses the left edge

    result = await ranking(db_session, ctx, window)

    assert rows(result) == [(sales.MenuKind.RECIPE, "Pizza", Decimal("4.000"), Decimal("120.00"))]
    assert (result.counted_postings, result.left_out_postings) == (1, 1)
