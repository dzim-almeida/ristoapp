"""POST /recipes/costing and GET /recipes/serving-containers (Tech-spec 03 §4.8)."""

import pytest
from sqlalchemy import func, select

from src.modules.recipes.database.model import Recipe
from tests.modules.recipes.conftest import RECIPES_URL, error

pytestmark = pytest.mark.anyio

COSTING_URL = f"{RECIPES_URL}/costing"


def _pizza_preview(reference, **overrides) -> dict:
    body = {
        "recipe_type": "final_dish",
        "items": [
            {"inventory_item_id": str(reference["sauce"].inventory_item_id), "unit": "kg", "gross_quantity": "0.200"},
            {"inventory_item_id": str(reference["mozzarella"].id), "unit": "g", "gross_quantity": "160"},
        ],
        "portions": 1,
        "labor_cost": "3.50",
        "additional_costs": "1.80",
        "other_fees": "1.20",
        "markup": "2.80",
        "menu_price": "42.00",
    }
    return body | overrides


async def test_preview_of_the_pizza(client, as_admin, db_session, company_a, reference):
    """Tech-spec 03 · case 44: the values of case 03, nothing written."""
    before = await db_session.scalar(select(func.count()).select_from(Recipe).where(Recipe.company_id == company_a.id))

    response = await client.post(COSTING_URL, json=_pizza_preview(reference), headers=as_admin)

    assert response.status_code == 200
    data = response.json()["data"]
    assert [line["cost"] for line in data["items"]] == ["2.47", "6.40"]
    assert data["items"][0]["sub_recipe_id"] == str(reference["sauce"].id)
    assert data["ingredients_cost"] == "8.87"
    assert data["financials"] == {
        "ingredients_cost": "8.87",
        "cost_per_portion": "8.87",
        "labor_cost": "3.50",
        "additional_costs": "1.80",
        "other_fees": "1.20",
        "consolidated_cost": "15.37",
        "consolidated_cost_per_portion": "15.37",
        "markup": "2.80",
        "suggested_price": "43.04",
        "menu_price": "42.00",
        "profit": "26.63",
        "margin_percent": "63.4",
        "margin_band": "target",
        "cmv_percent": "21.1",
        "health": "profitable",
    }
    after = await db_session.scalar(select(func.count()).select_from(Recipe).where(Recipe.company_id == company_a.id))
    assert after == before


async def test_preview_without_price_and_markup(client, as_admin, reference):
    """Tech-spec 03 · case 45."""
    body = {key: value for key, value in _pizza_preview(reference).items() if key not in ("menu_price", "markup")}

    financials = (await client.post(COSTING_URL, json=body, headers=as_admin)).json()["data"]["financials"]

    for field in ("profit", "margin_percent", "margin_band", "cmv_percent", "health", "suggested_price", "markup", "menu_price"):
        assert financials[field] is None, field
    assert (financials["ingredients_cost"], financials["consolidated_cost_per_portion"]) == ("8.87", "15.37")


async def test_preview_skips_unknown_items_and_other_units(
    client, as_admin, reference, company_b, make_item, make_category
):
    """Tech-spec 03 · case 46."""
    other = await make_item(company_b, await make_category(company_b, name="Secos"), name="Arroz B")
    items = [
        *_pizza_preview(reference)["items"],
        {"inventory_item_id": str(other.id), "unit": "g", "gross_quantity": "100"},
        {"inventory_item_id": str(reference["tomato"].id), "unit": "ml", "gross_quantity": "100"},
    ]

    data = (await client.post(COSTING_URL, json=_pizza_preview(reference, items=items), headers=as_admin)).json()["data"]

    assert [line["cost"] for line in data["items"]] == ["2.47", "6.40", None, None]
    assert data["ingredients_cost"] == "8.87"


async def test_preview_of_a_sub_recipe_without_yield(client, as_admin, reference):
    """Tech-spec 03 · case 47."""
    body = {
        "recipe_type": "sub_recipe",
        "items": [{"inventory_item_id": str(reference["tomato"].id), "unit": "kg", "gross_quantity": "2.000"}],
        "portions": 10,
        "labor_cost": "5.00",
    }

    financials = (await client.post(COSTING_URL, json=body, headers=as_admin)).json()["data"]["financials"]

    assert (financials["cost_per_unit"], financials["ingredients_cost_per_unit"]) == (None, None)
    assert (financials["consolidated_cost"], financials["cost_per_dose"]) == ("21.80", "2.18")


async def test_the_cook_cannot_preview(client, as_cook, reference):
    """Tech-spec 03 · case 48."""
    response = await client.post(COSTING_URL, json=_pizza_preview(reference), headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_serving_container_suggestions(client, as_admin, as_cook, make_recipe):
    """Tech-spec 03 · case 49."""
    await make_recipe("Salada", serving_container="Bowl 500 ml")
    await make_recipe("Poke", serving_container="Bowl 500 ml")
    await make_recipe("Risoto", serving_container="Prato raso")
    await make_recipe("Sopa")

    response = await client.get(f"{RECIPES_URL}/serving-containers", headers=as_admin)
    cook = await client.get(f"{RECIPES_URL}/serving-containers", headers=as_cook)

    assert response.json()["data"] == ["Bowl 500 ml", "Prato raso"]
    assert cook.status_code == 403
