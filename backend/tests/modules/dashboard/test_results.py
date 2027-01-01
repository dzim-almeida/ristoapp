"""The result of each cycle, month and period, and the sales of the period (Dashboard 02 §10, cases 10 to 16). Pure."""

import uuid
from datetime import date, timedelta
from decimal import Decimal as D
from itertools import pairwise

import pytest

from src.modules.dashboard.schemas.common import PeriodKind
from src.modules.dashboard.services.results import Point, build_path, build_results, build_sales, previous_of, rows_of
from src.modules.dashboard.services.timeline import TimelineCycle, build_timeline, select_period
from src.modules.sales.public import WindowDishSales
from src.modules.stock_count.public import CmvPath, DayRangeOut, SalesPostingOut, SalesReason
from tests.modules.dashboard.readings import closing, sales_of

NOVEMBER = [date(2026, 10, 26), date(2026, 11, 9), date(2026, 12, 3)]


def points(days, cmv, stocks, sales) -> list[Point]:
    cycles = [TimelineCycle(start, end, segment) for segment, (start, end) in enumerate(pairwise(map(closing, days)), 1)]
    return [Point(cycle, D(stock), D(value), sold) for cycle, value, stock, sold in zip(cycles, cmv, stocks, sales, strict=True)]


def november(first, second) -> list[Point]:
    return points(NOVEMBER, (15900, 27200), (19600, 20500), (first, second))


def rates(out) -> tuple:
    return tuple(str(value) if value is not None else None for value in (out.cmv_percent, out.forecast_percent, out.above_forecast_percent))


def test_two_cycles_with_sales():
    """Case 10: the November of the specification; the total divides the sums and has the last stock."""
    out = build_results(november(sales_of(50160, 14596), sales_of(84480, 24290)))

    assert [rates(cycle) for cycle in out.cycles] == [("31.7", "29.1", "8.2"), ("32.2", "28.8", "10.7")]
    assert [(cycle.days, cycle.month) for cycle in out.cycles] == [(14, "2026-11"), (24, "2026-11")]
    assert rates(out.total) == ("32.0", "28.9", "9.8")
    assert (out.total.cmv, out.total.stock_value, out.total.cycles_with_revenue) == (43100, 20500, 2)
    assert (out.chart_by, out.chart_unit, out.months) == ("cycle", "percent", [])


def test_a_cycle_without_a_revenue():
    """Case 11: the percent of the total uses the other one, and says so; the CMV has both."""
    out = build_results(november(sales_of(), sales_of(84480, 24290))).total

    assert rates(out) == ("32.2", "28.8", "10.7")
    assert (out.cycles, out.cycles_with_revenue, out.cycles_with_quantities, out.cmv) == (2, 1, 1, 43100)


def test_a_posting_without_value():
    """Case 12: the quantities are enough for the spending above the forecast."""
    out = build_results(november(sales_of(None, 14596), sales_of(None, 24290)))

    assert rates(out.total) == (None, None, "9.8")
    assert (out.total.cycles_with_revenue, out.total.cycles_with_quantities, out.chart_unit) == (0, 2, "money")


def test_without_sales():
    """Case 15."""
    out = build_results(november(None, None))

    assert (out.chart_unit, rates(out.total), out.cycles[0].sales) == ("money", (None, None, None), None)


def test_below_the_forecast():
    """Case 16."""
    [cycle] = build_results(november(None, sales_of(84480, 29920))[1:]).cycles

    assert rates(cycle) == ("32.2", "35.4", "-10.0")


def every_10_days(cycles: int) -> list[date]:
    return [date(2026, 1, 5) + timedelta(days=10 * n) for n in range(cycles + 1)]


@pytest.mark.parametrize(("count", "chart_by", "shown"), [(12, "cycle", 12), (13, "month", 0)])
def test_the_chart_by_cycle_or_by_month(count, chart_by, shown):
    """Case 13."""
    out = build_results(points(every_10_days(count), [10] * count, range(count), [None] * count))

    assert (out.chart_by, len(out.cycles)) == (chart_by, shown)
    assert [month.month for month in out.months] == ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05"][: len(out.months)]
    assert sum(month.cycles for month in out.months) == count
    assert (sum(month.cmv for month in out.months), out.total.cmv, out.months[-1].stock_value) == (10 * count, 10 * count, count - 1)


