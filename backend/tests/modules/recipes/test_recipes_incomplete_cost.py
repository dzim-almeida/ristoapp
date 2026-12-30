"""A missing cost: no verdict on the recipe, out of the averages, and the new data of the list
(Tech-spec 31)."""

from decimal import Decimal

import pytest

from src.modules.recipes.database.model import RecipeShelfLife, RecipeType
from tests.modules.operational.conftest import API, device_cookie, make_device  # noqa: F401
from tests.modules.recipes.conftest import RECIPES_URL, error, item_ref
from tests.modules.recipes.test_recipe_costing import count_queries

pytestmark = pytest.mark.anyio

SUMMARY_URL = f"{RECIPES_URL}/summary"
COSTING_URL = f"{RECIPES_URL}/costing"

# What a missing cost would make look better than it is (review R1)
VERDICT = ("suggested_price", "profit", "margin_percent", "margin_band", "cmv_percent", "health")


@pytest.fixture
async def stock(make_item, add_balance) -> dict:
    """Beef with a cost (R$ 0.01/g), basil without any, water with an average cost of zero."""
    beef = await make_item(name="Contrafilé")
    await add_balance(beef, 100000)
    basil = await make_item(name="Manjericão")
    water = await make_item(name="Água Filtrada")
    await add_balance(water, 100000, Decimal("0"))
    return {"beef": beef, "basil": basil, "water": water}


