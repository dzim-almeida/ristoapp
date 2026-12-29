"""The divergence formulas, without database (Stock-Count 06 §10, cases 01 to 14)."""

from decimal import Decimal

from src.modules.stock_count.services.divergence import accuracy, difference, estimated_value, percent, totals


def test_difference():
    """Case 01."""
    assert difference(Decimal(8000), Decimal(10000)) == Decimal(-2000)
    assert difference(Decimal(13000), Decimal(12000)) == Decimal(1000)


def test_percent():
    """Case 02."""
    assert percent(Decimal(-2000), Decimal(10000)) == Decimal("-20.00")


def test_percent_without_expected():
    """Case 03."""
    assert percent(Decimal(500), Decimal(0)) is None


def test_percent_half_up():
    """Case 04."""
    assert percent(Decimal(1), Decimal(3)) == Decimal("33.33")
    assert percent(Decimal(1), Decimal(8)) == Decimal("12.50")
    assert percent(Decimal(-1), Decimal(8)) == Decimal("-12.50")


def test_value_of_a_shortage():
    """Case 05: R$ 80/kg is 0.08 per gram."""
    assert estimated_value(Decimal(-2000), Decimal("0.08")) == Decimal("-160.00")


def test_value_of_a_surplus():
    """Case 06."""
    assert estimated_value(Decimal(1000), Decimal("0.04")) == Decimal("40.00")


def test_value_without_cost():
    """Case 07."""
    assert estimated_value(Decimal(-1), None) is None


def test_value_with_eight_places():
    """Case 08."""
    assert estimated_value(Decimal(3), Decimal("0.00833333")) == Decimal("0.02")  # 0.02499999
    assert estimated_value(Decimal(3), Decimal("0.00833334")) == Decimal("0.03")  # 0.02500002
    assert estimated_value(Decimal(-3), Decimal("0.00833334")) == Decimal("-0.03")


def test_accuracy():
    """Case 09."""
    assert (accuracy(3, 2), accuracy(3, 0), accuracy(0, 0)) == (Decimal("33.33"), Decimal("100.00"), None)


def test_the_example_of_the_agreement():
    """Case 10: meat −160, cheese +40, rice 0."""
    result = totals([Decimal("-160.00"), Decimal("40.00"), Decimal("0.00")])

    assert (result.shortage, result.surplus, result.net) == (Decimal("-160.00"), Decimal("40.00"), Decimal("-120.00"))
    assert accuracy(3, 2) == Decimal("33.33")


def test_zero_difference():
    """Case 11."""
    assert difference(Decimal(500), Decimal(500)) == 0
    assert estimated_value(Decimal(0), Decimal("0.01")) == Decimal("0.00")


def test_a_tiny_difference_is_a_divergence():
    """Case 12: no tolerance."""
    assert difference(Decimal("1000.0001"), Decimal(1000)) != 0


def test_zero_cost_is_a_cost():
    """Case 13."""
    assert estimated_value(Decimal(-500), Decimal(0)) == Decimal("0.00")


def test_four_places_keep_their_precision():
    """Case 14."""
    assert difference(Decimal("1000.0005"), Decimal("999.9999")) == Decimal("0.0006")
    assert estimated_value(Decimal("0.0006"), Decimal("10000")) == Decimal("6.00")
