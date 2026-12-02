"""Pure costing arithmetic (Tech-spec 02 §6.4)."""

from decimal import Decimal

import pytest

from src.modules.recipes.costing import (
    Health,
    HealthBands,
    MarginBand,
    correction_factor_of,
    final_dish_financials,
    format_code,
    health_of,
    line_cost,
    margin_band_of,
    net_from_factor,
    sub_recipe_financials,
)

from src.modules.settings.constants import DEFAULT_PARAMETERS

D = Decimal
DEFAULT_BANDS = HealthBands.from_parameters(DEFAULT_PARAMETERS)


def test_final_dish_with_the_pdf_example():
    """Tech-spec 02 · case 07."""
    result = final_dish_financials(
        D("7.73"), portions=1, labor=D("3.50"), additional=D("1.80"), fees=D("1.20"), markup=D("2.80"), menu_price=D("42.00"),
        bands=DEFAULT_BANDS,
    )

    assert result.consolidated_cost == D("14.23")
    assert result.consolidated_cost_per_portion == D("14.23")
    assert result.suggested_price == D("39.84")
    assert result.profit == D("27.77")
    assert (result.margin_percent, result.margin_band) == (D("66.1"), MarginBand.TARGET)
    assert (result.cmv_percent, result.health) == (D("18.4"), Health.PROFITABLE)


def test_final_dish_with_four_portions():
    """Tech-spec 02 · case 08."""
    result = final_dish_financials(
        D("30.92"), portions=4, labor=D("3.50"), additional=D("1.80"), fees=D("1.20"), markup=D("2.80"), menu_price=D("42.00"),
        bands=DEFAULT_BANDS,
    )

    assert result.cost_per_portion == D("7.73")
    assert result.consolidated_cost == D("37.42")
    assert result.consolidated_cost_per_portion == D("9.36")  # half up from 9.355
    assert result.suggested_price == D("26.21")
    assert result.profit == D("32.64")
    assert result.cmv_percent == D("18.4")


@pytest.mark.parametrize(
    ("cmv", "expected"),
    [("27.9", Health.PROFITABLE), ("28.0", Health.BALANCED), ("35.0", Health.BALANCED), ("35.1", Health.ALERT)],
)
def test_health_bands(cmv, expected):
    """Tech-spec 02 · case 09; Tech-spec 17 · case 1 (default bands)."""
    assert health_of(D(cmv), DEFAULT_BANDS) == expected


@pytest.mark.parametrize(
    ("margin", "expected"),
    [
        ("19.9", MarginBand.CRITICAL),
        ("20.0", MarginBand.REGULAR),
        ("40.0", MarginBand.REGULAR),
        ("40.1", MarginBand.TARGET),
    ],
)
def test_margin_bands(margin, expected):
    """Tech-spec 02 · case 10; Tech-spec 17 · case 1 (default bands)."""
    assert margin_band_of(D(margin), DEFAULT_BANDS) == expected


def test_bands_of_the_company_change_the_result():
    """Tech-spec 17 · case 2."""
    bands = HealthBands(
        cmv_profitable_below=D("30"),
        cmv_alert_above=D("40"),
        margin_critical_below=D("10"),
        margin_target_above=D("70"),
    )

    assert health_of(D("35.0"), bands) == Health.BALANCED
    assert health_of(D("41.0"), bands) == Health.ALERT
    assert margin_band_of(D("63.4"), bands) == MarginBand.REGULAR


def test_sub_recipe_with_the_pomodoro_example():
    """Tech-spec 02 · case 11."""
    result = sub_recipe_financials(
        D("25.90"), portions=10, yield_quantity=D("2.5"), yield_base=D(2500), labor=D("5.00"), losses=D("0.00")
    )

    assert result.consolidated_cost == D("30.90")
    assert result.cost_per_unit == D("12.3600")
    assert result.cost_per_dose == D("3.09")
    assert result.cost_per_portion == D("2.59")
    assert result.ingredients_cost_per_unit == D("10.3600")
    assert result.unit_cost_base == D("0.01236000")


def test_line_cost():
    """Tech-spec 02 · case 12."""
    assert line_cost(D(200), None) == D("0.00")
    assert line_cost(D(200), D("0.01236")) == D("2.47")


@pytest.mark.parametrize(("number", "code"), [(1, "REC-001"), (42, "REC-042"), (999, "REC-999"), (1000, "REC-1000")])
def test_format_code(number, code):
    """Tech-spec 02 · case 13."""
    assert format_code(number) == code


def test_correction_factor_and_net():
    """Tech-spec 02 · case 14."""
    assert correction_factor_of(D("0.080"), D("0.070")) == D("1.1429")
    assert net_from_factor(D("2.000"), D("1.05")) == D("1.905")
