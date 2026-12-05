"""The period of the dashboard and the one it compares with (Dashboard 01 §6.1 and §6.2; dashboard
decisions 2, 4, 31, 52, 70 and 71). Pure: no database, no clock.

The days are operational days (from 4 a.m. to 4 a.m., local), both ends included, and a period
never ends after today. The calendar (week from Monday to Sunday, fortnight 1-15 and 16-end, civil
month) is computed here, never on the screen (D2).
"""

import calendar
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from src.modules.dashboard import errors
from src.modules.dashboard.constants import COMPARISON_MAX_DAYS, COMPARISON_MIN_YEAR
from src.modules.dashboard.schemas.period import PeriodMode, PeriodQuery
from src.modules.stock_count.public import CMV_PERIOD_MAX_DAYS

_CALENDAR_MODES = (PeriodMode.WEEK, PeriodMode.FORTNIGHT, PeriodMode.MONTH)
_ANCHORED_MODES = (PeriodMode.DAY, *_CALENDAR_MODES)


@dataclass(frozen=True, slots=True)
class Span:
    start: date  # included
    end: date  # included
    is_partial: bool

    @property
    def days(self) -> int:
        return (self.end - self.start).days + 1


@dataclass(frozen=True, slots=True)
class ResolvedPeriod:
    requested_mode: PeriodMode
    mode: PeriodMode
    fell_back: bool
    period: Span
    comparison: Span | None
    awaiting_day: date | None  # the only cut day, when last_interval was asked


def _month_end(day: date) -> date:
    return day.replace(day=calendar.monthrange(day.year, day.month)[1])


def _calendar_bounds(mode: PeriodMode, anchor: date) -> tuple[date, date]:
    """The whole civil period of the mode that holds the anchor."""
    if mode is PeriodMode.WEEK:
        monday = anchor - timedelta(days=anchor.weekday())
        return monday, monday + timedelta(days=6)
    if mode is PeriodMode.FORTNIGHT:
        if anchor.day <= 15:
            return anchor.replace(day=1), anchor.replace(day=15)
        return anchor.replace(day=16), _month_end(anchor)
    if mode is PeriodMode.MONTH:
        return anchor.replace(day=1), _month_end(anchor)
    return anchor, anchor  # day


def _previous_start(mode: PeriodMode, start: date) -> date:
    """The first day of the civil period before the one that starts on `start`."""
    if mode is PeriodMode.WEEK:
        return start - timedelta(days=7)
    if mode is PeriodMode.FORTNIGHT and start.day == 16:
        return start.replace(day=1)
    previous_month = (start.replace(day=1) - timedelta(days=1)).replace(day=1)
    return previous_month.replace(day=16) if mode is PeriodMode.FORTNIGHT else previous_month


def _safe(span: Span) -> Span | None:
    """Safety net (§6.2): never longer than the CMV takes nor before 2000."""
    if span.days > COMPARISON_MAX_DAYS or span.start.year < COMPARISON_MIN_YEAR:
        return None
    return span


def _calendar_span(mode: PeriodMode, anchor: date, today: date) -> Span:
    start, end = _calendar_bounds(mode, anchor)
    return Span(start=start, end=min(end, today), is_partial=end > today)


def _comparison(mode: PeriodMode, period: Span, cut_days: Sequence[date]) -> Span | None:
    if mode is PeriodMode.LAST_INTERVAL:
        if len(cut_days) < 3:
            return None
        return _safe(Span(start=cut_days[-3] + timedelta(days=1), end=cut_days[-2], is_partial=False))
    if mode in _CALENDAR_MODES and period.is_partial:
        # The same first days of the previous civil period (decision 71), never past its end
        start = _previous_start(mode, period.start)
        _, full_end = _calendar_bounds(mode, start)
        return _safe(Span(start=start, end=min(start + timedelta(days=period.days - 1), full_end), is_partial=False))
    return _safe(Span(start=period.start - timedelta(days=period.days), end=period.start - timedelta(days=1), is_partial=False))


def _validate(query: PeriodQuery, today: date) -> None:
    if query.mode is PeriodMode.CUSTOM:
        if query.start is None:
            raise errors.period_invalid("start")
        if query.end is None:
            raise errors.period_invalid("end")
        if query.start > query.end:
            raise errors.period_invalid("start")
        if (query.end - query.start).days + 1 > CMV_PERIOD_MAX_DAYS or query.end > today:
            raise errors.period_invalid("end")
    elif query.mode in _ANCHORED_MODES and query.anchor is not None and query.anchor > today:
        raise errors.period_invalid("anchor")


def resolve_period(query: PeriodQuery, *, today: date, cut_days: Sequence[date]) -> ResolvedPeriod:
    """`today`: the operational day of now; `cut_days`: the days the complete counts close, in
    order. Without two usable cut days (or with an interval longer than 366 days), last_interval
    falls back to the current week (decisions 52 and 70, D7)."""
    _validate(query, today)
    days = sorted(set(cut_days))
    mode, fell_back, awaiting_day = query.mode, False, None
    if query.mode is PeriodMode.LAST_INTERVAL:
        if len(days) >= 2 and (days[-1] - days[-2]).days <= CMV_PERIOD_MAX_DAYS:
            period = Span(start=days[-2] + timedelta(days=1), end=days[-1], is_partial=False)
            return ResolvedPeriod(query.mode, query.mode, False, period, _comparison(query.mode, period, days), None)
        mode, fell_back = PeriodMode.WEEK, True
        awaiting_day = days[0] if len(days) == 1 else None
    if mode is PeriodMode.CUSTOM:
        assert query.start is not None and query.end is not None
        period = Span(start=query.start, end=query.end, is_partial=False)
    else:
        anchor = today if fell_back or query.anchor is None else query.anchor
        period = _calendar_span(mode, anchor, today)
    return ResolvedPeriod(
        requested_mode=query.mode, mode=mode, fell_back=fell_back, period=period,
        comparison=_comparison(mode, period, days), awaiting_day=awaiting_day,
    )  # fmt: skip