async def _detail(client, headers, recipe) -> dict:
    response = await client.get(f"{RECIPES_URL}/{recipe.id}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def _rows(client, headers, **params) -> dict[str, dict]:
    response = await client.get(RECIPES_URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return {row["name"]: row for row in response.json()["data"]}


async def _summary(client, headers, **params) -> dict:
    response = await client.get(SUMMARY_URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_a_dish_with_a_missing_cost_has_no_verdict(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 01."""
    dish = await make_recipe("Bife ao Pesto", lines=[(stock["beef"], 200), (stock["basil"], 20)])

    data = await _detail(client, as_admin, dish)

    financials = data["financials"]
    assert data["missing_cost"] is True
    assert (financials["ingredients_cost"], financials["cost_per_portion"]) == ("2.00", "2.00")
    assert (financials["consolidated_cost"], financials["menu_price"]) == ("2.00", "42.00")
    assert {field: financials[field] for field in VERDICT} == dict.fromkeys(VERDICT)


async def test_a_missing_cost_inside_a_sub_recipe_counts(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 02."""
    pesto = await make_recipe("Pesto", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["basil"], 500)])
    dish = await make_recipe("Bife ao Pesto", lines=[(stock["beef"], 200), (item_ref(pesto), 30)])

    financials = (await _detail(client, as_admin, dish))["financials"]

    assert {field: financials[field] for field in VERDICT} == dict.fromkeys(VERDICT)


async def test_an_average_cost_of_zero_is_a_known_cost(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 03."""
    dish = await make_recipe("Água da Casa", lines=[(stock["water"], 300)], menu_price=Decimal("5.00"))

    data = await _detail(client, as_admin, dish)

    assert data["missing_cost"] is False
    assert (data["financials"]["health"], data["financials"]["cmv_percent"]) == ("profitable", "0.0")


def _preview(*lines) -> dict:
    return {
        "recipe_type": "final_dish",
        "items": [{"inventory_item_id": str(item.id), "unit": unit, "gross_quantity": "200"} for item, unit in lines],
        "portions": 1,
        "markup": "2.80",
        "menu_price": "42.00",
    }


async def test_preview_without_a_cost_and_with_it_again(client, as_admin, stock):
    """Tech-spec 31 · case 04."""
    missing = await client.post(COSTING_URL, json=_preview((stock["basil"], "g")), headers=as_admin)
    known = await client.post(COSTING_URL, json=_preview((stock["beef"], "g")), headers=as_admin)

    financials = missing.json()["data"]["financials"]
    assert {field: financials[field] for field in VERDICT} == dict.fromkeys(VERDICT)
    assert (financials["ingredients_cost"], financials["consolidated_cost_per_portion"]) == ("0.00", "0.00")
    financials = known.json()["data"]["financials"]
    assert (financials["health"], financials["suggested_price"], financials["cmv_percent"]) == (
        "profitable",
        "5.60",
        "4.8",
    )


async def test_a_line_in_another_unit_is_not_a_missing_cost(client, as_admin, stock):
    """Tech-spec 31 · case 05: a filling mistake, already shown on the line."""
    body = _preview((stock["beef"], "g"), (stock["basil"], "ml"))

    data = (await client.post(COSTING_URL, json=body, headers=as_admin)).json()["data"]

    assert data["items"][1] == {
        "inventory_item_id": str(stock["basil"].id),
        "cost": None,
        "missing_cost": False,
        "sub_recipe_id": None,
    }
    assert data["financials"]["health"] == "profitable"


async def test_the_row_of_an_incomplete_dish(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 06."""
    await make_recipe("Bife ao Pesto", lines=[(stock["beef"], 200), (stock["basil"], 20)])

    row = (await _rows(client, as_admin))["Bife ao Pesto"]

    assert (row["cmv_percent"], row["health"], row["missing_cost"]) == (None, None, True)
    assert (row["cost_per_portion"], row["consolidated_cost"], row["menu_price"]) == ("2.00", "2.00", "42.00")


async def test_the_incomplete_filter(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 07."""
    for index in range(3):
        await make_recipe(f"Incompleto {index}", lines=[(stock["basil"], 20)])
    await make_recipe("Completo", lines=[(stock["beef"], 200)])
    await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["basil"], 20)])

    response = await client.get(
        RECIPES_URL, params={"health": "incomplete", "page_size": 2, "page": 2}, headers=as_admin
    )

    body = response.json()
    assert [row["name"] for row in body["data"]] == ["Incompleto 2"]
    assert (body["meta"]["total_items"], body["meta"]["total_pages"]) == (3, 2)
    assert list(await _rows(client, as_admin, health="profitable")) == ["Completo"]


async def test_the_averages_leave_the_incomplete_out(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 08."""
    await make_recipe("Bife A", lines=[(stock["beef"], 420)], menu_price=Decimal("42.00"))  # 4.20: CMV 10%
    await make_recipe("Bife B", lines=[(stock["beef"], 840)], menu_price=Decimal("42.00"))  # 8.40: CMV 20%
    await make_recipe("Pesto", lines=[(stock["basil"], 20)])

    data = await _summary(client, as_admin)

    assert (data["average_cmv_percent"], data["average_profit"], data["incomplete_cost"]) == ("15.0", "35.70", 1)


async def test_only_incomplete_dishes_have_no_average(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 08."""
    await make_recipe("Pesto", lines=[(stock["basil"], 20)])

    data = await _summary(client, as_admin, recipe_type="final_dish")

    assert (data["average_cmv_percent"], data["average_profit"], data["incomplete_cost"]) == (None, None, 1)


async def test_the_incomplete_sub_recipes_of_the_summary(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 09."""
    await make_recipe("Pesto", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["basil"], 20)])
    await make_recipe("Caldo", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["beef"], 20)])
    await make_recipe("Antigo", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["basil"], 20)], is_active=False)
    await make_recipe("Prato", lines=[(stock["basil"], 20)])

    assert (await _summary(client, as_admin, recipe_type="sub_recipe"))["incomplete_cost"] == 1
    assert (await _summary(client, as_admin, recipe_type="final_dish"))["incomplete_cost"] == 1
    assert (await _summary(client, as_admin))["incomplete_cost"] == 2


async def test_the_sub_recipe_row(client, as_admin, make_recipe, stock):
    """Tech-spec 31 · case 10."""
    sauce = await make_recipe(
        "Caldo",
        recipe_type=RecipeType.SUB_RECIPE,
        lines=[(stock["beef"], 1000)],
        labor_cost=Decimal("5.00"),
        losses_cost=Decimal("2.00"),
    )

    row = (await _rows(client, as_admin))["Caldo"]
    detail = await _detail(client, as_admin, sauce)
    by_item = await client.get(f"{RECIPES_URL}/by-item/{sauce.inventory_item_id}", headers=as_admin)

    assert (row["consolidated_cost"], row["yield_quantity"], row["yield_unit"]) == ("17.00", "2.500", "kg")
    assert row["cost_per_unit"] == "6.8000"
    # The same number on the card and on the item of the inventory
    assert detail["financials"]["cost_per_unit"] == by_item.json()["data"]["cost_per_unit"] == row["cost_per_unit"]


