"""The rules of the "Insumos importantes", on pure functions (Purchasing 03 §10, cases 01 to 14).

An item stored in g and shown in kg unless the case says otherwise; `now` is fixed."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory.public import BaseUnit, ItemKind, StockItemInfo, StockLevel, Unit
from src.modules.purchasing.schemas.recommendations import RecommendationReason
from src.modules.purchasing.services.recommendations import display_numbers, evaluate
from src.modules.stock_count.public import ItemConsumption

NOW = datetime(2026, 12, 18, 12, tzinfo=UTC)
COVERAGE, BELOW_MIN = RecommendationReason.COVERAGE, RecommendationReason.BELOW_MIN


def item(balance: str, *, min_stock=None, max_stock=None, unit: Unit = Unit.KG, base: BaseUnit = BaseUnit.G) -> StockItemInfo:
    return StockItemInfo(
        id=uuid.uuid4(), name="Farinha", kind=ItemKind.RAW, unit=unit, base_unit=base, is_active=True, is_resale=False,
        category="Secos", correction_factor=Decimal("1.00"), balance=Decimal(balance), stock_level=next(iter(StockLevel)),
        min_stock=Decimal(min_stock) if min_stock is not None else None, max_stock=Decimal(max_stock) if max_stock is not None else None,
        average_cost=None, sku=None,
    )  # fmt: skip


def cycle(consumed: str = "14000", days: str = "14", cut_days_ago: str = "2") -> ItemConsumption:
    end = NOW - timedelta(days=float(cut_days_ago))
    return ItemConsumption(
        item_id=uuid.uuid4(), window_start=end - timedelta(days=float(days)), window_end=end, days=Decimal(days),
        consumed=Decimal(consumed), cycles=1, last_execution_id=uuid.uuid4(), last_execution_code="CT-0001",
    )  # fmt: skip


def test_the_item_enters_by_coverage():
    """Case 01: 14 kg in 14 days, cut 2 days ago, balance 6 kg."""
    result = evaluate(item("6000"), cycle(), NOW)

    numbers = display_numbers(result)
    assert result.reasons == [COVERAGE]
    assert (numbers.daily_consumption, numbers.projected_balance, numbers.coverage_days) == (Decimal("1.000"), Decimal("4.000"), Decimal("4.0"))


def test_a_coverage_of_exactly_seven_days_does_not_enter():
    """Case 02: strictly under."""
    assert evaluate(item("9000"), cycle(), NOW) is None


def test_a_balance_consumed_by_the_projection_is_zero_and_enters():
    """Case 03."""
    result = evaluate(item("1000"), cycle(), NOW)

    numbers = display_numbers(result)
    assert (numbers.projected_balance, numbers.coverage_days) == (Decimal("0.000"), Decimal("0.0"))


def test_no_consumption_stays_out_even_below_the_minimum():
    """Case 04."""
    assert evaluate(item("1000", min_stock="5000"), cycle("0"), NOW) is None


def test_a_net_surplus_stays_out():
    """Case 05."""
    assert evaluate(item("1000", min_stock="5000"), cycle("-2000"), NOW) is None


def test_only_below_the_minimum():
    """Case 06: coverage 10 days, projected balance under the minimum."""
    result = evaluate(item("12000", min_stock="11000"), cycle(), NOW)  # p = 10 kg, k = 10; min 11 kg

    assert result.reasons == [BELOW_MIN]


def test_both_reasons_in_order():
    """Case 07."""
    result = evaluate(item("5000", min_stock="4000"), cycle(), NOW)  # p = 3 kg, k = 3; min 4 kg

    assert result.reasons == [COVERAGE, BELOW_MIN]


@pytest.mark.parametrize("balance", ["16000", "18000"])
def test_the_projected_balance_at_or_over_the_maximum_stays_out(balance):
    """Case 08: p = 10 kg and p = 12 kg against a maximum of 10 kg, with coverage under 7 (3 kg/day, cut 2 days ago)."""
    result = evaluate(item(balance, max_stock="10000"), cycle("42000"), NOW)

    assert result is None
    assert evaluate(item(balance), cycle("42000"), NOW) is not None  # without the maximum it would enter


def test_the_maximum_below_the_projection_limits_nothing():
    """Case 09: p = 4 kg, maximum 10 kg."""
    assert evaluate(item("6000", max_stock="10000"), cycle(), NOW) is not None


def test_an_item_without_maximum_enters():
    """Case 10."""
    assert evaluate(item("6000"), cycle(), NOW).item.max_stock is None


def test_the_display_in_grams():
    """Case 11: shown in g, p = 2,301.5 g."""
    result = evaluate(item("2301.5", unit=Unit.G), cycle("14000", "14", "0"), NOW)  # 1,000 g/day, no days since the cut

    assert display_numbers(result).projected_balance == Decimal("2301.500")


def test_the_unit_item():
    """Case 12: `un`, 3 places."""
    result = evaluate(item("6", unit=Unit.UN, base=BaseUnit.UN), cycle("14", "14", "2"), NOW)  # 1 un/day, cut 2 days ago

    numbers = display_numbers(result)
    assert (numbers.daily_consumption, numbers.projected_balance) == (Decimal("1.000"), Decimal("4.000"))


def test_the_output_rounds_half_up():
    """Case 13: d = 0.0333... kg/day."""
    result = evaluate(item("100"), cycle("466.6667", "14", "0"), NOW)  # d = 33.3333 g/day

    numbers = display_numbers(result)
    assert numbers.daily_consumption == Decimal("0.033")
    assert numbers.coverage_days == Decimal("3.0")  # 100 g / 33.3333 g/day = 3.00000


def test_a_cut_ahead_of_the_clock_counts_as_now():
    """Case 14: e < 0 is treated as 0, the projected balance does not grow."""
    result = evaluate(item("6000"), cycle(cut_days_ago="-1"), NOW)

    assert display_numbers(result).projected_balance == Decimal("6.000")