def select(days: list[date], size: int, *, broken: int | None = None):
    closings = [closing(day, missing=2 if n == broken else 0) for n, day in enumerate(days)]
    timeline = build_timeline(closings, closings[-1].cut_at)
    return select_period(timeline, PeriodKind.CUSTOM, first=closings[-1 - size], last=closings[-1])


def test_the_previous_period():
    """Case 14: whole; with an incomplete count; and with more cycles than the chart holds."""
    whole, broken, long = select(every_10_days(6), 3), select(every_10_days(6), 3, broken=1), select(every_10_days(14), 7)

    assert [cycle.segment for cycle in previous_of(whole)] == [1, 2, 3]
    assert (previous_of(broken), previous_of(long)) == ((), ())
    assert len(previous_of(select(every_10_days(12), 6))) == 6


def test_an_incomplete_cycle_has_no_result():
    selection = select(every_10_days(4), 4, broken=2)
    rows = rows_of(selection)
    out = build_results([Point(cycle, D(7) if cycle.end.complete else None, D(5) if cycle.closed else None) for cycle in rows])

    assert [(cycle.excluded, cycle.cmv, cycle.stock_value) for cycle in out.cycles] == [
        (False, 5, 7), (True, None, None), (True, None, 7), (False, 5, 7),
    ]  # fmt: skip
    assert [cycle.missing_at and cycle.missing_at.missing_items for cycle in out.cycles] == [None, 2, 2, None]
    assert (out.total.cycles, out.total.cmv) == (2, 10)


def test_the_previous_period_stays_out_of_the_total():
    first, second = november(None, None)
    out = build_results([Point(first.cycle, first.stock, first.cmv, previous=True), second])

    assert [cycle.previous for cycle in out.cycles] == [True, False]
    assert (out.total.cmv, out.total.cycles, out.months) == (27200, 1, [])


def test_the_path_takes_the_sales_out_only_when_every_cycle_has_them():
    paths = [CmvPath(D(3400), D(500), D(0), D(12000), D(15900)), CmvPath(D(5900), D(1000), D(0), D(20300), D(27200))]

    known = build_path(paths, [sales_of(expected=11210, forecast=14596), sales_of(expected=18390, forecast=24290)])
    unknown = build_path(paths, [sales_of(expected=11210, forecast=14596), sales_of()])

    assert (known.sales, known.production, known.losses, known.unexplained, known.total) == (29600, 9300, 1500, 2700, 43100)
    assert (unknown.sales, unknown.unexplained) == (None, 32300)
    assert known.sales + known.production + known.losses + known.adjustments + known.unexplained == known.total


def test_what_the_sales_of_the_period_lack():
    """The lists of the cycles together, nothing twice, in the order of the dates and of the reasons."""
    def posting(n: int) -> SalesPostingOut:
        return SalesPostingOut(id=uuid.uuid4(), code=f"VD-2026-00{n}", period_start=date(2026, 11, n), period_end=date(2026, 11, n))

    shared, other = posting(8), posting(2)
    days = [DayRangeOut(start=date(2026, 11, a), end=date(2026, 11, b)) for a, b in ((20, 22), (3, 3))]
    readings = [
        sales_of(reasons=[SalesReason.MISSING_DAYS], missing_days=[days[0]], crossing_postings=[shared]),
        sales_of(reasons=[SalesReason.CROSSING_POSTING], missing_days=[days[1]], crossing_postings=[shared, other]),
    ]

    out = build_sales(2, readings, [WindowDishSales((), 1, 0), WindowDishSales((), 3, 2)])

    assert out.status == "incomplete"
    assert out.reasons == [SalesReason.CROSSING_POSTING, SalesReason.MISSING_DAYS]
    assert (out.missing_days, out.missing_days_count) == ([days[1], days[0]], 4)
    assert out.crossing_postings == [other, shared]
    assert (out.ignored_products, out.missing_cost_products) == (3, 2)


def test_days_without_sales_are_not_a_problem():
    out = build_sales(1, [sales_of(0, 0, reasons=[SalesReason.NO_REVENUE])])

    assert (out.status, out.reasons, out.cycles_with_quantities) == ("complete", [SalesReason.NO_REVENUE], 1)
