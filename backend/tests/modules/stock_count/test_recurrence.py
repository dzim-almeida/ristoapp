"""The recurrence of the routines, without database (Stock-Count 03 §10, cases 01 to 14)."""

from datetime import UTC, date, datetime

import pytest

from src.modules.stock_count.database.model import Frequency
from src.modules.stock_count.services.recurrence import local_today, occurrences


def dates(frequency: Frequency, start: date, date_from: date, date_to: date, *, weekdays=None, month_day=None) -> list[date]:
    return occurrences(
        frequency=frequency, starts_on=start, weekdays=weekdays, month_day=month_day,
        date_from=date_from, date_to=date_to,
    )  # fmt: skip


def test_daily():
    """Case 01."""
    assert dates(Frequency.DAILY, date(2026, 11, 10), date(2026, 11, 8), date(2026, 11, 12)) == [
        date(2026, 11, 10), date(2026, 11, 11), date(2026, 11, 12),
    ]  # fmt: skip


def test_weekly_on_monday_and_thursday():
    """Case 02."""
    # 2026-11-23 is a Monday
    assert dates(Frequency.WEEKLY, date(2026, 11, 1), date(2026, 11, 23), date(2026, 11, 29), weekdays=[4, 1]) == [
        date(2026, 11, 23), date(2026, 11, 26),
    ]  # fmt: skip


def test_weekly_on_sundays():
    """Case 03."""
    result = dates(Frequency.WEEKLY, date(2026, 11, 1), date(2026, 11, 1), date(2026, 11, 30), weekdays=[7])

    assert result == [date(2026, 11, 1), date(2026, 11, 8), date(2026, 11, 15), date(2026, 11, 22), date(2026, 11, 29)]


def test_biweekly_from_the_anchor():
    """Case 04."""
    assert dates(Frequency.BIWEEKLY, date(2026, 11, 1), date(2026, 11, 1), date(2026, 12, 10)) == [
        date(2026, 11, 1), date(2026, 11, 15), date(2026, 11, 29),
    ]  # fmt: skip


def test_biweekly_before_the_anchor():
    """Case 05."""
    assert dates(Frequency.BIWEEKLY, date(2026, 11, 10), date(2026, 11, 1), date(2026, 11, 30)) == [
        date(2026, 11, 10), date(2026, 11, 24),
    ]  # fmt: skip


def test_monthly_on_the_15th():
    """Case 06."""
    assert dates(Frequency.MONTHLY, date(2026, 1, 1), date(2026, 9, 1), date(2026, 11, 30), month_day=15) == [
        date(2026, 9, 15), date(2026, 10, 15), date(2026, 11, 15),
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("date_from", "date_to", "expected"),
    [
        (date(2026, 4, 1), date(2026, 4, 30), date(2026, 4, 30)),
        (date(2028, 2, 1), date(2028, 2, 29), date(2028, 2, 29)),
        (date(2027, 2, 1), date(2027, 2, 28), date(2027, 2, 28)),
    ],
)
def test_monthly_on_a_day_the_month_lacks(date_from, date_to, expected):
    """Case 07."""
    assert dates(Frequency.MONTHLY, date(2026, 1, 1), date_from, date_to, month_day=31) == [expected]


def test_monthly_on_the_30th_of_a_long_month():
    """Case 08."""
    assert dates(Frequency.MONTHLY, date(2026, 1, 1), date(2026, 12, 1), date(2026, 12, 31), month_day=30) == [
        date(2026, 12, 30)
    ]


def test_empty_period():
    """Case 09."""
    assert dates(Frequency.DAILY, date(2026, 1, 1), date(2026, 11, 12), date(2026, 11, 8)) == []


def test_local_today_late_at_night_utc():
    """Case 10."""
    assert local_today("America/Sao_Paulo", datetime(2026, 3, 5, 1, 30, tzinfo=UTC)) == date(2026, 3, 4)


def test_local_today_at_noon_utc():
    """Case 11."""
    assert local_today("America/Sao_Paulo", datetime(2026, 3, 5, 12, 0, tzinfo=UTC)) == date(2026, 3, 5)


def test_monthly_across_the_new_year():
    """Case 12."""
    assert dates(Frequency.MONTHLY, date(2026, 1, 1), date(2026, 12, 1), date(2027, 1, 31), month_day=31) == [
        date(2026, 12, 31), date(2027, 1, 31),
    ]  # fmt: skip


def test_start_after_the_period():
    """Case 13."""
    assert dates(Frequency.DAILY, date(2027, 1, 1), date(2026, 11, 1), date(2026, 11, 30)) == []


def test_weekly_without_weekdays():
    """Case 14."""
    with pytest.raises(ValueError):
        dates(Frequency.WEEKLY, date(2026, 11, 1), date(2026, 11, 1), date(2026, 11, 30), weekdays=[])
    with pytest.raises(ValueError):
        dates(Frequency.MONTHLY, date(2026, 11, 1), date(2026, 11, 1), date(2026, 11, 30))
