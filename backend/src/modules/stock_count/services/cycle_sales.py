"""The sales next to the CMV of the closed cycles (Stock-Count 60 §6; sales decisions 206, 209, 216, 218,
219, 221 and 222). Pure: `cmv.py` reads the sales and hands them over.

A cycle sells from the day after the last day of sales of its opening closing to the last day of sales of
its final one. Without a reliable revenue it has no CMV %, only the reasons.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

from src.modules.sales.public import PostingRef, SalesSummary, SalesWindow
from src.modules.stock_count.schemas.cmv import (
    CycleSalesOut,
    DayRangeOut,
    PeriodSalesOut,
    SalesOverlapOut,
    SalesPostingOut,
    SalesReason,
)
from src.modules.stock_count.schemas.common import CodeRefOut
from src.modules.stock_count.services.divergence import CENTS, HUNDRED

if TYPE_CHECKING:
    from src.modules.stock_count.services.cmv import Cycle

_TENTH = Decimal("0.1")
_ZERO = Decimal(0)


@dataclass(frozen=True, slots=True)
class CycleSales:
    cmv: Decimal  # of the cycle
    revenue: Decimal | None  # None without a reliable revenue
    covered_revenue: Decimal | None
    cmv_percent: Decimal | None
    out: CycleSalesOut


def window_between(opening: date | None, final: date | None) -> SalesWindow | None:
    """Sales decision 206: from the day after the last day of sales of a count to the last day of sales of
    another. None without both."""
    if opening is None or final is None:
        return None
    return SalesWindow(start=opening + timedelta(days=1), end=final)


def cycle_window(cycle: Cycle) -> SalesWindow | None:
    return window_between(cycle.start.last_sales_day, cycle.end.last_sales_day)


def _percent(part: Decimal | None, whole: Decimal | None, places: Decimal) -> Decimal | None:
    if part is None or whole is None or whole <= 0:
        return None
    return (part / whole * HUNDRED).quantize(places, rounding=ROUND_HALF_UP)


def _postings(refs: Iterable[PostingRef]) -> list[SalesPostingOut]:
    return [_posting(ref) for ref in refs]


def _posting(ref: PostingRef) -> SalesPostingOut:
    return SalesPostingOut(id=ref.id, code=ref.code, period_start=ref.period_start, period_end=ref.period_end)


def cycle_sales(cycle: Cycle, summary: SalesSummary | None) -> CycleSales:
    """`summary` is None without a window. Every reason at once (D3): the admin solves them in one pass."""
    if summary is None:
        unconfirmed = [closing for closing in (cycle.start, cycle.end) if closing.last_sales_day is None]
        out = CycleSalesOut(
            start=None, end=None, reasons=[SalesReason.SALES_DAY_UNCONFIRMED],
            unconfirmed_closings=[CodeRefOut(id=closing.execution_id, code=closing.code) for closing in unconfirmed],
            missing_days=[], crossing_postings=[], overlaps=[], postings_without_value=[], postings_incomplete_value=[],
            covered_percent=None,
        )  # fmt: skip
        return CycleSales(cycle.total, None, None, None, out)
    reasons = [SalesReason(gap.value) for gap in summary.gaps]
    if summary.without_value:
        reasons.append(SalesReason.MISSING_VALUE)
    if summary.incomplete_value:
        reasons.append(SalesReason.INCOMPLETE_VALUE)
    revenue, covered = summary.revenue, summary.covered_revenue  # None with any of the reasons above
    if not reasons and revenue == 0:
        reasons.append(SalesReason.NO_REVENUE)  # reliable and zero: no percent (D2)
    percent = None if reasons else _percent(cycle.total, revenue, CENTS)
    out = CycleSalesOut(
        start=summary.window.start,
        end=summary.window.end,
        reasons=reasons,
        unconfirmed_closings=[],
        missing_days=[DayRangeOut(start=days.start, end=days.end) for days in summary.missing],
        crossing_postings=_postings(summary.crossing),
        overlaps=[SalesOverlapOut(first=_posting(a), second=_posting(b)) for a, b in summary.overlaps],
        postings_without_value=_postings(summary.without_value),
        postings_incomplete_value=_postings(summary.incomplete_value),
        covered_percent=_percent(covered, revenue, _TENTH),
    )
    return CycleSales(cycle.total, revenue, covered, percent, out)


def period_sales(results: Sequence[CycleSales]) -> PeriodSalesOut | None:
    """Decision 222: the sum over the sum of the cycles with a reliable revenue, the same ones in every field.
    None without a closed cycle."""
    if not results:
        return None
    used = [result for result in results if result.revenue is not None]
    if not used:
        return PeriodSalesOut(cycles_used=0, cmv=None, revenue=None, cmv_percent=None, covered_percent=None)
    cmv = sum((result.cmv for result in used), _ZERO)
    revenue = sum((result.revenue for result in used), _ZERO)
    covered = sum((result.covered_revenue for result in used), _ZERO)
    return PeriodSalesOut(
        cycles_used=len(used),
        cmv=cmv,
        revenue=revenue,
        cmv_percent=_percent(cmv, revenue, CENTS),
        covered_percent=_percent(covered, revenue, _TENTH),
    )