async def test_shelf_lives_on_the_rows(
    client, as_admin, db_session, company_a, make_recipe, make_conservation_mode, stock
):
    """Tech-spec 31 · case 11."""
    frozen = await make_conservation_mode(name="Congelado", default_hours=720, max_hours=None)
    base = await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["beef"], 100)])
    db_session.add(
        RecipeShelfLife(
            company_id=company_a.id,
            recipe_id=base.id,
            conservation_mode_id=frozen.id,
            position=1,
            shelf_life_hours=720,
        )
    )
    await db_session.flush()
    await make_recipe("Sem Prazo", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False)
    await make_recipe("Prato", lines=[(stock["beef"], 100)])

    rows = await _rows(client, as_admin)

    assert rows["Base"]["shelf_lives"] == [
        {"name": "Refrigerado", "shelf_life": {"value": 3, "unit": "days", "hours": 72}},
        {"name": "Congelado", "shelf_life": {"value": 30, "unit": "days", "hours": 720}},
    ]
    assert (rows["Sem Prazo"]["shelf_lives"], rows["Sem Prazo"]["has_shelf_life"]) == ([], False)
    assert (rows["Prato"]["shelf_lives"], rows["Prato"]["has_shelf_life"]) == (None, None)
    assert rows["Base"]["has_shelf_life"] is True


async def test_the_cook_gets_no_value_in_the_list(client, as_cook, make_recipe, stock):
    """Tech-spec 31 · case 12."""
    await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["beef"], 100)])

    row = (await _rows(client, as_cook))["Base"]
    summary = await _summary(client, as_cook, recipe_type="sub_recipe")
    response = await client.get(RECIPES_URL, params={"health": "incomplete"}, headers=as_cook)

    assert (row["consolidated_cost"], row["cost_per_unit"], row["cost_per_portion"]) == (None, None, None)
    assert (row["yield_quantity"], row["yield_unit"]) == ("2.500", "kg")
    assert row["shelf_lives"][0]["name"] == "Refrigerado"
    assert summary["incomplete_cost"] is None
    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_the_device_gets_no_value_in_the_list(client, make_device, make_recipe, stock):  # noqa: F811
    """Tech-spec 31 · case 13."""
    _, token = await make_device()
    await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["beef"], 100)])

    response = await client.get(f"{API}/recipes/recipes", headers=device_cookie(token))

    assert response.status_code == 200, response.text
    [row] = response.json()["data"]
    assert (row["consolidated_cost"], row["cost_per_unit"], row["cost_per_portion"]) == (None, None, None)
    assert (row["yield_quantity"], row["yield_unit"], row["shelf_lives"][0]["name"]) == ("2.500", "kg", "Refrigerado")


async def test_another_company_is_not_listed_nor_counted(
    client, as_admin_b, make_recipe, make_item, make_category, company_b, stock
):
    """Tech-spec 31 · case 14."""
    await make_recipe("Pesto", lines=[(stock["basil"], 20)])
    await make_recipe("Pesto Base", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["basil"], 20)])

    assert await _rows(client, as_admin_b) == {}
    assert await _rows(client, as_admin_b, health="incomplete") == {}
    assert (await _summary(client, as_admin_b))["incomplete_cost"] == 0


async def test_the_list_queries_do_not_grow_with_the_rows(client, as_admin, db_session, make_recipe, stock):
    """Tech-spec 31 · case 15."""
    await make_recipe("Base 00", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["beef"], 100)])
    with count_queries(db_session) as one:
        await _rows(client, as_admin)
    for index in range(1, 20):
        await make_recipe(f"Base {index:02d}", recipe_type=RecipeType.SUB_RECIPE, lines=[(stock["beef"], 100)])

    with count_queries(db_session) as twenty:
        assert len(await _rows(client, as_admin)) == 20

    assert len(twenty) == len(one)
