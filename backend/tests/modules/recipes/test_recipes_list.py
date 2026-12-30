"""GET /recipes: list, search and filters (Tech-spec 04 §4.1)."""

from decimal import Decimal

import pytest

from src.modules.recipes.database.model import RecipeType
from tests.modules.recipes.conftest import RECIPES_URL, error

pytestmark = pytest.mark.anyio

FIELDS = {
    "id",
    "code",
    "name",
    "recipe_type",
    "category",
    "is_active",
    "has_shelf_life",  # Tech-spec 10
    "cost_per_portion",
    "menu_price",
    "cmv_percent",
    "health",
    "missing_cost",
    "consolidated_cost",  # Tech-spec 31
    "yield_quantity",
    "yield_unit",
    "cost_per_unit",
    "shelf_lives",
}


async def _names(client, headers, **params) -> list[str]:
    response = await client.get(RECIPES_URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return [row["name"] for row in response.json()["data"]]


async def _row(client, headers, name: str) -> dict:
    data = (await client.get(RECIPES_URL, headers=headers)).json()["data"]
    return next(row for row in data if row["name"] == name)


async def test_list_without_filters(client, as_admin, panel):
    """Tech-spec 04 · case 01."""
    response = await client.get(RECIPES_URL, headers=as_admin)

    data = response.json()["data"]
    assert [row["name"] for row in data] == ["Carpaccio", "Molho Pomodoro", "Pizza", "Lasanha"]
    assert all(set(row) == FIELDS for row in data)


async def test_the_sauce_row(client, as_admin, panel):
    """Tech-spec 04 · case 02."""
    row = await _row(client, as_admin, "Molho Pomodoro")

    assert (row["menu_price"], row["cmv_percent"], row["health"]) == (None, None, None)
    assert row["cost_per_portion"] == "2.59"
    assert row["recipe_type"] == "sub_recipe"


async def test_the_pizza_row(client, as_admin, panel):
    """Tech-spec 04 · case 03."""
    row = await _row(client, as_admin, "Pizza")

    assert (row["cost_per_portion"], row["menu_price"], row["cmv_percent"], row["health"]) == (
        "8.47",
        "42.00",
        "20.2",
        "profitable",
    )
    assert row["category"]["name"] == "Massas"
    assert row["code"] == "REC-002"


async def test_search_by_name_and_by_ingredient(client, as_admin, panel):
    """Tech-spec 04 · case 04: the sauce by its name, the pizza by the item of the sauce."""
    assert await _names(client, as_admin, search="pomodoro") == ["Molho Pomodoro", "Pizza"]


async def test_search_by_an_ingredient_two_levels_down(client, as_admin, panel):
    """Tech-spec 04 · case 05: the tomato is inside the sauce."""
    assert await _names(client, as_admin, search="tomate") == ["Molho Pomodoro", "Pizza"]


async def test_search_by_category(client, as_admin, panel):
    """Tech-spec 04 · case 06."""
    assert await _names(client, as_admin, search="massas") == ["Pizza", "Lasanha"]


@pytest.mark.parametrize(("search", "expected"), [("PIZZA", ["Pizza"]), ("pízza", ["Pizza"]), ("%", [])])
async def test_search_is_normalized_and_literal(client, as_admin, panel, search, expected):
    """Tech-spec 04 · case 07."""
    assert await _names(client, as_admin, search=search) == expected


async def test_simple_filters(client, as_admin, panel):
    """Tech-spec 04 · case 08."""
    assert await _names(client, as_admin, category_id=str(panel["pasta"].id)) == ["Pizza", "Lasanha"]
    assert await _names(client, as_admin, recipe_type="sub_recipe") == ["Molho Pomodoro"]
    assert await _names(client, as_admin, status="inactive") == ["Lasanha"]


async def test_health_filter(client, as_admin, panel):
    """Tech-spec 04 · case 09."""
    assert await _names(client, as_admin, health="alert") == ["Carpaccio"]
    assert await _names(client, as_admin, health="balanced") == ["Lasanha"]


async def test_combined_filters(client, as_admin, panel):
    """Tech-spec 04 · case 10."""
    assert await _names(client, as_admin, health="profitable", status="active", search="pizza") == ["Pizza"]


async def _dishes(make_item, add_balance, make_recipe, count: int, *, menu_price: str) -> None:
    beef = await make_item(name="Contrafilé")
    await add_balance(beef, 100000, Decimal("0.1"))
    for index in range(count):
        await make_recipe(f"Prato {index:02d}", lines=[(beef, 185)], menu_price=Decimal(menu_price))


async def test_health_filter_pages_in_python(client, as_admin, make_item, add_balance, make_recipe):
    """Tech-spec 04 · case 11."""
    await _dishes(make_item, add_balance, make_recipe, 25, menu_price="40.00")  # 18.50 / 40 = 46.3%: alert
    await make_recipe("Água", menu_price=Decimal("5.00"))  # no line: profitable, out of the filter

    response = await client.get(RECIPES_URL, params={"health": "alert", "page_size": 10, "page": 3}, headers=as_admin)

    body = response.json()
    assert [row["name"] for row in body["data"]] == [f"Prato {index:02d}" for index in range(20, 25)]
    assert (body["meta"]["total_items"], body["meta"]["total_pages"]) == (25, 3)


async def test_pagination_without_health(client, as_admin, make_item, add_balance, make_recipe):
    """Tech-spec 04 · case 12."""
    await _dishes(make_item, add_balance, make_recipe, 25, menu_price="40.00")

    response = await client.get(RECIPES_URL, params={"page_size": 10, "page": 3}, headers=as_admin)

    body = response.json()
    assert [row["name"] for row in body["data"]] == [f"Prato {index:02d}" for index in range(20, 25)]
    assert (body["meta"]["total_items"], body["meta"]["total_pages"]) == (25, 3)


async def test_the_cook_sees_no_values(client, as_cook, panel):
    """Tech-spec 04 · case 13."""
    data = (await client.get(RECIPES_URL, headers=as_cook)).json()["data"]

    assert len(data) == 4
    for row in data:
        assert (row["cost_per_portion"], row["menu_price"], row["cmv_percent"], row["health"]) == (None, None, None, None)


async def test_the_cook_cannot_filter_by_health(client, as_cook, panel):
    """Tech-spec 04 · case 14."""
    response = await client.get(RECIPES_URL, params={"health": "alert"}, headers=as_cook)

    assert (response.status_code, error(response)["code"], error(response)["message"]) == (
        403,
        "FORBIDDEN_ROLE",
        "Operação não autorizada para o seu perfil de acesso.",
    )


@pytest.mark.parametrize("params", [{"status": "other"}, {"recipe_type": "x"}, {"color": "red"}])
async def test_invalid_parameters(client, as_admin, params):
    """Tech-spec 04 · case 15."""
    response = await client.get(RECIPES_URL, params=params, headers=as_admin)

    assert response.status_code == 422


async def test_another_company_never_shows(client, as_admin, panel, company_b, make_recipe):
    """Tech-spec 04 · case 16."""
    await make_recipe("Pizza", company=company_b)
    await make_recipe("Pizza B", company=company_b)

    assert await _names(client, as_admin, search="pizza") == ["Pizza"]
    assert len((await client.get(RECIPES_URL, headers=as_admin)).json()["data"]) == 4


async def test_missing_cost_on_the_row(client, as_admin, make_item, make_recipe):
    """Tech-spec 04 · case 17."""
    basil = await make_item(name="Manjericão")
    await make_recipe("Pesto", recipe_type=RecipeType.FINAL_DISH, lines=[(basil, 50)])

    row = await _row(client, as_admin, "Pesto")

    assert row["missing_cost"] is True
