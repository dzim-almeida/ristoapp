"""Indicative calendar of a purchase list (Purchasing 10 §6.4), without database.

A copy of the rule of the Contagem routines (`stock_count/services/recurrence.py`): the purchasing module
does not import another module's internals (backend-architecture.md §4.1), so the rule is repeated here
(D3). Nothing in the module depends on these dates: the list only says "Para hoje" and "Próxima compra"."""

import calendar
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from src.modules.purchasing.constants import CALENDAR_LOOKAHEAD_DAYS
from src.modules.purchasing.database.model import PurchaseListFrequency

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
    frequency: PurchaseListFrequency | str,
    starts_on: date,
    weekdays: Sequence[int] | None,
    month_day: int | None,
    date_from: date,
    date_to: date,
) -> list[date]:
    """Expected dates in [date_from, date_to], never before starts_on, ascending."""
    frequency = PurchaseListFrequency(frequency)
    if frequency is PurchaseListFrequency.WEEKLY and not weekdays:
        raise ValueError("weekly lists need weekdays")
    if frequency is PurchaseListFrequency.MONTHLY and month_day is None:
        raise ValueError("monthly lists need a month day")
    start = max(starts_on, date_from)
    if start > date_to:
        return []
    if frequency is PurchaseListFrequency.MONTHLY:
        return _monthly(month_day, start, date_to)
    days = (start + timedelta(days=offset) for offset in range((date_to - start).days + 1))
    if frequency is PurchaseListFrequency.DAILY:
        return list(days)
    if frequency is PurchaseListFrequency.WEEKLY:
        wanted = set(weekdays)
        return [day for day in days if day.isoweekday() in wanted]
    return [day for day in days if (day - starts_on).days % BIWEEKLY_DAYS == 0]


def next_dates(
    *,
    frequency: PurchaseListFrequency | str,
    starts_on: date,
    weekdays: Sequence[int] | None,
    month_day: int | None,
    on_or_after: date,
    count: int = 2,
) -> list[date]:
    """The first `count` expected dates >= max(on_or_after, starts_on), within CALENDAR_LOOKAHEAD_DAYS."""
    start = max(on_or_after, starts_on)
    found = occurrences(
        frequency=frequency,
        starts_on=starts_on,
        weekdays=weekdays,
        month_day=month_day,
        date_from=start,
        date_to=start + timedelta(days=CALENDAR_LOOKAHEAD_DAYS),
    )
    return found[:count]


def local_today(timezone: str, now: datetime | None = None) -> date:
    """The date in the given IANA time zone (`now` defaults to the UTC clock)."""
    return (now or datetime.now(UTC)).astimezone(ZoneInfo(timezone)).date()
