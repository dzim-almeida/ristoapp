"""The result of each cycle, of each month and of the period, and the sales next to them (Dashboard 02 §6.4,
§6.6 and §6.7). Pure. A month or a period divides the sums, never averages percents (sales decision 222)."""

from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from src.modules.dashboard.schemas.cmv import (
    CycleResultOut,
    MonthResultOut,
    PathOut,
    PeriodSalesOut,
    PeriodSalesStatus,
    RatesOut,
    ResultsOut,
    SumResultOut,
)
from src.modules.dashboard.services.numbers import money, percent, total
from src.modules.dashboard.services.timeline import Selection, TimelineCycle, count_ref, incomplete_ref
from src.modules.sales.public import WindowDishSales
from src.modules.stock_count.public import CmvPath, CycleSalesReading, SalesReason

CHART_CYCLES_MAX = 12  # above it, the chart has a point per month


def rows_of(selection: Selection) -> list[TimelineCycle]:
    """The cycles of the period, the incomplete ones too, oldest first."""
    left_out = (cycle for run in selection.excluded for cycle in run)
    return sorted((*selection.cycles, *left_out), key=lambda cycle: cycle.segment)


def previous_of(selection: Selection) -> tuple[TimelineCycle, ...]:
    """The previous period, when it is whole and fits in the chart with this one."""
    fits = len(rows_of(selection)) + len(selection.previous) <= CHART_CYCLES_MAX
    return selection.previous if selection.previous_is_whole and fits else ()


@dataclass(frozen=True, slots=True)
class Point:
    """A cycle with what was read of it."""

    cycle: TimelineCycle
    stock: Decimal | None  # None when the final count is incomplete
    cmv: Decimal | None  # None when the cycle is not closed
    sales: CycleSalesReading | None = None
    previous: bool = False


def _priced(points: Iterable[Point]) -> list[Point]:
    return [point for point in points if point.sales is not None and point.sales.revenue is not None]


def _comparable(points: Iterable[Point]) -> list[Point]:
    return [point for point in points if point.sales is not None and point.sales.forecast is not None]


def _rates(points: Sequence[Point]) -> RatesOut:
    """Over the revenue, the cycles with a reliable one; the spending above the forecast, the ones with
    comparable quantities, which do not need a revenue."""
    priced, comparable = _priced(points), _comparable(points)
    revenue = total(point.sales.revenue for point in priced)
    cmv = total(point.cmv for point in comparable)
    return RatesOut(
        cmv_percent=percent(total(point.cmv for point in priced), revenue),
        forecast_percent=percent(total(point.sales.forecast for point in priced), revenue),
        above_forecast_percent=percent(cmv - total(point.sales.forecast for point in comparable), cmv),
    )


def _cycle_out(point: Point) -> CycleResultOut:
    cycle = point.cycle
    missing = next((closing for closing in (cycle.end, cycle.start) if not closing.complete), None)
    return CycleResultOut(
        **_rates([point]).model_dump(), count=count_ref(cycle.end), start_day=cycle.start.day, end_day=cycle.end.day,
        days=cycle.days, month=cycle.month, previous=point.previous, excluded=not cycle.closed,
        missing_at=incomplete_ref(missing) if missing else None,
        stock_value=money(point.stock) if point.stock is not None else None,
        cmv=money(point.cmv) if point.cmv is not None else None, sales=point.sales.detail if point.sales else None,
    )  # fmt: skip


def _sum_out(points: Sequence[Point]) -> SumResultOut:
    """Of closed cycles, oldest first: the stock is the one of the last count, not a sum."""
    return SumResultOut(
        **_rates(points).model_dump(), cycles=len(points), stock_value=money(points[-1].stock),
        cmv=money(total(point.cmv for point in points)), cycles_with_revenue=len(_priced(points)),
        cycles_with_quantities=len(_comparable(points)),
    )  # fmt: skip


def _months(points: Iterable[Point]) -> list[MonthResultOut]:
    months: dict[tuple[bool, str], list[Point]] = {}
    for point in points:
        if point.cycle.closed:
            months.setdefault((point.previous, point.cycle.month), []).append(point)
    return [
        MonthResultOut(**_sum_out(inside).model_dump(), month=month, previous=previous)
        for (previous, month), inside in months.items()
    ]


