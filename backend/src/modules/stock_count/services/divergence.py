"""Divergence formulas (decision 29), pure, in the base unit (Stock-Count 06 §6.1).

No tolerance: any difference other than zero is a divergence. A missing cost is never zero
(decision 28): the value is None and stays out of the sums.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

CENTS = Decimal("0.01")
HUNDRED = Decimal(100)


def difference(physical_base: Decimal, expected_base: Decimal) -> Decimal:
    """Physical − expected."""
    return physical_base - expected_base


def percent(difference_base: Decimal, expected_base: Decimal) -> Decimal | None:
    """Difference over expected, in %, 2 places half up; None when nothing was expected."""
    if expected_base == 0:
        return None
    return (difference_base / expected_base * HUNDRED).quantize(CENTS, rounding=ROUND_HALF_UP)


def estimated_value(difference_base: Decimal, average_cost: Decimal | None) -> Decimal | None:
    """Difference × cost per base unit, in R$, 2 places half up; None without a cost."""
    if average_cost is None:
        return None
    return (difference_base * average_cost).quantize(CENTS, rounding=ROUND_HALF_UP)


def accuracy(counted: int, with_difference: int) -> Decimal | None:
    """Items without divergence over counted items, in %, 2 places; None without counted items."""
    if counted == 0:
        return None
    return (Decimal(counted - with_difference) / Decimal(counted) * HUNDRED).quantize(CENTS, rounding=ROUND_HALF_UP)


@dataclass(frozen=True, slots=True)
class Totals:
    shortage: Decimal  # sum of the negative values
    surplus: Decimal  # sum of the positive values
    net: Decimal


def totals(values: Iterable[Decimal]) -> Totals:
    """Shortages and surpluses apart, and the net (the caller leaves the items without cost out)."""
    values = list(values)
    shortage = sum((value for value in values if value < 0), Decimal("0.00"))
    surplus = sum((value for value in values if value > 0), Decimal("0.00"))
    return Totals(shortage=shortage, surplus=surplus, net=shortage + surplus)
