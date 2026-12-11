"""Expected dates of a routine (decision 19), without database (Stock-Count 03 §6.1)."""

import calendar
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from src.modules.stock_count.database.model import Frequency

BIWEEKLY_DAYS = 14


def _monthly(month_day: int, date_from: date, date_to: date) -> list[date]:
    """The day of each month, or the month's last day when it is shorter."""
    result: list[date] = []
    year, month = date_from.year, date_from.month
    while (year, month) <= (date_to.year, date_to.month):
        day = min(month_day, calendar.monthrange(year, month)[1])
        result.append(date(year, month, day))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return [value for value in result if date_from <= value <= date_to]


def occurrences(
    *,
    frequency: Frequency | str,
    starts_on: date,
    weekdays: Sequence[int] | None,
    month_day: int | None,
    date_from: date,
    date_to: date,
) -> list[date]:
    """Expected dates in [date_from, date_to], never before starts_on, ascending."""
    frequency = Frequency(frequency)
    if frequency is Frequency.WEEKLY and not weekdays:
        raise ValueError("weekly routines need weekdays")
    if frequency is Frequency.MONTHLY and month_day is None:
        raise ValueError("monthly routines need a month day")
    start = max(starts_on, date_from)
    if start > date_to:
        return []
    if frequency is Frequency.MONTHLY:
        return _monthly(month_day, start, date_to)
    days = (start + timedelta(days=offset) for offset in range((date_to - start).days + 1))
    if frequency is Frequency.DAILY:
        return list(days)
    if frequency is Frequency.WEEKLY:
        wanted = set(weekdays)
        return [day for day in days if day.isoweekday() in wanted]
    return [day for day in days if (day - starts_on).days % BIWEEKLY_DAYS == 0]


def local_today(timezone: str, now: datetime | None = None) -> date:
    """The date in the given IANA time zone (`now` defaults to the UTC clock)."""
    return (now or datetime.now(UTC)).astimezone(ZoneInfo(timezone)).date()
