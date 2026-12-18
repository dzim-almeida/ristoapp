"""Daily consumption, projected balance and coverage of an item (Purchasing 02 §6.7b, formulas of
Purchasing 03 §6.2). Pure functions in the base unit, `Decimal`, no rounding here: the callers round
for the screen. Shared by the draft line and the recommendations."""

from datetime import datetime
from decimal import Decimal

_ZERO = Decimal(0)
_DAY_SECONDS = Decimal(86400)


def daily_consumption(consumed: Decimal, days: Decimal) -> Decimal:
    """d = consumed / days (the window is at least one day, Stock-Count 39 §6.1)."""
    return consumed / days


def days_since(now: datetime, window_end: datetime) -> Decimal:
    """e = now - the last cut, in days (instants: no time zone enters). Never negative: a cut ahead of the
    clock (a database clock ahead of the app's) counts as now, so the projection does not grow."""
    return max(_ZERO, Decimal(str((now - window_end).total_seconds())) / _DAY_SECONDS)


def projected_balance(balance: Decimal, daily: Decimal, elapsed_days: Decimal) -> Decimal:
    """p = max(0, balance - d × e)."""
    return max(_ZERO, balance - daily * elapsed_days)


def coverage_days(projected: Decimal, daily: Decimal) -> Decimal | None:
    """k = p / d; None with no consumption (d <= 0), never a division by zero."""
    if daily <= _ZERO:
        return None
    return projected / daily
