"""The readings of the sales for the stock count (Sales 20 §10, cases 16 to 33)."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.sales.database.model import SalePostingLine
from src.modules.sales.public import (
    DayItem,
    SalesGap,
    SalesWindow,
    get_expected_consumption,
    get_sales_period,
)

pytestmark = pytest.mark.anyio

MONDAY = date(2026, 11, 9)
WEEK = SalesWindow(MONDAY, MONDAY + timedelta(days=6))


def day(number: int) -> date:
    """0 = Monday ... 6 = Sunday of the week."""
    return MONDAY + timedelta(days=number)


@pytest.fixture
def add_posting(db_session, make_posting):
    """A posting of days [start, end] with its expected lines: {item: (quantity, value)}."""

    async def factory(start: int, end: int, lines: dict | None = None, *, revenue: str | None = None, company=None, **columns):
        if revenue is not None:
            columns |= {"total_revenue": Decimal(revenue), "covered_revenue": Decimal(revenue)}
        posting = await make_posting(company, period_start=day(start), period_end=day(end), **columns)
        for item, (quantity, value) in (lines or {}).items():
            db_session.add(
                SalePostingLine(
                    company_id=posting.company_id,
                    posting_id=posting.id,
                    item_id=item.id,
                    item_name=item.name,
                    requested=Decimal(quantity),
                    total_value=Decimal(value),
                )
            )
        await db_session.flush()
        return posting

    return factory


@pytest.fixture
async def tomato(make_item):
    return await make_item(name="Tomate")


async def _expected(db_session, ctx, item, window=WEEK):
    return (await get_expected_consumption(db_session, ctx, {item.id: window}))[item.id]


async def test_a_week_in_one_posting(db_session, ctx, tomato, add_posting):
    """Case 16."""
    await add_posting(0, 6, {tomato: ("5600", "44.80")})

    expected = await _expected(db_session, ctx, tomato)

    assert (expected.quantity, expected.gaps, expected.missing_days, expected.overlapping) == (Decimal(5600), (), (), False)


async def test_a_week_in_seven_postings(db_session, ctx, tomato, add_posting):
    """Case 17."""
    for number in range(7):
        await add_posting(number, number, {tomato: ("800", "6.40")})

    assert (await _expected(db_session, ctx, tomato)).quantity == Decimal(5600)


async def test_a_missing_day(db_session, ctx, tomato, add_posting):
    """Case 18."""
    await add_posting(0, 2, {tomato: ("2400", "19.20")})
    await add_posting(4, 6, {tomato: ("2400", "19.20")})

    expected = await _expected(db_session, ctx, tomato)

    assert (expected.quantity, expected.gaps, expected.missing_days) == (None, (SalesGap.MISSING_DAYS,), (day(3),))


@pytest.mark.parametrize(("start", "end"), [(-1, 0), (6, 7)])
async def test_a_posting_that_crosses_an_edge(db_session, ctx, tomato, add_posting, start, end):
    """Case 19: the whole week is covered, but one posting leaves it."""
    await add_posting(0, 6, {tomato: ("5600", "44.80")})
    await add_posting(start, end, {tomato: ("100", "0.80")})

    expected = await _expected(db_session, ctx, tomato)

    assert (expected.quantity, expected.gaps) == (None, (SalesGap.CROSSING_POSTING,))


async def test_both_gaps_in_the_enum_order(db_session, ctx, tomato, add_posting):
    """Case 20."""
    await add_posting(-2, 0)
    await add_posting(2, 6)

    expected = await _expected(db_session, ctx, tomato)

    assert expected.gaps == (SalesGap.CROSSING_POSTING, SalesGap.MISSING_DAYS)
    assert expected.missing_days == (day(0), day(1))


async def test_overlapping_postings_add_up(db_session, ctx, tomato, add_posting):
    """Case 21."""
    await add_posting(0, 6, {tomato: ("5600", "44.80")})
    await add_posting(6, 6, {tomato: ("400", "3.20")})

    expected = await _expected(db_session, ctx, tomato)

    assert (expected.quantity, expected.gaps, expected.overlapping) == (Decimal(6000), (), True)


async def test_an_empty_window(db_session, ctx, tomato, add_posting):
    """Case 22."""
    await add_posting(0, 6, {tomato: ("5600", "44.80")})

    expected = await _expected(db_session, ctx, tomato, SalesWindow(day(1), day(0)))

    assert (expected.quantity, expected.gaps) == (None, (SalesGap.EMPTY_WINDOW,))


async def test_an_item_nobody_sold(db_session, ctx, tomato, add_posting):
    """Case 23."""
    await add_posting(0, 6)

    assert (await _expected(db_session, ctx, tomato)).quantity == Decimal(0)


async def test_each_item_has_its_window(db_session, ctx, tomato, make_item, add_posting):
    """Case 24."""
    rice = await make_item(name="Arroz")
    await add_posting(0, 2, {tomato: ("300", "2.40"), rice: ("30", "0.30")})
    await add_posting(3, 6, {tomato: ("400", "3.20"), rice: ("40", "0.40")})

    result = await get_expected_consumption(db_session, ctx, {tomato.id: WEEK, rice.id: SalesWindow(day(3), day(6))})

    assert (result[tomato.id].quantity, result[rice.id].quantity) == (Decimal(700), Decimal(40))


async def test_a_cancelled_posting_is_out(db_session, ctx, tomato, add_posting, admin_a):
    """Case 25."""
    from datetime import UTC, datetime

    await add_posting(
        0, 6, {tomato: ("5600", "44.80")}, status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id,
        reversed_by_name="Admin A", reversal_reason="Arquivo errado",
    )  # fmt: skip

    assert (await _expected(db_session, ctx, tomato)).gaps == (SalesGap.MISSING_DAYS,)


async def test_another_company_is_not_read(db_session, ctx, tomato, add_posting, company_b, admin_b):
    """Case 26."""
    await add_posting(0, 6, {tomato: ("9999", "9.99")}, company=company_b, created_by=admin_b[0].id)

    assert (await _expected(db_session, ctx, tomato)).gaps == (SalesGap.MISSING_DAYS,)
    assert (await get_sales_period(db_session, ctx, WEEK)).missing_days == tuple(day(n) for n in range(7))


async def test_two_queries_whatever_the_items(db_session, db_engine, ctx, make_item, add_posting):
    """Case 27."""
    items = [await make_item(name=f"Insumo {n}") for n in range(30)]
    await add_posting(0, 2, {item: ("10", "0.10") for item in items})
    await add_posting(3, 6, {item: ("10", "0.10") for item in items})
    windows = [WEEK, SalesWindow(day(0), day(2)), SalesWindow(day(3), day(6))]
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        result = await get_expected_consumption(db_session, ctx, {item.id: windows[n % 3] for n, item in enumerate(items)})
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert len(statements) == 2
    assert {result[item.id].quantity for item in items} == {Decimal(20), Decimal(10)}


async def test_days_with_their_own_posting(db_session, ctx, tomato, add_posting):
    """Case 28."""
    for number in range(7):
        await add_posting(number, number, {tomato: (str(100 + number), "1.00")}, revenue="50.00")

    period = await get_sales_period(db_session, ctx, WEEK)

    assert [d.single_day for d in period.days] == [True] * 7
    assert period.days[2].items == (DayItem(item_id=tomato.id, quantity=Decimal(102), value=Decimal("1.00")),)
    assert period.days[2].revenue == Decimal("50.00")
    assert (period.revenue, period.gaps, period.overlapping) == (Decimal("350.00"), (), False)


async def test_a_week_in_one_posting_has_no_days(db_session, ctx, tomato, add_posting):
    """Case 29."""
    await add_posting(0, 6, {tomato: ("5600", "44.80")}, revenue="700.00")

    period = await get_sales_period(db_session, ctx, WEEK)

    assert {(d.covered, d.single_day, d.items, d.revenue) for d in period.days} == {(True, False, (), None)}
    assert period.revenue == Decimal("700.00")


async def test_a_longer_posting_hides_the_day(db_session, ctx, tomato, add_posting):
    """Case 30."""
    for number in range(7):
        await add_posting(number, number, {tomato: ("100", "1.00")})
    await add_posting(1, 3, {tomato: ("100", "1.00")})

    period = await get_sales_period(db_session, ctx, WEEK)

    assert [d.single_day for d in period.days] == [True, False, False, False, True, True, True]
    assert period.overlapping is True


async def test_a_posting_without_values(db_session, ctx, tomato, add_posting):
    """Case 31."""
    for number in range(7):
        await add_posting(number, number, {tomato: ("100", "1.00")}, revenue="50.00" if number else None)

    period = await get_sales_period(db_session, ctx, WEEK)

    assert period.revenue is None
    assert (period.days[0].single_day, period.days[0].revenue, period.days[1].revenue) == (True, None, Decimal("50.00"))


async def test_revenue_needs_every_day_whole(db_session, ctx, add_posting):
    """Case 32."""
    await add_posting(0, 5, revenue="600.00")
    missing = await get_sales_period(db_session, ctx, WEEK)
    await add_posting(6, 7, revenue="200.00")
    crossing = await get_sales_period(db_session, ctx, WEEK)

    assert (missing.revenue, missing.gaps, missing.missing_days) == (None, (SalesGap.MISSING_DAYS,), (day(6),))
    assert (crossing.revenue, crossing.gaps) == (None, (SalesGap.CROSSING_POSTING, SalesGap.MISSING_DAYS))


async def test_windows_out_of_the_limits(db_session, ctx):
    """Case 33."""
    with pytest.raises(ValueError):
        await get_sales_period(db_session, ctx, SalesWindow(MONDAY, MONDAY + timedelta(days=366)))
    with pytest.raises(ValueError):
        await get_sales_period(db_session, ctx, SalesWindow(day(1), day(0)))
    assert len((await get_sales_period(db_session, ctx, SalesWindow(MONDAY, MONDAY + timedelta(days=365)))).days) == 366
