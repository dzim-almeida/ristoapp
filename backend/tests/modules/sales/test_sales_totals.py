"""The Theoretical CMV, the revenue and the coverage of windows (Sales 22 §10, cases 19 to 25)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.sales import public as sales
from src.modules.sales.database.model import SalePostingLine

pytestmark = pytest.mark.anyio

D0 = date(2026, 11, 2)


def d(n: int) -> date:
    return D0 + timedelta(days=n)


def window(first: int, last: int) -> sales.SalesWindow:
    return sales.SalesWindow(start=d(first), end=d(last))


@pytest.fixture
async def tomato(make_item):
    return await make_item(name="Tomate")


@pytest.fixture
async def onion(make_item):
    return await make_item(name="Cebola")


@pytest.fixture
def posted(db_session, make_posting, tomato, onion):
    """A posting of [first, last] days with revenue and its lines: {item: value}."""

    async def factory(first: int, last: int, values: dict, *, revenue: str | None = "100.00", company=None, **columns):
        posting = await make_posting(
            company, period_start=d(first), period_end=d(last),
            total_revenue=Decimal(revenue) if revenue else None, covered_revenue=Decimal(revenue) if revenue else None,
            **columns,
        )  # fmt: skip
        for item, value in values.items():
            db_session.add(
                SalePostingLine(
                    company_id=posting.company_id, posting_id=posting.id, item_id=item.id, item_name=item.name,
                    requested=Decimal(1000), total_value=Decimal(value),
                )  # fmt: skip
            )
        await db_session.flush()
        return posting

    return factory


async def totals(db_session, ctx, *windows):
    return await sales.get_sales_totals(db_session, ctx, list(windows))


async def test_two_whole_postings(db_session, ctx, posted, tomato, onion):
    """Case 19."""
    await posted(0, 2, {tomato: "10.00", onion: "5.00"})
    await posted(3, 6, {tomato: "20.00"})

    [total] = (await totals(db_session, ctx, window(0, 6))).values()

    assert (total.expected_value, total.revenue, total.gaps, total.covered_days, total.days) == (
        Decimal("35.00"), Decimal("200.00"), (), 7, 7,
    )  # fmt: skip


async def test_a_weekly_posting_has_its_value(db_session, ctx, posted, tomato):
    """Case 20."""
    await posted(0, 6, {tomato: "42.00"})

    [total] = (await totals(db_session, ctx, window(0, 6))).values()

    assert total.expected_value == Decimal("42.00")


async def test_a_gap_keeps_the_partial_theoretical(db_session, ctx, posted, tomato):
    """Case 21."""
    await posted(0, 2, {tomato: "10.00"})
    await posted(5, 8, {tomato: "99.00"})  # crosses the right edge

    [total] = (await totals(db_session, ctx, window(0, 6))).values()

    assert (total.expected_value, total.revenue, total.covered_days, total.days) == (Decimal("10.00"), None, 3, 7)
    assert total.missing_days == (d(3), d(4), d(5), d(6))
    assert set(total.gaps) == {sales.SalesGap.CROSSING_POSTING, sales.SalesGap.MISSING_DAYS}


async def test_without_a_whole_posting(db_session, ctx, posted, tomato):
    """Case 22."""
    await posted(-1, 3, {tomato: "10.00"})

    [total] = (await totals(db_session, ctx, window(0, 6))).values()

    assert (total.expected_value, total.covered_days) == (None, 0)


async def test_reversed_other_company_and_overlapping(db_session, ctx, posted, tomato, admin_a, company_b, make_category, make_item):
    """Case 23."""
    await posted(0, 6, {tomato: "10.00"})
    await posted(2, 4, {tomato: "5.00"})  # overlaps: adds up
    await posted(
        0, 6, {tomato: "70.00"}, status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id,
        reversal_reason="Lançamento duplicado",
    )  # fmt: skip
    category_b = await make_category(company_b, name="Secos")
    await posted(0, 6, {await make_item(company_b, category_b, name="Arroz"): "80.00"}, company=company_b)

    [total] = (await totals(db_session, ctx, window(0, 6))).values()

    assert total.expected_value == Decimal("15.00")


async def test_eight_windows_in_two_statements(db_session, db_engine, ctx, posted, tomato):
    """Case 24."""
    for n in range(8):
        await posted(n * 7, n * 7 + 6, {tomato: f"{n + 1}.00"})
    windows = [window(n * 7, n * 7 + 6) for n in range(8)]
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        result = await totals(db_session, ctx, *windows)
        empty = await totals(db_session, ctx)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert [result[w].expected_value for w in windows] == [Decimal(f"{n + 1}.00") for n in range(8)]
    assert (len(statements), empty) == (2, {})


@pytest.mark.parametrize("bad", [window(3, 1), window(0, 366)])
async def test_an_invalid_window(db_session, ctx, bad):
    """Case 25."""
    with pytest.raises(ValueError):
        await totals(db_session, ctx, bad)
