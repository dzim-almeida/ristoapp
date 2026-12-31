"""Volume of the import: 200 recipes of 10 ingredients (Tech-spec 26 §9 and 27 case 18). Counts
queries, not time: the time varies in the CI. The measured times are in the import agreement §6."""

import json
import time
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.database.model import Recipe, RecipeItem
from tests.modules.recipes.conftest import RECIPES_URL
from tests.modules.recipes.import_workbook import dish, kept, line, production, workbook
from tests.modules.recipes.test_recipe_costing import count_queries

# Fixtures of the preview tests
from tests.modules.recipes.test_recipe_import_preview import kitchen, preview  # noqa: F401

pytestmark = pytest.mark.anyio

PRODUCTIONS, DISHES, ITEMS = 80, 120, 1000


def _file() -> bytes:
    """Chains of 4 productions; every dish uses one production and 9 items."""
    lines = []
    for index in range(PRODUCTIONS):
        below = f"Molho {index - 1}" if index % 4 else "Tomate"
        used = [*(f"Insumo {(index * 7 + step) % ITEMS}" for step in range(9)), below]
        lines += [line(f"Molho {index}", name, 0.5) for name in used]
    for index in range(DISHES):
        used = [*(f"Insumo {(index * 11 + step) % ITEMS}" for step in range(9)), f"Molho {index % PRODUCTIONS}"]
        lines += [line(f"Prato {index}", name, 0.5) for name in used]
    return workbook(
        productions=[production(f"Molho {index}") for index in range(PRODUCTIONS)],
        dishes=[dish(f"Prato {index}", batch_dishes=4) for index in range(DISHES)],
        lines=lines,
        shelf_lives=[kept(f"Molho {index}") for index in range(PRODUCTIONS)],
    )


async def test_two_hundred_recipes(kitchen, preview, client, as_admin, db_session):  # noqa: F811
    """Tech-spec 27 · case 18."""
    like = kitchen["Queijo"]
    db_session.add_all(
        InventoryItem(
            company_id=like.company_id, created_by=like.created_by, group_id=like.group_id, category_id=like.category_id,
            name=f"Insumo {index}", normalized_name=f"insumo {index}", base_unit="g", unit="kg",
            correction_factor=Decimal("1.10"),
        )
        for index in range(ITEMS)
    )
    await db_session.flush()
    data = _file()

    started = time.perf_counter()
    with count_queries(db_session) as statements:
        shown = await preview(data)
    print(f"preview: {time.perf_counter() - started:.2f} s, {len(statements)} queries")
    assert len(statements) <= 30

    form = {"file_hash": shown["file_hash"], "ids": json.dumps(list(range(1, 201)))}
    started = time.perf_counter()
    with count_queries(db_session) as statements:
        response = await client.post(
            f"{RECIPES_URL}/import/confirm", files={"file": ("a.xlsx", data)}, data=form, headers=as_admin
        )
    print(f"confirm: {time.perf_counter() - started:.2f} s, {len(statements)} queries")

    assert response.status_code == 201, response.text
    assert await db_session.scalar(select(func.count()).select_from(Recipe)) == 200
    assert await db_session.scalar(select(func.count()).select_from(RecipeItem)) == 2000
    assert len(statements) <= 3000
