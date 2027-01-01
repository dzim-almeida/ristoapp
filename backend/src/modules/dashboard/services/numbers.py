"""The numbers as the API answers them: money with 2 decimals and percents with 1, both from the exact value;
and the page of a list ordered in memory."""

from collections.abc import Iterable, Sequence
from decimal import ROUND_HALF_UP, Decimal

from src.core.schemas import PaginationParams

ZERO = Decimal(0)
_CENTS = Decimal("0.01")
_TENTH = Decimal("0.1")


def money(value: Decimal) -> Decimal:
    return value.quantize(_CENTS, rounding=ROUND_HALF_UP) + ZERO  # never "-0.00"


def total(values: Iterable[Decimal]) -> Decimal:
    return sum(values, ZERO)


def percent(part: Decimal, whole: Decimal) -> Decimal | None:
    """None over nothing or over a negative: a share of it means nothing."""
    if whole <= 0:
        return None
    return (part / whole * 100).quantize(_TENTH, rounding=ROUND_HALF_UP) + ZERO


def page_of[T](rows: Sequence[T], query: PaginationParams) -> Sequence[T]:
    return rows[query.offset : query.offset + query.page_size]
