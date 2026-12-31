"""What the sales say about windows of days, read by the stock count (Sales 28 §10; decisions 212, 216,
218, 219, 221 and 226). The week of 9 to 15/11/2026; no case compares with today."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.sales.database.model import SaleClosedDay, SaleOverlapConfirmation, SalePostingLine
from src.modules.sales.public import ItemSales, SalesGap, SalesWindow, get_sales_summaries

pytestmark = pytest.mark.anyio

MONDAY = date(2026, 11, 9)


def day(number: int) -> date:
    """0 = Monday ... 6 = Sunday of the week."""
    return MONDAY + timedelta(days=number)


def window(start: int, end: int) -> SalesWindow:
    return SalesWindow(day(start), day(end))


WEEK = window(0, 6)


@pytest.fixture
def add_posting(db_session, make_posting):
    """A posting of days [start, end] with its expected lines: {item: (quantity, value)}."""

    async def factory(
        start: int, end: int, lines: dict | None = None, *, revenue: str | None = None, covered: str | None = None,
        company=None, **columns,
    ):  # fmt: skip
        if revenue is not None:
            columns |= {"total_revenue": Decimal(revenue), "covered_revenue": Decimal(covered or revenue)}
        posting = await make_posting(company, period_start=day(start), period_end=day(end), **columns)
        for item, (quantity, value) in (lines or {}).items():
            db_session.add(
                SalePostingLine(
                    company_id=posting.company_id, posting_id=posting.id, item_id=item.id, item_name=item.name,
                    requested=Decimal(quantity), total_value=Decimal(value),
                )  # fmt: skip
            )
        await db_session.flush()
        return posting

    return factory


@pytest.fixture
def close_day(db_session, company_a, admin_a):
    async def factory(number: int, *, company=None, created_by=None, removed: bool = False):
        columns = {}
        if removed:
            columns = {"removed_at": datetime.now(UTC), "removed_by": admin_a[0].id, "removed_by_name": "Admin A"}
        db_session.add(
            SaleClosedDay(
                company_id=(company or company_a).id, created_by=created_by or admin_a[0].id,
                created_by_name="Admin A", day=day(number), **columns,
            )  # fmt: skip
        )
        await db_session.flush()

    return factory


@pytest.fixture
def declare(db_session, admin_a):
    async def factory(first, second, *, created_by=None):
        a, b = sorted([first.id, second.id])
        db_session.add(
            SaleOverlapConfirmation(
                company_id=first.company_id, created_by=created_by or admin_a[0].id, created_by_name="Admin A",
                posting_a_id=a, posting_b_id=b,
            )  # fmt: skip
        )
        await db_session.flush()

    return factory


@pytest.fixture
async def tomato(make_item):
    return await make_item(name="Tomate")


@pytest.fixture
def read(db_session, ctx):
    async def summary(of: SalesWindow = WEEK, **kwargs):
        return (await get_sales_summaries(db_session, ctx, {"one": of}, **kwargs))["one"]

    return summary


@pytest.fixture
def statements(db_engine):
    """Count the SQL commands issued while the fixture is listening."""
    seen: list[int] = []

    def count(*args):
        seen.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    yield seen
    event.remove(db_engine.sync_engine, "before_cursor_execute", count)


def refs(postings) -> list:
    return [(ref.id, ref.code, ref.period_start, ref.period_end) for ref in postings]


def ref(posting) -> tuple:
    return (posting.id, posting.code, posting.period_start, posting.period_end)


async def test_a_week_in_one_posting(read, tomato, add_posting):
    """Case 01."""
    await add_posting(0, 6, {tomato: ("5600", "44.80")}, revenue="700.00")

    summary = await read()

    assert (summary.window, summary.gaps, summary.missing, summary.crossing, summary.overlaps) == (WEEK, (), (), (), ())
    assert summary.items == {tomato.id: ItemSales(quantity=Decimal(5600), value=Decimal("44.80"))}
    assert (summary.revenue, summary.covered_revenue, summary.without_value) == (Decimal("700.00"), Decimal("700.00"), ())


async def test_a_week_in_seven_postings(read, tomato, add_posting):
    """Case 02."""
    for number in range(7):
        await add_posting(number, number, {tomato: ("800", "6.40")}, revenue="100.00", covered="90.00")

    summary = await read()

    assert summary.items[tomato.id] == ItemSales(Decimal(5600), Decimal("44.80"))
    assert (summary.revenue, summary.covered_revenue) == (Decimal("700.00"), Decimal("630.00"))


async def test_two_missing_days_apart(read, add_posting):
    """Case 03."""
    await add_posting(0, 1, revenue="100.00")
    await add_posting(3, 3, revenue="100.00")
    await add_posting(5, 6, revenue="100.00")

    summary = await read()

    assert summary.gaps == (SalesGap.MISSING_DAYS,)
    assert summary.missing == (window(2, 2), window(4, 4))
    assert (summary.items, summary.revenue, summary.covered_revenue) == (None, None, None)


async def test_missing_days_in_a_run(read, add_posting):
    """Case 04."""
    await add_posting(0, 1)
    await add_posting(5, 6)

    assert (await read()).missing == (window(2, 4),)


async def test_a_marked_day_is_covered(read, tomato, add_posting, close_day):
    """Case 05 (decision 212)."""
    await add_posting(0, 1, {tomato: ("200", "1.60")}, revenue="100.00")
    await add_posting(3, 6, {tomato: ("400", "3.20")}, revenue="200.00")
    await close_day(2)

    summary = await read()

    assert (summary.gaps, summary.missing) == ((), ())
    assert (summary.revenue, summary.items[tomato.id].quantity) == (Decimal("300.00"), Decimal(600))


async def test_a_week_of_marked_days_sold_nothing(read, close_day):
    """Case 06."""
    for number in range(7):
        await close_day(number)

    summary = await read()

    assert (summary.gaps, summary.revenue, summary.covered_revenue, summary.items) == ((), Decimal("0.00"), Decimal("0.00"), {})


async def test_an_undone_mark_covers_nothing(read, add_posting, close_day):
    """Case 07."""
    await add_posting(0, 5)
    await close_day(6, removed=True)

    summary = await read()

    assert (summary.gaps, summary.missing) == ((SalesGap.MISSING_DAYS,), (window(6, 6),))


async def test_a_posting_without_value_hides_only_the_revenue(read, tomato, add_posting):
    """Case 08 (decision 219)."""
    await add_posting(0, 2, {tomato: ("300", "2.40")}, revenue="100.00")
    blank = await add_posting(3, 6, {tomato: ("400", "3.20")})

    summary = await read()

    assert (summary.gaps, summary.revenue, summary.covered_revenue) == ((), None, None)
    assert refs(summary.without_value) == [ref(blank)]
    assert summary.items[tomato.id].quantity == Decimal(700)


@pytest.mark.parametrize(("start", "end"), [(-1, 0), (6, 7)], ids=["start", "end"])
async def test_a_posting_that_crosses_an_edge(read, add_posting, start, end):
    """Case 09."""
    await add_posting(1, 5)
    await add_posting(0, 0)
    await add_posting(6, 6)
    crossing = await add_posting(start, end)

    summary = await read()

    assert summary.gaps[0] == SalesGap.CROSSING_POSTING
    assert refs(summary.crossing) == [ref(crossing)]
    assert (summary.items, summary.revenue) == (None, None)


async def test_the_same_week_twice(read, tomato, add_posting):
    """Case 10 (decision 216)."""
    first = await add_posting(0, 6, {tomato: ("5600", "44.80")}, revenue="700.00")
    second = await add_posting(0, 6, {tomato: ("5600", "44.80")}, revenue="700.00")

    summary = await read()

    assert summary.gaps == (SalesGap.UNCONFIRMED_OVERLAP,)
    assert [refs(pair) for pair in summary.overlaps] == [[ref(first), ref(second)]]
    assert (summary.items, summary.revenue) == (None, None)


async def test_a_declared_pair_adds_up(read, tomato, add_posting, declare):
    """Case 11."""
    first = await add_posting(0, 6, {tomato: ("5600", "44.80")}, revenue="700.00")
    second = await add_posting(6, 6, {tomato: ("400", "3.20")}, revenue="50.00")
    await declare(first, second)

    summary = await read()

    assert (summary.gaps, summary.overlaps) == ((), ())
    assert (summary.items[tomato.id].quantity, summary.revenue) == (Decimal(6000), Decimal("750.00"))


async def test_an_overlap_outside_the_window_is_not_pending(db_session, ctx, add_posting):
    """Case 12: the two share only days before the week; the one that crosses into it still counts as a gap."""
    await add_posting(-2, 0)
    await add_posting(-3, -1)
    await add_posting(1, 6)

    result = await get_sales_summaries(db_session, ctx, {"week": WEEK, "before": window(-3, -1)})

    assert (result["week"].gaps, result["week"].overlaps) == ((SalesGap.CROSSING_POSTING, SalesGap.MISSING_DAYS), ())
    assert SalesGap.UNCONFIRMED_OVERLAP in result["before"].gaps


async def test_an_empty_window_and_a_long_one(read, add_posting):
    """Case 13 (D3): no upper limit."""
    await add_posting(0, 399, revenue="4000.00")

    empty = await read(window(1, 0))
    long = await read(window(0, 399))

    assert (empty.gaps, empty.missing, empty.crossing, empty.revenue, empty.items) == (
        (SalesGap.EMPTY_WINDOW,), (), (), None, None,
    )  # fmt: skip
    assert (long.gaps, long.revenue) == ((), Decimal("4000.00"))


async def test_every_reason_at_once_in_the_enum_order(read, add_posting):
    """Case 14 (D5)."""
    await add_posting(-1, 0)
    await add_posting(2, 4)
    await add_posting(3, 4)

    summary = await read()

    assert summary.gaps == (SalesGap.CROSSING_POSTING, SalesGap.MISSING_DAYS, SalesGap.UNCONFIRMED_OVERLAP)


async def test_an_ignored_product_lowers_only_the_covered_part(read, add_posting):
    """Case 15 (decision 221)."""
    await add_posting(0, 6, revenue="700.00", covered="630.00")

    summary = await read()

    assert (summary.gaps, summary.revenue, summary.covered_revenue) == ((), Decimal("700.00"), Decimal("630.00"))


async def test_an_item_nobody_sold_is_absent(read, tomato, add_posting):
    """Case 16."""
    await add_posting(0, 6)

    summary = await read()

    assert (summary.gaps, tomato.id in summary.items) == ((), False)


async def test_item_ids_limits_the_items(read, tomato, make_item, add_posting):
    """Case 17."""
    rice = await make_item(name="Arroz")
    await add_posting(0, 6, {tomato: ("300", "2.40"), rice: ("30", "0.30")})

    assert set((await read(item_ids=[rice.id])).items) == {rice.id}
    assert (await read(item_ids=())).items == {}


async def test_a_cancelled_posting_leaves_the_sum_and_the_pair(read, tomato, add_posting, admin_a):
    """Case 18."""
    await add_posting(0, 6, {tomato: ("5600", "44.80")}, revenue="700.00")
    await add_posting(
        0, 6, {tomato: ("5600", "44.80")}, revenue="700.00", status="reversed", reversed_at=datetime.now(UTC),
        reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado",
    )  # fmt: skip

    summary = await read()

    assert (summary.gaps, summary.overlaps, summary.revenue) == ((), (), Decimal("700.00"))
    assert summary.items[tomato.id].quantity == Decimal(5600)


async def test_another_company_is_not_read(read, tomato, add_posting, close_day, declare, company_b, admin_b):
    """Case 19."""
    first = await add_posting(0, 6, {tomato: ("9999", "9.99")}, company=company_b, created_by=admin_b[0].id)
    second = await add_posting(1, 1, company=company_b, created_by=admin_b[0].id)
    await declare(first, second, created_by=admin_b[0].id)
    await close_day(0, company=company_b, created_by=admin_b[0].id)

    summary = await read()

    assert (summary.gaps, summary.missing, summary.crossing, summary.overlaps) == (
        (SalesGap.MISSING_DAYS,), (WEEK,), (), (),
    )  # fmt: skip


async def test_the_queries_do_not_grow_with_the_windows(db_session, ctx, make_item, add_posting, declare, statements):
    """Case 20 (decision 226): four commands, for one window or thirty."""
    items = [await make_item(name=f"Insumo {n}") for n in range(3)]
    await add_posting(0, 2, {item: ("10", "0.10") for item in items})
    await add_posting(3, 6, {item: ("10", "0.10") for item in items})
    first = await add_posting(7, 9, {items[0]: ("10", "0.10")})
    second = await add_posting(9, 9)
    await declare(first, second)
    distinct = [window(0, 2), window(3, 6), window(7, 9)]

    statements.clear()
    await get_sales_summaries(db_session, ctx, {0: distinct[2]})
    one = len(statements)
    statements.clear()
    result = await get_sales_summaries(db_session, ctx, {n: distinct[n % 3] for n in range(30)})

    assert (one, len(statements)) == (4, 4)
    assert len(result) == 30
    assert result[0] is result[3]  # equal windows share the summary
    assert result[2].items == {items[0].id: ItemSales(Decimal(10), Decimal("0.10"))}


async def test_nothing_to_read(db_session, ctx, statements):
    """Case 21."""
    statements.clear()

    assert await get_sales_summaries(db_session, ctx, {}) == {}
    empty = await get_sales_summaries(db_session, ctx, {"a": window(1, 0), "b": window(2, 0)})

    assert {summary.gaps for summary in empty.values()} == {(SalesGap.EMPTY_WINDOW,)}
    assert statements == []


# --- revenue to be confirmed (Sales 31 §10, cases 21 to 23; decision 234) ------------------------


def pending_columns() -> dict:
    """A file posting with one product without value nobody accepted."""
    return {
        "source": "file", "file_name": "v.csv", "file_size": 10, "uploaded_at": datetime.now(UTC),
        "missing_value_products": 1,
    }  # fmt: skip


async def test_a_pending_posting_hides_the_revenue(read, tomato, add_posting):
    """Sales 31 · case 21."""
    posting = await add_posting(0, 6, {tomato: ("10", "1.00")}, revenue="700.00", file_hash="a" * 64, **pending_columns())

    summary = await read()

    assert (summary.revenue, summary.covered_revenue, summary.gaps) == (None, None, ())
    assert refs(summary.incomplete_value) == [ref(posting)]
    assert summary.without_value == ()
    assert summary.items == {tomato.id: ItemSales(quantity=Decimal(10), value=Decimal("1.00"))}


async def test_a_confirmed_revenue_is_summed(read, add_posting, admin_a):
    """Sales 31 · case 22."""
    await add_posting(
        0, 6, revenue="700.00", file_hash="a" * 64, value_confirmed_at=datetime.now(UTC),
        value_confirmed_by=admin_a[0].id, value_confirmed_by_name="Admin A", **pending_columns(),
    )  # fmt: skip

    summary = await read()

    assert (summary.revenue, summary.incomplete_value) == (Decimal("700.00"), ())


async def test_a_cancelled_pending_posting_does_not_count(read, add_posting, admin_a):
    """Sales 31 · case 23."""
    await add_posting(
        0, 6, revenue="700.00", file_hash="a" * 64, status="reversed", reversed_at=datetime.now(UTC),
        reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado mesmo",
        **pending_columns(),
    )  # fmt: skip
    await add_posting(0, 6, revenue="300.00")

    summary = await read()

    assert (summary.revenue, summary.incomplete_value) == (Decimal("300.00"), ())
