"""Shelf lives of a sub-recipe (Tech-spec 10; production decisions 52, 53, 56 and 90)."""

import pytest

from src.modules.recipes.database.model import RecipeType
from src.modules.recipes.services.shelf_lives import conservation_mode_usage
from tests.modules.recipes.conftest import RECIPES_URL, error, pizza_body, sauce_body, shelf_life_line

pytestmark = pytest.mark.anyio

MODES_URL = "/api/v1/inventory/conservation-modes"


@pytest.fixture
async def modes(make_conservation_mode, ingredients) -> dict:
    """The mode of the sauce bodies (until 120 h) plus two more of company A."""
    return {
        "cold": ingredients["mode"],
        "frozen": await make_conservation_mode(name="Congelado", temperature_range="−18 °C", default_hours=720, max_hours=None),
        "hot": await make_conservation_mode(name="Quente", temperature_range="acima de 60 °C", default_hours=4, max_hours=6),
    }


async def _create(client, headers, body) -> dict:
    response = await client.post(RECIPES_URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def test_create_with_two_modes_keeps_the_order(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 01."""
    body = sauce_body(
        recipe_category.id,
        ingredients,
        shelf_lives=[shelf_life_line(modes["frozen"], 30, "days"), shelf_life_line(modes["hot"], 5, "hours")],
    )

    data = await _create(client, as_admin, body)

    assert [(line["name"], line["shelf_life"]) for line in data["shelf_lives"]] == [
        ("Congelado", {"value": 30, "unit": "days", "hours": 720}),
        ("Quente", {"value": 5, "unit": "hours", "hours": 5}),
    ]


async def test_create_without_shelf_lives_is_refused(client, as_admin, recipe_category, ingredients):
    """Tech-spec 10 · case 02."""
    body = sauce_body(recipe_category.id, ingredients)
    del body["shelf_lives"]

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("SHELF_LIFE_REQUIRED", "shelf_lives")


async def test_empty_list_is_a_validation_error(client, as_admin, recipe_category, ingredients):
    """Tech-spec 10 · case 03."""
    response = await client.post(
        RECIPES_URL, json=sauce_body(recipe_category.id, ingredients, shelf_lives=[]), headers=as_admin
    )

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_final_dish_with_shelf_lives_is_refused(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 04."""
    body = pizza_body(
        recipe_category.id, ingredients["tomato"].id, ingredients["mozzarella"].id, shelf_lives=[shelf_life_line(modes["cold"])]
    )

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_mode_of_another_company_is_not_found_on_the_line(
    client, as_admin, recipe_category, ingredients, make_conservation_mode, company_b, modes
):
    """Tech-spec 10 · case 05."""
    theirs = await make_conservation_mode(company_b, name="Deles")
    body = sauce_body(
        recipe_category.id, ingredients, shelf_lives=[shelf_life_line(modes["cold"]), shelf_life_line(theirs)]
    )

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == (
        "CONSERVATION_MODE_NOT_FOUND",
        "shelf_lives.1.conservation_mode_id",
    )


async def test_inactive_mode_on_a_new_recipe_is_refused(client, as_admin, recipe_category, ingredients, make_conservation_mode):
    """Tech-spec 10 · case 06."""
    sleeping = await make_conservation_mode(name="Ambiente", is_active=False)

    response = await client.post(
        RECIPES_URL, json=sauce_body(recipe_category.id, ingredients, shelf_lives=[shelf_life_line(sleeping)]), headers=as_admin
    )

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == (
        "CONSERVATION_MODE_INACTIVE",
        "shelf_lives.0.conservation_mode_id",
    )


async def test_repeated_mode_is_refused(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 07."""
    body = sauce_body(
        recipe_category.id, ingredients, shelf_lives=[shelf_life_line(modes["cold"]), shelf_life_line(modes["cold"], 2)]
    )

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert (error(response)["code"], error(response)["field"]) == (
        "DUPLICATE_CONSERVATION_MODE",
        "shelf_lives.1.conservation_mode_id",
    )


async def test_period_above_the_ceiling_is_refused(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 08."""
    body = sauce_body(recipe_category.id, ingredients, shelf_lives=[shelf_life_line(modes["hot"], 8, "hours")])

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response) | {"details": None} == {
        "code": "SHELF_LIFE_ABOVE_MAX",
        "message": "Acima do teto do modo (6 horas).",
        "field": "shelf_lives.0.value",
        "details": None,
    }


async def test_366_days_is_a_validation_error(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 09."""
    body = sauce_body(recipe_category.id, ingredients, shelf_lives=[shelf_life_line(modes["frozen"], 366, "days")])

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_editing_an_old_sub_recipe_without_shelf_lives_is_refused(client, as_admin, make_recipe):
    """Tech-spec 10 · case 10."""
    old = await make_recipe("Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False)

    response = await client.patch(f"{RECIPES_URL}/{old.id}", json={"description": "Novo texto"}, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "SHELF_LIFE_REQUIRED"
    detail = await client.get(f"{RECIPES_URL}/{old.id}", headers=as_admin)
    assert detail.json()["data"]["description"] is None  # nothing written


async def test_editing_an_old_sub_recipe_with_shelf_lives_saves_them(client, as_admin, make_recipe, modes):
    """Tech-spec 10 · case 11."""
    old = await make_recipe("Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False)

    response = await client.patch(
        f"{RECIPES_URL}/{old.id}",
        json={"description": "Novo", "shelf_lives": [shelf_life_line(modes["cold"], 2)]},
        headers=as_admin,
    )

    assert response.status_code == 200
    assert [line["shelf_life"]["hours"] for line in response.json()["data"]["shelf_lives"]] == [48]


async def test_editing_a_sub_recipe_with_shelf_lives_without_sending_keeps_them(
    client, as_admin, recipe_category, ingredients, modes
):
    """Tech-spec 10 · case 12."""
    created = await _create(client, as_admin, sauce_body(recipe_category.id, ingredients))

    response = await client.patch(f"{RECIPES_URL}/{created['id']}", json={"description": "Outro"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["shelf_lives"] == created["shelf_lives"]


async def test_replacing_the_whole_list_and_the_order_changes_the_default(
    client, as_admin, recipe_category, ingredients, modes
):
    """Tech-spec 10 · case 13."""
    body = sauce_body(
        recipe_category.id, ingredients, shelf_lives=[shelf_life_line(modes["cold"]), shelf_life_line(modes["frozen"], 30)]
    )
    created = await _create(client, as_admin, body)

    response = await client.patch(
        f"{RECIPES_URL}/{created['id']}",
        json={"shelf_lives": [shelf_life_line(modes["frozen"], 20), shelf_life_line(modes["cold"])]},
        headers=as_admin,
    )

    assert [line["name"] for line in response.json()["data"]["shelf_lives"]] == ["Congelado", "Refrigerado Teste"]
    assert response.json()["data"]["shelf_lives"][0]["shelf_life"]["value"] == 20


async def test_a_mode_inactivated_after_stays_accepted_on_edit(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 14 (D4)."""
    created = await _create(client, as_admin, sauce_body(recipe_category.id, ingredients))
    await client.patch(f"{MODES_URL}/{modes['cold'].id}/status", json={"is_active": False}, headers=as_admin)

    kept = await client.patch(
        f"{RECIPES_URL}/{created['id']}", json={"shelf_lives": [shelf_life_line(modes["cold"], 4)]}, headers=as_admin
    )
    other = await client.post(
        RECIPES_URL, json=sauce_body(recipe_category.id, ingredients, name="Outro Molho"), headers=as_admin
    )

    assert kept.status_code == 200
    assert kept.json()["data"]["shelf_lives"][0]["is_active"] is False
    assert error(other)["code"] == "CONSERVATION_MODE_INACTIVE"


async def test_status_of_an_old_sub_recipe_does_not_ask_for_a_shelf_life(client, as_admin, make_recipe):
    """Tech-spec 10 · case 15 (D3)."""
    old = await make_recipe("Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False)

    off = await client.patch(f"{RECIPES_URL}/{old.id}/status", json={"is_active": False}, headers=as_admin)
    on = await client.patch(f"{RECIPES_URL}/{old.id}/status", json={"is_active": True}, headers=as_admin)

    assert (off.status_code, on.status_code) == (200, 200)


async def test_cook_does_not_edit(client, as_cook, make_recipe, modes):
    """Tech-spec 10 · case 16."""
    recipe = await make_recipe("Caldo", recipe_type=RecipeType.SUB_RECIPE)

    response = await client.patch(
        f"{RECIPES_URL}/{recipe.id}", json={"shelf_lives": [shelf_life_line(modes["cold"])]}, headers=as_cook
    )

    assert response.status_code == 403


async def test_list_has_shelf_life_true_false_and_null(client, as_admin, make_recipe):
    """Tech-spec 10 · case 17."""
    await make_recipe("Caldo Novo", recipe_type=RecipeType.SUB_RECIPE)
    await make_recipe("Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False)
    await make_recipe("Prato")

    response = await client.get(RECIPES_URL, headers=as_admin)

    assert {row["name"]: row["has_shelf_life"] for row in response.json()["data"]} == {
        "Caldo Antigo": False,
        "Caldo Novo": True,
        "Prato": None,
    }


async def test_detail_brings_the_mode_as_it_is_now(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 18."""
    created = await _create(client, as_admin, sauce_body(recipe_category.id, ingredients))
    await client.patch(
        f"{MODES_URL}/{modes['cold'].id}",
        json={"name": "Geladeira", "temperature_range": "0 a 4 °C", "max_shelf_life": {"value": 4, "unit": "days"}},
        headers=as_admin,
    )
    await client.patch(f"{MODES_URL}/{modes['cold'].id}/status", json={"is_active": False}, headers=as_admin)

    data = (await client.get(f"{RECIPES_URL}/{created['id']}", headers=as_admin)).json()["data"]

    assert data["shelf_lives"] == [
        {
            "conservation_mode_id": str(modes["cold"].id),
            "name": "Geladeira",
            "temperature_range": "0 a 4 °C",
            "is_active": False,
            "shelf_life": {"value": 3, "unit": "days", "hours": 72},
            "max_shelf_life": {"value": 4, "unit": "days", "hours": 96},
        }
    ]


async def test_final_dish_detail_has_an_empty_list(client, as_admin, make_recipe):
    """Tech-spec 10 §4.1."""
    dish = await make_recipe("Prato")

    data = (await client.get(f"{RECIPES_URL}/{dish.id}", headers=as_admin)).json()["data"]

    assert data["shelf_lives"] == []


async def test_usage_counts_recipes_and_lists_the_ones_above_a_ceiling(
    db_session, ctx, client, as_admin, recipe_category, ingredients, modes
):
    """Tech-spec 10 · case 19."""
    await _create(client, as_admin, sauce_body(recipe_category.id, ingredients, shelf_lives=[shelf_life_line(modes["cold"], 4)]))
    await _create(
        client, as_admin, sauce_body(recipe_category.id, ingredients, name="Caldo", shelf_lives=[shelf_life_line(modes["cold"], 2)])
    )

    usage = await conservation_mode_usage(db_session, ctx, modes["cold"].id, 72)
    unused = await conservation_mode_usage(db_session, ctx, modes["frozen"].id, None)

    assert (usage.in_use, usage.count, usage.above) == (True, 2, [("Molho Pomodoro", 96)])
    assert (unused.in_use, unused.count, unused.above) == (False, 0, [])


async def test_inventory_refuses_a_ceiling_below_a_real_recipe(client, as_admin, recipe_category, ingredients, modes):
    """Tech-spec 10 · case 20 (decision 90, through the check registered by main.py)."""
    await _create(client, as_admin, sauce_body(recipe_category.id, ingredients, shelf_lives=[shelf_life_line(modes["cold"], 4)]))

    lowered = await client.patch(
        f"{MODES_URL}/{modes['cold'].id}", json={"max_shelf_life": {"value": 3, "unit": "days"}}, headers=as_admin
    )
    listing = await client.get(MODES_URL, params={"search": "Refrigerado Teste"}, headers=as_admin)
    deleted = await client.delete(f"{MODES_URL}/{modes['cold'].id}", headers=as_admin)

    assert lowered.status_code == 409
    assert error(lowered)["code"] == "SHELF_LIFE_CEILING_BELOW_RECIPES"
    assert [detail["message"] for detail in error(lowered)["details"]] == ["Molho Pomodoro: 4 dias"]
    assert listing.json()["data"][0]["recipe_count"] == 1
    assert error(deleted)["code"] == "CONSERVATION_MODE_IN_USE"
