"""The period of the dashboard and its comparison: the pure resolver (Dashboard 01 §10, cases 01 to 22)."""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from pydantic import ValidationError

from src.core.errors import AppError
from src.modules.dashboard.schemas.period import PeriodMode, PeriodQuery
from src.modules.dashboard.services.instants import period_instants
from src.modules.dashboard.services.period import Span, resolve_period
from src.modules.stock_count.public import keep_last_cut_per_day, operational_day

TODAY = date(2026, 11, 18)  # a Wednesday
CUTS = [date(2026, 11, 1), date(2026, 11, 8), date(2026, 11, 15)]


def resolve(mode: str = "last_interval", *, today: date = TODAY, cut_days=CUTS, **params):
    return resolve_period(PeriodQuery(mode=mode, **params), today=today, cut_days=cut_days)


def span(first: date, last: date, partial: bool = False) -> Span:
    return Span(start=first, end=last, is_partial=partial)


def invalid(field: str, **kwargs) -> None:
    with pytest.raises(AppError) as raised:
        resolve(**kwargs)
    assert (raised.value.code, raised.value.field) == ("DASHBOARD_PERIOD_INVALID", field)


def test_the_last_interval():
    """Case 01."""
    result = resolve()

    assert (result.period, result.period.days) == (span(date(2026, 11, 9), date(2026, 11, 15)), 7)
    assert result.comparison == span(date(2026, 11, 2), date(2026, 11, 8))
    assert (result.mode, result.fell_back, result.awaiting_day) == (PeriodMode.LAST_INTERVAL, False, None)


def test_two_cuts_have_no_comparison():
    """Case 02."""
    result = resolve(cut_days=CUTS[1:])

    assert (result.period, result.comparison) == (span(date(2026, 11, 9), date(2026, 11, 15)), None)


@pytest.mark.parametrize(
    ("cut_days", "awaiting"),
    [([date(2026, 11, 15)], date(2026, 11, 15)), ([], None), ([date(2025, 11, 1), date(2026, 11, 15)], None)],
)
def test_the_fall_back_to_the_current_week(cut_days, awaiting):
    """Case 03."""
    result = resolve(cut_days=cut_days)

    assert (result.mode, result.requested_mode, result.fell_back) == (PeriodMode.WEEK, PeriodMode.LAST_INTERVAL, True)
    assert result.period == span(date(2026, 11, 16), TODAY, True)
    assert result.awaiting_day == awaiting
    assert resolve("week", cut_days=cut_days).awaiting_day is None


def test_a_day():
    """Case 04."""
    assert resolve("day").period == span(TODAY, TODAY)
    past = resolve("day", anchor=date(2026, 11, 10))
    assert (past.period, past.comparison) == (span(date(2026, 11, 10), date(2026, 11, 10)), span(date(2026, 11, 9), date(2026, 11, 9)))


def test_a_week_in_progress_is_cut_at_today():
    """Case 05."""
    result = resolve("week", anchor=date(2026, 11, 18))

    assert result.period == span(date(2026, 11, 16), TODAY, True)


def test_a_closed_week():
    """Case 06."""
    result = resolve("week", anchor=date(2026, 11, 11))

    assert result.period == span(date(2026, 11, 9), date(2026, 11, 15))
    assert result.comparison == span(date(2026, 11, 2), date(2026, 11, 8))


@pytest.mark.parametrize(
    ("anchor", "first", "last"),
    [
        (date(2026, 10, 10), date(2026, 10, 1), date(2026, 10, 15)),
        (date(2026, 10, 16), date(2026, 10, 16), date(2026, 10, 31)),
        (date(2026, 10, 31), date(2026, 10, 16), date(2026, 10, 31)),
        (date(2026, 2, 20), date(2026, 2, 16), date(2026, 2, 28)),
        (date(2024, 2, 20), date(2024, 2, 16), date(2024, 2, 29)),
    ],
)
def test_fortnights(anchor, first, last):
    """Case 07."""
    assert resolve("fortnight", anchor=anchor).period == span(first, last)


@pytest.mark.parametrize(("anchor", "days"), [(date(2026, 2, 10), 28), (date(2026, 9, 10), 30), (date(2026, 10, 10), 31)])
def test_months(anchor, days):
    """Case 08."""
    result = resolve("month", anchor=anchor)

    assert (result.period.days, result.period.is_partial) == (days, False)
    assert resolve("month").period == span(date(2026, 11, 1), TODAY, True)


def test_custom():
    """Case 09."""
    result = resolve("custom", start=date(2026, 11, 3), end=date(2026, 11, 12))

    assert result.period == span(date(2026, 11, 3), date(2026, 11, 12))
    assert result.comparison == span(date(2026, 10, 24), date(2026, 11, 2))


def test_the_comparison_of_a_period_in_progress():
    """Case 10: the same first days of the previous civil period (decision 71)."""
    tuesday = date(2026, 11, 17)
    week = resolve("week", today=tuesday)
    fortnight = resolve("fortnight", today=tuesday)
    month = resolve("month", today=tuesday)
    after_february = resolve("month", today=date(2026, 3, 30))
    after_short = resolve("fortnight", today=date(2026, 3, 14))  # 14 days after a fortnight of 13

    assert week.comparison == span(date(2026, 11, 9), date(2026, 11, 10))
    assert fortnight.comparison == span(date(2026, 11, 1), date(2026, 11, 2))
    assert month.comparison == span(date(2026, 10, 1), date(2026, 10, 17))
    assert after_february.comparison == span(date(2026, 2, 1), date(2026, 2, 28))
    assert after_short.period == span(date(2026, 3, 1), date(2026, 3, 14), True)
    assert after_short.comparison == span(date(2026, 2, 16), date(2026, 2, 28))


