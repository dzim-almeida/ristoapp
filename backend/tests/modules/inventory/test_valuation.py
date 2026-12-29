import uuid
from decimal import Decimal

import pytest

from src.modules.inventory.schemas.items import InitialCostRequest, StockLevel
from src.modules.inventory.valuation import (
    ReplayLine,
    entry_total,
    is_below_minimum,
    moving_average_after,
    replay_average,
    stock_level,
    stock_value,
    unit_cost,
)

D = Decimal


def test_moving_average_follows_the_plan_example():
    """Inventory 02 · case 08: 20 kg at 0.045/g, 9 kg out, 4 kg in for R$ 200."""
    initial = moving_average_after(D(0), None, D(20000), D("900.00"))
    after_entry = moving_average_after(D(11000), initial, D(4000), D("200.00"))

    assert str(initial) == "0.04500000"
    assert str(after_entry) == "0.04633333"
    assert str(stock_value(D(15000), after_entry)) == "695.00"


def test_entry_total_from_unit_price_or_total_value():
    """Inventory 02 · case 09."""
    by_price = entry_total(InitialCostRequest(unit_price="45.00"), D("1.537"))
    by_total = entry_total(InitialCostRequest(total_value="129.00"), D("10"))

    assert (str(by_price), str(by_total)) == ("69.17", "129.00")


def test_unit_cost_has_eight_places():
    """Inventory 02 · case 10."""
    assert str(unit_cost(D("129.00"), D(12000))) == "0.01075000"


@pytest.mark.parametrize(("balance", "average"), [(D(0), D("0.05")), (D(500), None)])
def test_moving_average_without_stock_or_cost_is_the_entry_cost(balance, average):
    """Inventory 02 · case 11."""
    assert moving_average_after(balance, average, D(4000), D("200.00")) == unit_cost(D("200.00"), D(4000))


@pytest.mark.parametrize(
    ("balance", "expected"),
    [
        (0, StockLevel.OUT_OF_STOCK),
        (1500, StockLevel.CRITICAL),
        (2500, StockLevel.CRITICAL),
        (2501, StockLevel.LOW),
        (4999, StockLevel.LOW),
        (5000, StockLevel.IDEAL),
        (30000, StockLevel.IDEAL),
        (30001, StockLevel.EXCESS),
    ],
)
def test_stock_level_bands(balance, expected):
    """Inventory 02 · case 12."""
    assert stock_level(D(balance), D(5000), D(30000)) is expected


def test_stock_level_with_zero_minimum_is_ideal():
    """Inventory 02 · case 13."""
    assert stock_level(D("0.5"), D(0), D(10)) is StockLevel.IDEAL


@pytest.mark.parametrize(("balance", "cost"), [(D(0), D("0.05")), (D(100), None)])
def test_stock_value_without_stock_or_cost_is_zero(balance, cost):
    """Inventory 02 · case 14."""
    assert str(stock_value(balance, cost)) == "0.00"


# --- replay_average (Transactions 04 §6.3) ----------------------------------------------------


def _line(movement_type: str, quantity: str, total: str | None, *, reversal_of=None, is_reversed=False) -> ReplayLine:
    return ReplayLine(
        id=uuid.uuid4(),
        movement_type=movement_type,
        quantity=D(quantity),
        total_value=D(total) if total is not None else None,
        reversal_of_id=reversal_of,
        is_reversed=is_reversed,
    )


def test_replay_without_the_skipped_entry_keeps_the_initial_cost():
    """Transactions 04 · case 21."""
    initial = _line("initial_balance", "45500", "4090.45")
    purchase = _line("purchase", "15000", "13485.00")

    assert replay_average([initial, purchase], skip=purchase.id) == D("0.08990000")


