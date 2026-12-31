"""The CMV % and the band of any cost and price, for the dashboard (Tech-spec 39 §10)."""

from decimal import Decimal as D

import pytest

from src.modules.recipes.public import Health, dish_cmv, get_dish_financials
from tests.modules.inventory.conftest import with_cost  # noqa: F401


@pytest.mark.parametrize(
    ("cost", "price", "percent", "health"),
    [
        ("21.50", "61.90", "34.7", Health.BALANCED),
        ("38.00", "97.90", "38.8", Health.ALERT),
        ("27.40", "78.90", "34.7", Health.BALANCED),
        ("11.20", "39.00", "28.7", Health.BALANCED),
        ("8.10", "34.00", "23.8", Health.PROFITABLE),
    ],
)
def test_the_dishes_of_the_dashboard_example(cost, price, percent, health):
    """Case 01."""
    found = dish_cmv(D(cost), D(price))

    assert (str(found.percent), found.health) == (percent, health)


@pytest.mark.parametrize(
    ("cost", "health"),
    [("27.94", Health.PROFITABLE), ("27.95", Health.BALANCED), ("35.04", Health.BALANCED), ("35.05", Health.ALERT)],
)
def test_the_band_is_of_the_rounded_percent(cost, health):
    """Case 02 (Tech-spec 02 D2): 27.9, 28.0, 35.0 and 35.1."""
    assert dish_cmv(D(cost), D(100)).health is health


@pytest.mark.anyio
async def test_the_same_as_the_recipe(db_session, ctx, make_item, with_cost, make_recipe):  # noqa: F811
    """Case 03."""
    flour = await make_item(name="Farinha")
    await with_cost(flour, 10000, "0.0123")
    dish = await make_recipe("Pizza", lines=[(flour, 1170)])
    recipe = (await get_dish_financials(db_session, ctx, [dish.id]))[dish.id]

    found = dish_cmv(recipe.unit_cost, recipe.menu_price)

    assert (found.percent, found.health) == (recipe.cmv_percent, recipe.health)


@pytest.mark.parametrize("price", ["0", "-1"])
def test_a_price_is_needed(price):
    """Case 04."""
    with pytest.raises(ValueError, match="price above zero"):
        dish_cmv(D(10), D(price))
