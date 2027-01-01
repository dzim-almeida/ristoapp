"""The price of each item, now and before (Dashboard 05 §10, cases 01 to 05, 11 and 12). Pure."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal as D

import pytest

from src.modules.dashboard.schemas.common import PeriodKind
from src.modules.dashboard.services.prices import before_period, bought_by_item, comparison_of, price_rows
from src.modules.dashboard.services.timeline import build_timeline, select_period
from tests.modules.dashboard.purchase_rows import bought, last, stock_item
from tests.modules.dashboard.readings import closing

BEEF, CHEESE, TOMATO = stock_item("Filé mignon"), stock_item("Muçarela"), stock_item("Tomate")
ITEMS = {item.id: item for item in (BEEF, CHEESE, TOMATO)}


def rows(now, previous=(), older=()):
    return price_rows(bought_by_item(now), before_period(previous, older), ITEMS)


def shown(row) -> tuple:
    return row.item.name, str(row.previous_price), str(row.price), str(row.change_percent), str(row.difference)


def test_the_three_items_of_the_specification():
    """Case 01."""
    found = rows(
        [bought(TOMATO, 95, "8.10"), bought(CHEESE, 40, "39"), bought(CHEESE, 20, "36"), bought(BEEF, 84, "67")],
        [bought(TOMATO, 10, "6.20"), bought(CHEESE, 7, "34.50"), bought(BEEF, 3, "62")],
    )

    assert [shown(row) for row in found] == [
        ("Filé mignon", "62.0000", "67.0000", "8.1", "420.00"), ("Muçarela", "34.5000", "38.0000", "10.1", "210.00"),
        ("Tomate", "6.2000", "8.1000", "30.6", "180.50"),
    ]  # fmt: skip
    assert (found[0].unit, str(found[0].quantity), found[0].previous_date) == ("kg", "84.000", None)


def test_a_price_that_fell():
    """Case 02: the order is by the size of the difference."""
    found = rows([bought(BEEF, 10, "60"), bought(CHEESE, 1, "40")], [bought(BEEF, 1, "62"), bought(CHEESE, 1, "30")])

    assert [shown(row)[0::4] + (str(row.change_percent),) for row in found] == [
        ("Filé mignon", "-20.00", "-3.2"), ("Muçarela", "10.00", "33.3"),
    ]  # fmt: skip


def test_the_sum_over_the_sum():
    """Case 03: 30 kg at R$ 10 and 10 kg at R$ 20 are R$ 12,50 a kilo, not R$ 15."""
    [row] = rows([bought(BEEF, 30, 10, segment=2), bought(BEEF, 10, 20, segment=3)], [bought(BEEF, 1, 10)])

    assert (str(row.price), str(row.difference)) == ("12.5000", "100.00")


def test_without_a_purchase_in_the_previous_period():
    """Case 04: the latest one before, from any supplier; the first purchase of an item stays out."""
    older = [last(BEEF, 50, date(2026, 9, 1), supplier=uuid.uuid4()), last(BEEF, 60, date(2026, 9, 20)), last(CHEESE, 1, date(2026, 9, 2))]

    found = rows([bought(BEEF, 1, 66), bought(TOMATO, 1, 8), bought(CHEESE, 1, 31)], [bought(CHEESE, 1, 30)], older)

    assert [(row.item.name, str(row.previous_price), row.previous_date) for row in found] == [
        ("Filé mignon", "60.0000", date(2026, 9, 20)), ("Muçarela", "30.0000", None),
    ]  # fmt: skip


def test_the_same_price():
    """Case 05; and nothing to compare with a purchase for free."""
    assert rows([bought(BEEF, 3, 62), bought(CHEESE, 1, 5)], [bought(BEEF, 7, 62), bought(CHEESE, 1, 0)]) == []


def test_a_purchase_that_was_all_reversed():
    """No price: only the received value has it."""
    undone = bought(BEEF, 0, 1)

    assert bought_by_item([undone]) == {}
    assert D(0) == undone.priced_quantity


def comparison(period: PeriodKind, *days: str, **asked) -> dict:
    """What `comparison_of` fills, over complete counts on the days given."""
    timeline = build_timeline([closing(date.fromisoformat(day)) for day in days], datetime(2026, 12, 10, 15, tzinfo=UTC))
    found = comparison_of(select_period(timeline, period, **asked)).model_dump()
    return {name: value for name, value in found.items() if value}


@pytest.mark.parametrize(
    ("period", "days", "asked", "expected"),
    [
        (PeriodKind.MONTH, ("2026-10-05", "2026-10-26", "2026-11-09"), {"month": "2026-11"},
         {"kind": "previous_period", "first_month": "2026-10", "last_month": "2026-10"}),
        (PeriodKind.LAST_3_MONTHS, ("2026-05-05", "2026-05-26", "2026-08-09", "2026-08-20"), {},
         {"kind": "previous_period", "first_month": "2026-03", "last_month": "2026-05"}),
        (PeriodKind.YEAR, ("2025-10-05", "2025-10-26", "2026-11-09"), {"year": 2026}, {"kind": "previous_period", "year": 2025}),
        (PeriodKind.LAST_CYCLE, ("2026-10-05", "2026-10-26", "2026-11-09"), {}, {"kind": "previous_period", "cycles": 1}),
        (PeriodKind.LAST_CYCLE, ("2026-10-26", "2026-11-09"), {}, {"kind": "last_purchase", "before_day": date(2026, 10, 26)}),
        (PeriodKind.MONTH, ("2026-10-26", "2026-11-09"), {"month": "2026-11"}, {"kind": "last_purchase", "before_day": date(2026, 10, 26)}),
        (PeriodKind.OPEN, ("2026-10-26", "2026-11-09"), {}, {"kind": "last_cycle"}),
        (PeriodKind.OPEN, ("2026-11-09",), {}, {"kind": "last_purchase", "before_day": date(2026, 11, 9)}),
        (PeriodKind.OPEN, (), {}, {"kind": "previous_purchase"}),
    ],
)  # fmt: skip
def test_what_the_prices_are_compared_with(period, days, asked, expected):
    """Cases 11 and 12."""
    assert comparison(period, *days, **asked) == expected
