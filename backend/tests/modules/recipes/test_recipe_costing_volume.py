"""Volume of the costing on read (Tech-spec 02 · case 32) and of the panel routes
(Tech-spec 04 · case 27)."""

import logging
import time
from decimal import Decimal

import pytest

from src.modules.recipes.database import repository
from src.modules.recipes.database.model import Recipe, RecipeItem, RecipeType
from src.modules.recipes.services.costing import compute_costs
from tests.modules.recipes.test_recipe_costing import count_queries

pytestmark = pytest.mark.anyio

logger = logging.getLogger(__name__)

CHAINS = 12  # 12 chains of 5 sub-recipes = 60
CHAIN_SIZE = 5
DISHES = 240
LINES = 10


@pytest.fixture
async def volume_scenario(db_session, company_a, admin_a, make_item, add_balance, make_recipe_category) -> list:
    """300 recipes with 10 lines each: 60 sub-recipes in 12 chains of 5 and 240 dishes.
    Returns the ids."""
    category = await make_recipe_category(name="Volume")
    raw = []
    for index in range(LINES):
        item = await make_item(name=f"Insumo {index:02d}")
        await add_balance(item, 100000, Decimal("0.01"))
        raw.append(item)

    def recipe(name: str, recipe_type: RecipeType, item_id=None) -> Recipe:
        values = {
            "company_id": company_a.id,
            "created_by": admin_a[0].id,
            "recipe_type": recipe_type,
            "name": name,
            "normalized_name": name.lower(),
            "category_id": category.id,
            "yield_quantity": Decimal(1),
            "portions": 1,
            "labor_cost": Decimal(1),
        }
        if recipe_type == RecipeType.SUB_RECIPE:
            values |= {"inventory_item_id": item_id, "yield_unit": "kg", "yield_base": Decimal(1000), "losses_cost": Decimal(0)}
        else:
            values |= {
                "yield_unit": "un",
                "yield_base": Decimal(1),
                "additional_costs": Decimal(0),
                "other_fees": Decimal(0),
                "markup": Decimal("2.80"),
                "menu_price": Decimal("42.00"),
            }
        return Recipe(**values)

    recipes: list[Recipe] = []
    lines: list[tuple[Recipe, list]] = []
    tops = []
    for chain in range(CHAINS):
        below = None
        for level in range(CHAIN_SIZE, 0, -1):
            item = await make_item(name=f"Sub {chain:02d}-{level}", kind="semi_prepared")
            sub = recipe(f"Sub {chain:02d}-{level}", RecipeType.SUB_RECIPE, item.id)
            used = ([below.inventory_item_id] if below else []) + [r.id for r in raw]
            lines.append((sub, used[:LINES]))
            recipes.append(sub)
            below = sub
        tops.append(below)
    for index in range(DISHES):
        dish = recipe(f"Prato {index:03d}", RecipeType.FINAL_DISH)
        lines.append((dish, [tops[index % CHAINS].inventory_item_id] + [r.id for r in raw][: LINES - 1]))
        recipes.append(dish)
    for number, row in enumerate(recipes, start=1):
        row.code_number = number
    db_session.add_all(recipes)
    await db_session.flush()
    db_session.add_all(
        RecipeItem(
            company_id=company_a.id,
            recipe_id=parent.id,
            inventory_item_id=item_id,
            position=position,
            input_unit="g",
            gross_quantity=Decimal(10),
            net_quantity=Decimal(10),
            correction_factor=Decimal(1),
            gross_base=Decimal(10),
        )
        for parent, item_ids in lines
        for position, item_id in enumerate(item_ids)
    )
    await db_session.flush()
    ids = [row.id for row in recipes]
    assert len(ids) == 300
    assert await repository.count_recipes_by_category(db_session, company_id=company_a.id, category_ids=[category.id]) == {
        category.id: 300
    }
    return ids


async def test_costing_300_recipes(db_session, ctx, volume_scenario):
    """Tech-spec 02 · case 32: 300 recipes with 10 lines each, under 2 s on the local test database."""
    ids = volume_scenario

    # The second one uses a sub-recipe, never bought: only then the lineage of the items is read (Inventory 62)
    with count_queries(db_session) as one:
        await compute_costs(db_session, ctx, ids[1:2])
    started = time.perf_counter()
    with count_queries(db_session) as statements:
        costs = await compute_costs(db_session, ctx, ids)
    elapsed = time.perf_counter() - started
    logger.info("compute_costs of %d recipes took %.3f s", len(ids), elapsed)

    assert len(costs) == 300
    assert len(statements) == len(one)
    assert elapsed < 2.0


async def test_panel_routes_with_300_recipes(client, as_admin, volume_scenario):
    """Tech-spec 04 · case 27: the health filter costs every recipe (D3), the cards every dish."""
    for url, params in (("/api/v1/recipes/recipes", {"health": "alert"}), ("/api/v1/recipes/recipes/summary", {})):
        started = time.perf_counter()
        response = await client.get(url, params=params, headers=as_admin)
        elapsed = time.perf_counter() - started
        logger.info("GET %s %s took %.3f s", url, params, elapsed)

        assert response.status_code == 200, response.text
        assert elapsed < 2.0
