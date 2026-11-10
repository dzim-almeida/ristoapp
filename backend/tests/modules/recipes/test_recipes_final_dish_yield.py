"""A final dish always yields 1 dish (Tech-spec 13; production review R7)."""

from decimal import Decimal

import pytest

from src.modules.recipes.database.model import Recipe
from tests.modules.recipes.conftest import RECIPES_URL, error, pizza_body

pytestmark = pytest.mark.anyio


def _pizza(recipe_category, ingredients, created_sauce, **overrides) -> dict:
    return pizza_body(recipe_category.id, created_sauce["inventory_item"]["id"], ingredients["mozzarella"].id, **overrides)


def _without_yield(body: dict) -> dict:
    return {key: value for key, value in body.items() if key not in ("yield_quantity", "yield_unit")}


async def test_a_dish_created_without_a_yield_gets_one_dish(client, as_admin, recipe_category, ingredients, created_sauce):
    """Tech-spec 13 · case 1."""
    response = await client.post(RECIPES_URL, json=_without_yield(_pizza(recipe_category, ingredients, created_sauce)), headers=as_admin)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert (data["yield_quantity"], data["yield_unit"]) == ("1.000", "un")


@pytest.mark.parametrize(
    ("overrides", "field"),
    [({"yield_quantity": "2.000", "yield_unit": "un"}, "yield_quantity"), ({"yield_quantity": "1.000", "yield_unit": "kg"}, "yield_unit")],
)
async def test_a_dish_with_another_yield_is_refused(client, as_admin, recipe_category, ingredients, created_sauce, overrides, field):
    """Tech-spec 13 · cases 2 and 3."""
    response = await client.post(RECIPES_URL, json=_pizza(recipe_category, ingredients, created_sauce, **overrides), headers=as_admin)

    assert response.status_code == 422, response.text
    assert (error(response)["code"], error(response)["field"]) == ("FINAL_DISH_YIELD_FIXED", field)
    assert error(response)["message"] == "Prato final rende sempre 1 prato."


async def test_a_dish_accepts_the_fixed_yield_and_refuses_another_on_update(client, as_admin, created_pizza, db_session):
    """Tech-spec 13 · cases 4 and 5."""
    url = f"{RECIPES_URL}/{created_pizza['id']}"

    same = await client.patch(url, json={"yield_quantity": "1.000", "yield_unit": "un"}, headers=as_admin)
    other = await client.patch(url, json={"yield_quantity": "0.450", "yield_unit": "kg"}, headers=as_admin)

    assert same.status_code == 200, same.text
    assert other.status_code == 422, other.text
    assert error(other)["code"] == "FINAL_DISH_YIELD_FIXED"
    recipe = await db_session.get(Recipe, created_pizza["id"])
    assert (recipe.yield_quantity, recipe.yield_unit, recipe.yield_base) == (Decimal(1), "un", Decimal(1))


async def test_an_old_dish_keeps_its_yield_until_someone_sends_one(client, as_admin, make_recipe):
    """Tech-spec 13 · decision 4 (P3b): dishes saved before the rule are not rewritten."""
    old = await make_recipe("Prato Antigo", yield_quantity=Decimal("0.450"), yield_unit="kg", yield_base=Decimal(450))

    response = await client.patch(f"{RECIPES_URL}/{old.id}", json={"portions": 2}, headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["yield_quantity"], data["yield_unit"], data["portions"]) == ("0.450", "kg", 2)


async def test_a_sub_recipe_still_yields_in_its_unit(client, as_admin, created_sauce):
    """Tech-spec 13 · case 7."""
    response = await client.patch(f"{RECIPES_URL}/{created_sauce['id']}", json={"yield_quantity": "2.000"}, headers=as_admin)

    assert response.status_code == 200, response.text
    assert (response.json()["data"]["yield_quantity"], response.json()["data"]["yield_unit"]) == ("2.000", "kg")


async def test_the_dish_of_another_company_is_not_found(client, as_admin_b, created_pizza):
    """Tech-spec 13 · case 8."""
    response = await client.patch(f"{RECIPES_URL}/{created_pizza['id']}", json={"yield_quantity": "1.000"}, headers=as_admin_b)

    assert response.status_code == 404