def test_custom_needs_both_ends_in_order():
    """Case 11."""
    invalid("start", mode="custom", end=date(2026, 11, 3))
    invalid("end", mode="custom", start=date(2026, 11, 3))
    invalid("start", mode="custom", start=date(2026, 11, 5), end=date(2026, 11, 3))


def test_the_length_and_the_end():
    """Case 12."""
    invalid("end", mode="custom", start=TODAY - timedelta(days=366), end=TODAY)
    invalid("end", mode="custom", start=TODAY, end=TODAY + timedelta(days=1))
    assert resolve("custom", start=TODAY - timedelta(days=365), end=TODAY).period.days == 366


@pytest.mark.parametrize("mode", ["day", "week", "fortnight", "month"])
def test_an_anchor_after_today(mode):
    """Case 13."""
    invalid("anchor", mode=mode, anchor=TODAY + timedelta(days=1))


def test_parameters_of_other_modes_are_ignored():
    """Case 14."""
    week = resolve("week", start=date(2026, 1, 1), end=date(2027, 1, 1))
    custom = resolve("custom", start=date(2026, 11, 3), end=date(2026, 11, 4), anchor=date(2030, 1, 1))
    last = resolve("last_interval", anchor=date(2030, 1, 1))

    assert week.period == span(date(2026, 11, 16), TODAY, True)
    assert custom.period == span(date(2026, 11, 3), date(2026, 11, 4))
    assert last.period == span(date(2026, 11, 9), date(2026, 11, 15))


def test_the_cut_days_use_the_declared_day():
    """Case 15: a cut of 04/11 at 7 a.m. that closes 03/11 counts for 03/11; two cuts closing one day count once."""
    from src.modules.stock_count.services.closing_day import Cut

    zone = ZoneInfo("America/Sao_Paulo")
    cuts = [
        Cut(datetime(2026, 11, 4, 7, tzinfo=zone), date(2026, 11, 3)),
        Cut(datetime(2026, 11, 10, 22, tzinfo=zone), date(2026, 11, 10)),
        Cut(datetime(2026, 11, 11, 7, tzinfo=zone), date(2026, 11, 10)),
    ]
    days = [cut.closing_day for cut in keep_last_cut_per_day(cuts)]

    assert days == [date(2026, 11, 3), date(2026, 11, 10)]
    assert resolve(cut_days=days).period == span(date(2026, 11, 4), date(2026, 11, 10))


def test_the_day_turns_at_four():
    """Case 16."""
    zone = ZoneInfo("America/Sao_Paulo")

    assert operational_day(datetime(2026, 11, 18, 3, 59, tzinfo=zone)) == date(2026, 11, 17)
    assert operational_day(datetime(2026, 11, 18, 4, 0, tzinfo=zone)) == date(2026, 11, 18)


@pytest.mark.parametrize("params", [{"mode": "year"}, {"days": 3}])
def test_the_query_refuses_unknown_values(params):
    """Case 17."""
    with pytest.raises(ValidationError):
        PeriodQuery(**params)


def test_a_repeated_cut_day_never_makes_an_empty_window():
    """Case 18."""
    result = resolve(cut_days=[date(2026, 11, 1), date(2026, 11, 8), date(2026, 11, 8), date(2026, 11, 15)])

    assert result.comparison == span(date(2026, 11, 2), date(2026, 11, 8))


@pytest.mark.parametrize(
    "params",
    [
        {}, {"mode": "day"}, {"mode": "week"}, {"mode": "fortnight", "anchor": date(2026, 10, 20)},
        {"mode": "month", "anchor": date(2026, 2, 1)}, {"mode": "custom", "start": date(2026, 1, 1), "end": date(2026, 2, 1)},
    ],
)  # fmt: skip
def test_spans_are_ordered_and_comparisons_closed(params):
    """Cases 19 and 20."""
    result = resolve(**params)

    for item in (result.period, result.comparison):
        if item is not None:
            assert item.start <= item.end and item.days == (item.end - item.start).days + 1
    assert result.comparison is None or not result.comparison.is_partial


def test_a_week_anchored_on_a_sunday():
    """Case 21."""
    assert resolve("week", anchor=date(2026, 11, 15)).period == span(date(2026, 11, 9), date(2026, 11, 15))


def test_across_the_year():
    """Case 22."""
    january = resolve("month", today=date(2027, 1, 10))
    fortnight = resolve("fortnight", today=date(2027, 1, 10))

    assert january.comparison == span(date(2026, 12, 1), date(2026, 12, 10))
    assert fortnight.comparison == span(date(2026, 12, 16), date(2026, 12, 25))


def test_the_instants_of_a_day():
    """Case 36 (pure part): 03/12 runs from 07:00 UTC to 07:00 UTC of 04/12."""
    start_at, end_at = period_instants(date(2026, 12, 3), date(2026, 12, 3))

    assert (start_at, end_at) == (datetime(2026, 12, 3, 7, tzinfo=UTC), datetime(2026, 12, 4, 7, tzinfo=UTC))
