"""GET /recipes/summary: the cards of the panel (Tech-spec 04 §4.2)."""

import pytest

from src.modules.recipes.database.model import RecipeType

pytestmark = pytest.mark.anyio

URL = "/api/v1/recipes/recipes/summary"


async def test_a_company_without_recipes(client, as_admin):
    """Tech-spec 04 · case 18."""
    response = await client.get(URL, headers=as_admin)

    assert response.json()["data"] == {
        "total_recipes": 0, "average_cmv_percent": None, "average_profit": None,
        "without_shelf_life": 0, "incomplete_cost": 0, "counts": {"final_dish": 0, "sub_recipe": 0},
    }  # fmt: skip


async def test_the_base_scenario(client, as_admin, panel):
    """Tech-spec 04 · case 19: Pizza (CMV 20.2, profit 27.03) and Carpaccio (35.6, 33.50)."""
    response = await client.get(URL, headers=as_admin)

    assert response.json()["data"] == {
        "total_recipes": 3,
        "average_cmv_percent": "27.9",
        "average_profit": "30.27",  # (27.03 + 33.50) / 2 = 30.265
        "without_shelf_life": 0,
        "incomplete_cost": 0,
        "counts": {"final_dish": 3, "sub_recipe": 1},
    }


async def test_only_sub_recipes(client, as_admin, make_recipe):
    """Tech-spec 04 · case 20."""
    await make_recipe("Base A", recipe_type=RecipeType.SUB_RECIPE)
    await make_recipe("Base B", recipe_type=RecipeType.SUB_RECIPE)

    response = await client.get(URL, headers=as_admin)

    assert response.json()["data"] == {
        "total_recipes": 2, "average_cmv_percent": None, "average_profit": None,
        "without_shelf_life": 0, "incomplete_cost": 0, "counts": {"final_dish": 0, "sub_recipe": 2},
    }  # fmt: skip


async def test_the_cook(client, as_cook, panel):
    """Tech-spec 04 · case 21."""
    response = await client.get(URL, headers=as_cook)

    assert response.json()["data"] == {
        "total_recipes": 3, "average_cmv_percent": None, "average_profit": None,
        "without_shelf_life": 0, "incomplete_cost": None, "counts": {"final_dish": 3, "sub_recipe": 1},
    }  # fmt: skip


async def test_the_summary_takes_no_parameter(client, as_admin):
    """Tech-spec 04 · case 22."""
    response = await client.get(URL, params={"search": "pizza"}, headers=as_admin)

    assert response.status_code == 422
