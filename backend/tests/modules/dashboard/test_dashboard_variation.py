"""The variation against the previous cycle (Dashboard 02 §10, cases 1 to 9). Pure."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.modules.dashboard.schemas.common import Direction, NoComparison
from src.modules.dashboard.schemas.financial import TopCard
from src.modules.dashboard.services.variation import compare, compare_losses, make_variation

D = Decimal


def test_a_rise():
    """Case 1."""
    variation = make_variation(D(120), D(100))

    assert (variation.change_percent, variation.direction, variation.difference) == (D("20.0"), Direction.UP, None)


def test_a_fall():
    """Case 2."""
    variation = make_variation(D(80), D(100))

    assert (variation.change_percent, variation.direction) == (D("-20.0"), Direction.DOWN)


def test_a_zero_base_gives_the_difference():
    """Case 3."""
    variation = make_variation(D(50), D(0))

    assert (variation.change_percent, variation.difference, variation.direction) == (None, D("50.00"), Direction.UP)


def test_equal_values_are_flat():
    """Case 4."""
    same = make_variation(D(70), D(70))
    zeros = make_variation(D(0), D(0))

    assert (same.direction, same.change_percent) == (Direction.FLAT, D("0.0"))
    assert (zeros.direction, zeros.change_percent, zeros.difference) == (Direction.FLAT, None, D("0.00"))


@pytest.mark.parametrize(("current", "previous", "expected"), [("133.33", "100", "33.3"), ("100.05", "100", "0.1"), ("100.04", "100", "0.0")])
def test_the_percent_has_one_place_rounded_half_up(current, previous, expected):
    """Case 5."""
    assert make_variation(D(current), D(previous)).change_percent == D(expected)


def test_a_negative_previous_uses_its_absolute_value():
    """Case 6: a CMV of -100 (a surplus) that goes to -50 rose by 50 %."""
    variation = make_variation(D(-50), D(-100))

    assert (variation.change_percent, variation.direction) == (D("50.0"), Direction.UP)


def test_the_variation_and_the_reason_never_come_together():
    """Case 7: the builder gives one of them, and the card refuses both or none."""
    with_previous = compare(D(10), D(5), None)
    without = compare(D(10), None, "first_cycle")

    assert (with_previous[0] is not None, with_previous[1]) == (True, None)
    assert (without[0], without[1]) == (None, NoComparison.FIRST_CYCLE)
    with pytest.raises(ValidationError):
        TopCard(value=D(1), variation=with_previous[0], no_comparison=NoComparison.FIRST_CYCLE)
    with pytest.raises(ValidationError):
        TopCard(value=D(1), variation=None, no_comparison=None)


def test_the_reason_without_a_previous_cycle():
    """Case 8."""
    assert compare(D(1), None, "first_cycle")[1] == NoComparison.FIRST_CYCLE
    assert compare(D(1), None, "not_adjacent")[1] == NoComparison.NOT_ADJACENT


@pytest.mark.parametrize(("current", "previous"), [(1, 0), (0, 2), (3, 4)])
@pytest.mark.parametrize("no_previous", ["first_cycle", "not_adjacent", None])
def test_losses_without_value_win_over_the_other_reasons(current, previous, no_previous):
    """Case 9: an old loss without a cost in either cycle; the previous one may even be missing."""
    result = compare_losses(D(5), D(4) if no_previous is None else None, without_value=current, previous_without_value=previous, no_previous=no_previous)

    assert result == (None, NoComparison.WITHOUT_VALUE)


def test_losses_with_nothing_missing_compare_normally():
    assert compare_losses(D(30), D(50), without_value=0, previous_without_value=0, no_previous=None)[0].change_percent == D("-40.0")
