"""Recipe writes under real concurrency (Tech-spec 03 · cases 50 and 51).

Real sessions and commits (committed_recipes_company). The lock of the company's recipes
(D3) serializes the writes: the second one sees what the first one committed.
"""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.modules.inventory.database.model import ConservationMode, InventoryItem
from src.modules.inventory.public import normalize_name
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import RecipeCategory, RecipeCategoryGroup
from tests.modules.recipes.conftest import RECIPES_URL, pizza_body

pytestmark = pytest.mark.anyio


async def _setup(company_data) -> tuple[RecipeCategory, InventoryItem, ConservationMode]:
    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        category = RecipeCategory(
            company_id=company.id, created_by=admin_id, name="Massas", normalized_name="massas"
        )
        flour = InventoryItem(
            company_id=company.id,
            created_by=admin_id,
            category_id=company_data["category"].id,
            group_id=company_data["group"].id,
            name="Farinha",
            normalized_name=normalize_name("Farinha"),
            base_unit="g",
            unit="kg",
            min_stock=Decimal(1000),
            max_stock=Decimal(10000),
        )
        mode = ConservationMode(
            company_id=company.id,
            created_by=admin_id,
            name="Refrigerado",
            normalized_name="refrigerado",
            temperature_range="até 4 °C",
            default_shelf_life_hours=72,
        )
        session.add_all([category, flour, mode])
        await session.flush()
        # In both groups: the recipes of either type take it (Tech-spec 20)
        session.add_all([
            RecipeCategoryGroup(company_id=company.id, created_by=admin_id, category_id=category.id, recipe_group=group)
            for group in ("dish", "production")
        ])  # fmt: skip
        await session.commit()
    return category, flour, mode


def _flour_line(flour) -> dict:
    return {"inventory_item_id": str(flour.id), "unit": "g", "gross_quantity": "100", "correction_factor": "1.00"}


async def test_two_creations_never_share_a_code(committed_recipes_company):
    """Tech-spec 03 · case 50."""
    category, flour, mode = await _setup(committed_recipes_company)
    admin = committed_recipes_company["admin"]
    bodies = [
        pizza_body(category.id, flour.id, flour.id, name=name, items=[_flour_line(flour)]) for name in ("Pão", "Focaccia")
    ]

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        responses = await asyncio.gather(*(client.post(RECIPES_URL, json=body, headers=admin) for body in bodies))

    assert [response.status_code for response in responses] == [201, 201]
    assert sorted(response.json()["data"]["code"] for response in responses) == ["REC-001", "REC-002"]


@pytest.fixture
def slow_tree_read(monkeypatch):
    """Each edit pauses after reading the saved tree: without the lock both would see the
    other's edge as not written yet."""
    original = repository.closure_down

    async def slow(*args, **kwargs):
        result = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return result

    monkeypatch.setattr(repository, "closure_down", slow)


async def test_two_edits_cannot_close_a_cycle_together(committed_recipes_company, slow_tree_read):
    """Tech-spec 03 · case 51: A starts using B while B starts using A."""
    category, flour, mode = await _setup(committed_recipes_company)
    admin, factory = committed_recipes_company["admin"], committed_recipes_company["factory"]

    def sub_recipe(name: str) -> dict:
        return {
            "recipe_type": "sub_recipe",
            "name": name,
            "category_id": str(category.id),
            "control_unit": "kg",
            "yield_quantity": "1.000",
            "portions": 4,
            "items": [_flour_line(flour)],
            "min_stock": "1.000",
            "max_stock": "5.000",
            "shelf_lives": [{"conservation_mode_id": str(mode.id), "value": 3, "unit": "days"}],
        }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        a = (await client.post(RECIPES_URL, json=sub_recipe("Base A"), headers=admin)).json()["data"]
        b = (await client.post(RECIPES_URL, json=sub_recipe("Base B"), headers=admin)).json()["data"]

        def uses(other: dict) -> dict:
            line = {"inventory_item_id": other["inventory_item"]["id"], "unit": "kg", "gross_quantity": "0.100", "correction_factor": "1.00"}
            return {"items": [_flour_line(flour), line]}

        responses = await asyncio.gather(
            client.patch(f"{RECIPES_URL}/{a['id']}", json=uses(b), headers=admin),
            client.patch(f"{RECIPES_URL}/{b['id']}", json=uses(a), headers=admin),
        )

    assert sorted(response.status_code for response in responses) == [200, 422]
    refused = next(response for response in responses if response.status_code == 422)
    assert refused.json()["error"]["code"] == "CIRCULAR_REFERENCE"
    async with factory() as session:
        company_id = committed_recipes_company["company"].id
        loaded = await repository.load_lines(
            session, company_id=company_id, recipe_ids=[uuid.UUID(a["id"]), uuid.UUID(b["id"])]
        )
    # No cycle saved: exactly one of the two recipes uses the other
    assert sorted(len(lines) for lines in loaded.values()) == [1, 2]