def test_a_pair_already_reversed_does_not_weigh():
    """Transactions 04 · case 22."""
    initial = _line("initial_balance", "45500", "4090.45")
    wrong = _line("purchase", "15000", "13485.00", is_reversed=True)
    reversal = _line("reversal", "-15000", "-13485.00", reversal_of=wrong.id)
    purchase = _line("purchase", "15000", "1500.00")
    outgoing = _line("production_use", "-10000", "-924.04")

    lines = [initial, wrong, reversal, purchase, outgoing]

    assert replay_average(lines, skip=outgoing.id) == moving_average_after(D(45500), D("0.0899"), D(15000), D("1500.00"))


def test_a_consumed_skipped_entry_lets_the_next_entry_set_the_cost():
    """Transactions 04 · case 23: the replay balance goes below zero, the next entry resets it."""
    initial = _line("initial_balance", "1000", "10.00")
    skipped = _line("purchase", "5000", "100.00")
    outgoing = _line("production_use", "-5500", "-90.00")
    later = _line("purchase", "6000", "180.00")

    assert replay_average([initial, skipped, outgoing, later], skip=skipped.id) == D("0.03000000")


def test_skipping_the_only_entry_with_cost_leaves_no_average():
    """Transactions 04 · case 24."""
    only = _line("purchase", "1000", "10.00")

    assert replay_average([only], skip=only.id) is None


def _sale_history() -> tuple[ReplayLine, ReplayLine, list[ReplayLine]]:
    """10 kg at R$ 0.01/g, two sale lines of 4 and 2 kg, then 6 kg for R$ 120.00."""
    initial = _line("initial_balance", "10000", "100.00")
    sale_a = _line("sale_consumption", "-4000", "-40.00")
    sale_b = _line("sale_consumption", "-2000", "-20.00")
    purchase = _line("purchase", "6000", "120.00")
    return sale_a, sale_b, [initial, sale_a, sale_b, purchase]


def test_replay_skips_a_set_of_lines():
    """Transactions 18 · case 16: the entry weighs on the balance without both outgoing lines."""
    sale_a, sale_b, lines = _sale_history()

    assert replay_average(lines, skip={sale_a.id, sale_b.id}) == D("0.01375000")


def test_replay_with_one_id_keeps_its_behaviour():
    """Transactions 18 · case 17."""
    sale_a, _, lines = _sale_history()

    assert replay_average(lines, skip=sale_a.id) == D("0.01428571")


@pytest.mark.parametrize(
    ("minimum", "maximum"), [(None, None), (None, D(1000)), (D(500), None)], ids=["both", "minimum", "maximum"]
)
def test_item_with_pending_limits_is_never_below_minimum(minimum, maximum):
    """Merge of the item import (Inventory 43) into F12: a pending limit is not a minimum."""
    assert is_below_minimum(D(0), minimum, maximum) is False


# --- replay_average with cost adjustments (Inventory 60 §6.3) ------------------------------------


def _adjustment(cost: str) -> ReplayLine:
    return ReplayLine(
        id=uuid.uuid4(), movement_type="cost_adjustment", quantity=D(0), total_value=D("-100.00"),
        reversal_of_id=None, is_reversed=False, unit_cost=D(cost),
    )  # fmt: skip


def test_replay_an_adjustment_sets_the_average_and_the_next_entry_weighs_from_it():
    """Inventory 60 · cases 9 and 10."""
    initial = _line("initial_balance", "10000", "500.00")
    adjustment = _adjustment("0.04")
    purchase = _line("purchase", "10000", "600.00")

    assert replay_average([initial, adjustment, purchase], skip=purchase.id) == D("0.04")
    assert replay_average([initial, purchase, adjustment], skip=purchase.id) == D("0.04")
    assert replay_average([initial, adjustment, purchase], skip=uuid.uuid4()) == D("0.05")


def test_replay_an_adjustment_without_stock_keeps_its_cost():
    """Inventory 60, decision 7: the cost an adjustment gives an item without stock."""
    adjustment = _adjustment("0.03")
    purchase = _line("purchase", "5000", "200.00")

    assert replay_average([adjustment, purchase], skip=purchase.id) == D("0.03")
    assert replay_average([_line("purchase", "5000", "200.00"), purchase], skip=purchase.id) == D("0.04")
    assert replay_average([purchase], skip=purchase.id) is None