def build_results(points: Sequence[Point]) -> ResultsOut:
    """`points` oldest first, the previous period before; at least one closed cycle of the period."""
    period = [point for point in points if not point.previous]
    closed = [point for point in period if point.cycle.closed]
    by_cycle = len(period) <= CHART_CYCLES_MAX
    several = len({point.cycle.month for point in closed}) > 1
    cycles = [_cycle_out(point) for point in points] if by_cycle else []
    months = _months(points) if several or not by_cycle else []
    shown: Sequence[RatesOut] = cycles if by_cycle else months
    return ResultsOut(
        chart_by="cycle" if by_cycle else "month",
        chart_unit="percent" if any(point.cmv_percent is not None for point in shown) else "money",
        cycles=cycles, months=months, total=_sum_out(closed),
    )  # fmt: skip


def build_path(paths: Sequence[CmvPath], sales: Sequence[CycleSalesReading | None]) -> PathOut:
    """`sales` of the same cycles: they leave the unexplained part only when every cycle can be compared."""
    expected = [each.expected_raw if each is not None else None for each in sales]
    known = None if None in expected else total(expected)
    unexplained = total(path.unexplained for path in paths)
    return PathOut(
        sales=money(known) if known is not None else None,
        production=money(total(path.production for path in paths)), losses=money(total(path.losses for path in paths)),
        adjustments=money(total(path.adjustments for path in paths)),
        unexplained=money(unexplained if known is None else unexplained - known),
        total=money(total(path.total for path in paths)),
    )  # fmt: skip


# --- the sales of the period ----------------------------------------------------------------------


def _distinct[T](rows: Iterable[T], *, key: Callable[[T], Hashable], order: Callable) -> list[T]:
    return sorted({key(row): row for row in rows}.values(), key=order)


def _postings(rows: Iterable) -> list:
    return _distinct(rows, key=lambda row: row.id, order=lambda row: (row.period_start, row.code))


def build_sales(
    cycles: int, readings: Sequence[CycleSalesReading] = (), sold: Iterable[WindowDishSales] = (), *,
    unused: PeriodSalesStatus | None = None,
) -> PeriodSalesOut:  # fmt: skip
    """What the cycles lack, together. `unused`: why the screen has no sales at all, without any reading."""
    details = [reading.detail for reading in readings]
    reasons = [reason for reason in SalesReason if any(reason in detail.reasons for detail in details)]
    whole = set(reasons) <= {SalesReason.NO_REVENUE}
    status = unused or (PeriodSalesStatus.COMPLETE if whole else PeriodSalesStatus.INCOMPLETE)
    missing = _distinct(
        (days for detail in details for days in detail.missing_days), key=lambda days: days.start, order=lambda days: days.start
    )
    sold = list(sold)
    return PeriodSalesOut(
        status=status, cycles=cycles, cycles_with_quantities=sum(reading.forecast is not None for reading in readings),
        cycles_with_revenue=sum(reading.revenue is not None for reading in readings), reasons=reasons,
        missing_days=missing, missing_days_count=sum((days.end - days.start).days + 1 for days in missing),
        unconfirmed_closings=_distinct(
            (closing for detail in details for closing in detail.unconfirmed_closings),
            key=lambda closing: closing.id, order=lambda closing: closing.code,
        ),
        crossing_postings=_postings(posting for detail in details for posting in detail.crossing_postings),
        overlaps=_distinct(
            (overlap for detail in details for overlap in detail.overlaps),
            key=lambda overlap: (overlap.first.id, overlap.second.id), order=lambda overlap: overlap.first.period_start,
        ),
        postings_without_value=_postings(posting for detail in details for posting in detail.postings_without_value),
        postings_incomplete_value=_postings(posting for detail in details for posting in detail.postings_incomplete_value),
        ignored_products=max((window.ignored_products for window in sold), default=0),
        missing_cost_products=max((window.missing_cost_products for window in sold), default=0),
    )  # fmt: skip
