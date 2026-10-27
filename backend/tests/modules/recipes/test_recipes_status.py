"""PATCH /recipes/{recipe_id}/status and GET /recipes/{recipe_id}/usages (Tech-spec 03 §4.7, §4.8)."""

import uuid
from datetime import UTC, datetime

import pytest

from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.database.model import Recipe, RecipeType
from tests.modules.recipes.conftest import RECIPES_URL, error, item_ref

pytestmark = pytest.mark.anyio

LONG_AGO = datetime(2026, 1, 1, tzinfo=UTC)


def _status_url(recipe) -> str:
    return f"{RECIPES_URL}/{recipe['id'] if isinstance(recipe, dict) else recipe.id}/status"


def _usages_url(recipe) -> str:
    return f"{RECIPES_URL}/{recipe['id'] if isinstance(recipe, dict) else recipe.id}/usages"


async def _item(db_session, recipe_out: dict) -> InventoryItem:
    item = await db_session.get(InventoryItem, uuid.UUID(recipe_out["inventory_item"]["id"]))
    await db_session.refresh(item)
    return item


async def test_deactivate_a_dish(client, as_admin, created_pizza):
    """Tech-spec 03 · case 37."""
    response = await client.patch(_status_url(created_pizza), json={"is_active": False}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["is_active"] is False


async def test_deactivate_the_sauce_deactivates_its_item(client, as_admin, db_session, company_a, created_sauce, audit_rows):
    """Tech-spec 03 · case 38."""
    response = await client.patch(_status_url(created_sauce), json={"is_active": False}, headers=as_admin)

    assert response.json()["data"]["is_active"] is False
    item = await _item(db_session, created_sauce)
    assert item.is_active is False
    assert [row.action for row in await audit_rows(company_a) if row.entity_id == item.id and row.action == "deactivate"] == [
        "deactivate"
    ]


async def test_reactivate_the_sauce(client, as_admin, db_session, created_sauce):
    """Tech-spec 03 · case 39."""
    await client.patch(_status_url(created_sauce), json={"is_active": False}, headers=as_admin)

    response = await client.patch(_status_url(created_sauce), json={"is_active": True}, headers=as_admin)

    assert response.json()["data"]["is_active"] is True
    assert (await _item(db_session, created_sauce)).is_active is True


async def test_the_current_status_writes_nothing(client, as_admin, db_session, created_pizza):
    """Tech-spec 03 · case 40."""
    recipe = await db_session.get(Recipe, uuid.UUID(created_pizza["id"]))
    recipe.updated_at = LONG_AGO  # now() is frozen inside the test transaction
    await db_session.flush()

    response = await client.patch(_status_url(created_pizza), json={"is_active": True}, headers=as_admin)

    assert response.status_code == 200
    assert datetime.fromisoformat(response.json()["data"]["updated_at"]) == LONG_AGO


async def test_usages_of_the_sauce(client, as_admin, reference, make_recipe):
    """Tech-spec 03 · case 41."""
    sauce, pizza = reference["sauce"], reference["pizza"]
    await make_recipe("Calzone", lines=[(item_ref(sauce), 150)], is_active=False)

    used = await client.get(_usages_url(sauce), headers=as_admin)
    dish = await client.get(_usages_url(pizza), headers=as_admin)

    assert used.json()["data"] == {
        "total": 1,
        "recipes": [{"id": str(pizza.id), "code": "REC-002", "name": "Pizza", "recipe_type": "final_dish"}],
    }
    assert dish.json()["data"] == {"total": 0, "recipes": []}


async def test_usages_go_up_the_tree(client, as_admin, make_item, make_recipe):
    """Tech-spec 03 · case 42."""
    garlic = await make_item(name="Alho")
    base = await make_recipe("Base de Tomate", recipe_type=RecipeType.SUB_RECIPE, lines=[(garlic, 40)])
    sauce = await make_recipe("Molho Pomodoro", recipe_type=RecipeType.SUB_RECIPE, lines=[(item_ref(base), 500)])
    pizza = await make_recipe("Pizza", lines=[(item_ref(sauce), 200)])

    response = await client.get(_usages_url(base), headers=as_admin)

    data = response.json()["data"]
    assert data["total"] == 2
    assert [recipe["id"] for recipe in data["recipes"]] == [str(sauce.id), str(pizza.id)]  # by name


async def test_the_cook_cannot_change_status_nor_see_usages(client, as_cook, created_sauce):
    """Tech-spec 03 · case 43."""
    status = await client.patch(_status_url(created_sauce), json={"is_active": False}, headers=as_cook)
    usages = await client.get(_usages_url(created_sauce), headers=as_cook)

    assert (status.status_code, usages.status_code) == (403, 403)
    assert error(status)["code"] == "FORBIDDEN_ROLE"
