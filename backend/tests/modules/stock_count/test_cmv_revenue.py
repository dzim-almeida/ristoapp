"""The sales of a cycle and of a period, without I/O (Stock-Count 60 §10, cases 01 to 04; sales decisions
206, 209, 216, 218, 219, 221 and 222).

The rounding is the one of every other percent of the module (`divergence.py`, `report.py`): half up.
"""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.sales.public import PostingRef, SalesGap, SalesSummary, SalesWindow
from src.modules.stock_count.schemas.cmv import SalesReason
from src.modules.stock_count.services.cmv import ClosingInfo, Cycle, ItemCycle, Parts
from src.modules.stock_count.services.cycle_sales import cycle_sales, cycle_window, period_sales

MONDAY = date(2026, 11, 2)


def closing(number: int, day: date | None) -> ClosingInfo:
    cut = datetime(2026, 11, 2, 15, tzinfo=UTC) + timedelta(days=7 * number)
    return ClosingInfo(uuid.uuid4(), f"CT-{number:04d}", cut, True, None, None, day)


def cycle(total: str, *, start: date | None = MONDAY, end: date | None = MONDAY + timedelta(days=7)) -> Cycle:
    item = ItemCycle(item_id=uuid.uuid4(), opening=Decimal(total), entries=Decimal(0), closing=Decimal(0), parts=Parts())
    return Cycle(start=closing(0, start), end=closing(1, end), items={item.item_id: item})


POSTING = PostingRef(uuid.uuid4(), "VD-2026-004", MONDAY, MONDAY)


def summary(of: Cycle, revenue: str | None = "1000.00", covered: str | None = None, **fields) -> SalesSummary:
    values = {
        "gaps": (), "missing": (), "crossing": (), "overlaps": (), "without_value": (), "incomplete_value": (), "items": {},
        "revenue": Decimal(revenue) if revenue is not None else None,
        "covered_revenue": Decimal(covered or revenue) if revenue is not None else None,
    }  # fmt: skip
    return SalesSummary(window=cycle_window(of), **(values | fields))


def test_the_percent_rounds_half_up():
    """Case 01: R$ 0,01 over R$ 8,00 is 0.125%: half up gives 0.13 (half even would give 0.12)."""
    of = cycle("0.01")

    result = cycle_sales(of, summary(of, "8.00"))

    assert (result.revenue, result.cmv_percent) == (Decimal("8.00"), Decimal("0.13"))


def test_the_window_goes_from_the_day_after_the_opening_to_the_day_of_the_final_closing():
    assert cycle_window(cycle("1")) == SalesWindow(MONDAY + timedelta(days=1), MONDAY + timedelta(days=7))
    assert cycle_window(cycle("1", start=None)) is None


@pytest.mark.parametrize(
    "fields, reason",
    [
        ({"gaps": (SalesGap.EMPTY_WINDOW,)}, SalesReason.EMPTY_WINDOW),
        ({"gaps": (SalesGap.CROSSING_POSTING,), "crossing": (POSTING,)}, SalesReason.CROSSING_POSTING),
        ({"gaps": (SalesGap.MISSING_DAYS,), "missing": (SalesWindow(MONDAY, MONDAY),)}, SalesReason.MISSING_DAYS),
        ({"gaps": (SalesGap.UNCONFIRMED_OVERLAP,), "overlaps": ((POSTING, POSTING),)}, SalesReason.UNCONFIRMED_OVERLAP),
        ({"without_value": (POSTING,)}, SalesReason.MISSING_VALUE),
        ({}, SalesReason.NO_REVENUE),
    ],
    ids=["empty window", "crossing", "missing days", "overlap", "missing value", "no revenue"],
)
def test_each_reason_alone_hides_the_percent(fields, reason):
    """Case 02."""
    of = cycle("300")
    revenue = "0.00" if reason is SalesReason.NO_REVENUE else None

    result = cycle_sales(of, summary(of, revenue, items=None if "gaps" in fields else {}, **fields))

    assert result.out.reasons == [reason]
    assert result.cmv_percent is None
    assert result.revenue == (Decimal("0.00") if reason is SalesReason.NO_REVENUE else None)


@pytest.mark.parametrize("missing", ["start", "end"])
def test_without_a_confirmed_day_there_is_no_window(missing):
    """Case 03."""
    of = cycle("300", **{missing: None})

    out = cycle_sales(of, None).out

    assert (out.reasons, out.start, out.end) == ([SalesReason.SALES_DAY_UNCONFIRMED], None, None)
    assert [ref.id for ref in out.unconfirmed_closings] == [getattr(of, missing).execution_id]


def test_the_period_sums_the_reliable_cycles_only():
    """Case 04 (decision 222): sum over sum, never a mean of percents."""
    first, second = cycle("300"), cycle("400")
    reliable = [cycle_sales(first, summary(first, "2800.00")), cycle_sales(second, summary(second, "1200.00"))]

    both = period_sales(reliable)

    assert (both.cycles_used, both.cmv, both.revenue, both.cmv_percent) == (
        2, Decimal("700"), Decimal("4000.00"), Decimal("17.50"),
    )  # fmt: skip

    unconfirmed = cycle_sales(cycle("400", end=None), None)
    one = period_sales([reliable[0], unconfirmed])

    assert (one.cycles_used, one.cmv, one.revenue, one.cmv_percent) == (
        1, Decimal("300"), Decimal("2800.00"), Decimal("10.71"),
    )  # fmt: skip

    none = period_sales([unconfirmed])

    assert (none.cycles_used, none.cmv, none.revenue, none.cmv_percent, none.covered_percent) == (0, None, None, None, None)


def test_the_covered_part_of_the_period_is_weighted_by_the_revenue():
    first, second = cycle("300"), cycle("400")
    results = [
        cycle_sales(first, summary(first, "3000.00", "2700.00")),
        cycle_sales(second, summary(second, "1000.00", "1000.00")),
    ]

    assert (results[0].out.covered_percent, period_sales(results).covered_percent) == (Decimal("90.0"), Decimal("92.5"))
    assert period_sales([]) is None
