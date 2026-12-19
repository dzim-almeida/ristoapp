"""Calendar of the purchase lists (Purchasing 10 §10, cases 01 to 12): pure functions, no database."""

from datetime import UTC, date, datetime, timedelta

import pytest

from src.modules.purchasing.constants import CALENDAR_LOOKAHEAD_DAYS
from src.modules.purchasing.services.purchase_list_calendar import local_today, next_dates, occurrences

SIX_DAYS = {"date_from": date(2026, 12, 1), "date_to": date(2026, 12, 5)}


def test_daily_covers_every_day_of_the_range():
    """Case 01."""
    result = occurrences(frequency="daily", starts_on=date(2026, 12, 1), weekdays=None, month_day=None, **SIX_DAYS)

    assert result == [date(2026, 12, day) for day in range(1, 6)]


def test_weekly_never_starts_before_starts_on():
    """Case 02: Monday and Thursday, starting on a Wednesday (2026-12-02)."""
    result = occurrences(
        frequency="weekly", starts_on=date(2026, 12, 2), weekdays=[1, 4], month_day=None,
        date_from=date(2026, 12, 1), date_to=date(2026, 12, 14),
    )  # fmt: skip

    assert result[0] == date(2026, 12, 3)
    assert result == [date(2026, 12, 3), date(2026, 12, 7), date(2026, 12, 10), date(2026, 12, 14)]


def test_biweekly_counts_fourteen_days_from_starts_on():
    """Case 03."""
    result = occurrences(
        frequency="biweekly", starts_on=date(2026, 12, 1), weekdays=None, month_day=None,
        date_from=date(2026, 12, 1), date_to=date(2026, 12, 31),
    )  # fmt: skip

    assert result == [date(2026, 12, 1), date(2026, 12, 15), date(2026, 12, 29)]


def test_monthly_falls_on_the_last_day_of_a_shorter_month():
    """Case 04: day 31 in February 2027 and in April 2027."""
    february = occurrences(
        frequency="monthly", starts_on=date(2027, 1, 1), weekdays=None, month_day=31,
        date_from=date(2027, 2, 1), date_to=date(2027, 2, 28),
    )  # fmt: skip
    april = occurrences(
        frequency="monthly", starts_on=date(2027, 1, 1), weekdays=None, month_day=31,
        date_from=date(2027, 4, 1), date_to=date(2027, 4, 30),
    )  # fmt: skip

    assert (february, april) == ([date(2027, 2, 28)], [date(2027, 4, 30)])


def test_monthly_starting_after_the_day_waits_for_the_next_month():
    """Case 05: day 15 with starts_on on the 20th."""
    result = occurrences(
        frequency="monthly", starts_on=date(2026, 12, 20), weekdays=None, month_day=15,
        date_from=date(2026, 12, 1), date_to=date(2027, 1, 31),
    )  # fmt: skip

    assert result == [date(2027, 1, 15)]


def test_next_dates_starts_on_the_date_itself_when_it_is_one():
    """Case 06."""
    result = next_dates(
        frequency="weekly", starts_on=date(2026, 12, 1), weekdays=[1, 4], month_day=None, on_or_after=date(2026, 12, 7)
    )

    assert result[0] == date(2026, 12, 7)


def test_next_dates_returns_two_ascending_distinct_dates():
    """Case 07."""
    result = next_dates(
        frequency="daily", starts_on=date(2026, 12, 1), weekdays=None, month_day=None, on_or_after=date(2026, 12, 7), count=2
    )

    assert result == [date(2026, 12, 7), date(2026, 12, 8)]


def test_local_today_late_at_night_is_still_the_same_day_in_sao_paulo():
    """Case 08: 23:30 of 21/12 in São Paulo is 02:30 UTC of 22/12."""
    assert local_today("America/Sao_Paulo", datetime(2026, 12, 22, 2, 30, tzinfo=UTC)) == date(2026, 12, 21)


def test_local_today_just_after_midnight_is_the_next_day():
    """Case 09: 00:10 of 22/12 in São Paulo is 03:10 UTC."""
    assert local_today("America/Sao_Paulo", datetime(2026, 12, 22, 3, 10, tzinfo=UTC)) == date(2026, 12, 22)


@pytest.mark.parametrize(
    ("frequency", "weekdays", "month_day"), [("weekly", None, None), ("weekly", [], None), ("monthly", None, None)]
)
def test_a_calendar_without_its_day_is_an_error(frequency, weekdays, month_day):
    """Case 10."""
    with pytest.raises(ValueError):
        occurrences(
            frequency=frequency, starts_on=date(2026, 12, 1), weekdays=weekdays, month_day=month_day, **SIX_DAYS
        )


def test_monthly_day_29_in_a_leap_year_and_in_a_common_year():
    """Case 11."""
    leap = occurrences(
        frequency="monthly", starts_on=date(2028, 1, 1), weekdays=None, month_day=29,
        date_from=date(2028, 2, 1), date_to=date(2028, 2, 29),
    )  # fmt: skip
    common = occurrences(
        frequency="monthly", starts_on=date(2027, 1, 1), weekdays=None, month_day=29,
        date_from=date(2027, 2, 1), date_to=date(2027, 2, 28),
    )  # fmt: skip

    assert (leap, common) == ([date(2028, 2, 29)], [date(2027, 2, 28)])


@pytest.mark.parametrize(
    ("frequency", "weekdays", "month_day"),
    [("daily", None, None), ("weekly", [7], None), ("biweekly", None, None), ("monthly", None, 31)],
)
def test_next_dates_always_finds_two_dates_within_the_horizon(frequency, weekdays, month_day):
    """Case 12."""
    for offset in range(0, 800, 37):
        starts_on = date(2026, 12, 1) + timedelta(days=offset)
        result = next_dates(
            frequency=frequency, starts_on=starts_on, weekdays=weekdays, month_day=month_day, on_or_after=starts_on
        )
        assert len(result) == 2
        assert result[1] - starts_on <= timedelta(days=CALENDAR_LOOKAHEAD_DAYS)
