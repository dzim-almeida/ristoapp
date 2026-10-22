"""GET /recipes/by-item/{item_id}: the theoretical cost for the inventory detail (Tech-spec 04 §4.3)."""

import uuid
from decimal import Decimal

import pytest

from tests.modules.recipes.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/recipes/recipes/by-item"


async def test_the_item_of_the_sauce(client, as_admin, reference):
    """Tech-spec 04 · case 23."""
    sauce = reference["sauce"]

    response = await client.get(f"{URL}/{sauce.inventory_item_id}", headers=as_admin)

    assert response.json()["data"] == {
        "recipe": {"id": str(sauce.id), "code": "REC-001", "name": "Molho Pomodoro", "is_active": True},
        "unit": "kg",
        "cost_per_unit": "12.3600",
    }


async def test_the_cost_follows_a_new_purchase(client, as_admin, reference, add_movement):
    """Tech-spec 04 · case 24."""
    await add_movement(
        reference["tomato"],
        movement_type="purchase",
        quantity="1000",
        total_value=Decimal("10.00"),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.01"),
    )

    response = await client.get(f"{URL}/{reference['sauce'].inventory_item_id}", headers=as_admin)

    assert response.json()["data"]["cost_per_unit"] == "13.6400"


async def test_items_without_a_recipe(client, as_admin, reference, company_b, make_item, make_category):
    """Tech-spec 04 · case 25."""
    other = await make_item(company_b, await make_category(company_b, name="Secos"), name="Arroz B")

    for item_id in (reference["tomato"].id, other.id, uuid.uuid4()):
        response = await client.get(f"{URL}/{item_id}", headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (404, "RECIPE_NOT_FOUND")


async def test_the_cook(client, as_cook, reference):
    """Tech-spec 04 · case 26."""
    response = await client.get(f"{URL}/{reference['sauce'].inventory_item_id}", headers=as_cook)

    data = response.json()["data"]
    assert data["cost_per_unit"] is None
    assert data["recipe"]["name"] == "Molho Pomodoro"
