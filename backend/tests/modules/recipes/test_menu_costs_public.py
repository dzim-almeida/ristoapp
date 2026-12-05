"""The unit CMV of the menu and the active dishes, read by the dashboard (Tech-spec 20 §10)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.recipes import public as recipes
from tests.modules.recipes.conftest import RECIPES_URL

pytestmark = pytest.mark.anyio


async def menu(db_session, ctx, **kwargs):
    return await recipes.get_menu_costs(db_session, ctx, **kwargs)


async def priced(make_recipe, make_item, add_balance, name: str, cents: int, **overrides):
    """A dish at R$ 100.00 whose ingredients cost `cents` / 100 per portion (R$ 0.01 / g)."""
    item = await make_item(name=f"Insumo {name}")
    await add_balance(item, 100000, Decimal("0.01"))
    return await make_recipe(name, lines=[(item, cents)], menu_price=Decimal("100.00"), **overrides)


async def test_by_cmv_then_by_name(db_session, ctx, make_recipe, make_item, add_balance):
    """Case 01."""
    await priced(make_recipe, make_item, add_balance, "Bife", 3000)
    await priced(make_recipe, make_item, add_balance, "Ávocado", 2000)
    await priced(make_recipe, make_item, add_balance, "Arroz", 2000)

    result = await menu(db_session, ctx)

    assert [dish.name for dish in result.dishes] == ["Bife", "Arroz", "Ávocado"]


async def test_the_figures_of_each_dish(client, as_admin, db_session, ctx, panel):
    """Case 02 (Pizza and Carpaccio of the Tech-spec 04 panel)."""
    result = await menu(db_session, ctx)
    listed = {row["name"]: row for row in (await client.get(RECIPES_URL, headers=as_admin)).json()["data"]}

    assert [dish.name for dish in result.dishes] == ["Carpaccio", "Pizza"]
    for dish in result.dishes:
        row = listed[dish.name]
        detail = (await client.get(f"{RECIPES_URL}/{dish.recipe_id}", headers=as_admin)).json()["data"]
        assert (str(dish.cost_per_portion), str(dish.menu_price), str(dish.cmv_percent), dish.health.value) == (
            row["cost_per_portion"], row["menu_price"], row["cmv_percent"], row["health"],
        )  # fmt: skip
        assert (str(dish.profit), dish.code, dish.category_name) == (detail["financials"]["profit"], row["code"], row["category"]["name"])


@pytest.mark.parametrize(
    ("cents", "health"), [(2790, "profitable"), (2800, "balanced"), (3500, "balanced"), (3510, "alert")]
)
async def test_the_health_bands(db_session, ctx, make_recipe, make_item, add_balance, cents, health):
    """Case 03."""
    await priced(make_recipe, make_item, add_balance, "Prato", cents)

    [dish] = (await menu(db_session, ctx)).dishes

    assert dish.health.value == health


async def test_inactive_and_sub_recipes_stay_out(db_session, ctx, panel):
    """Case 04."""
    names = {dish.name for dish in (await menu(db_session, ctx)).dishes}

    assert names == {"Carpaccio", "Pizza"}


async def test_an_ingredient_without_cost(db_session, ctx, make_recipe, make_item, add_balance):
    """Case 05."""
    await priced(make_recipe, make_item, add_balance, "Bife", 3000)
    free = await make_item(name="Sem custo")
    await make_recipe("Salada", lines=[(free, 500)], menu_price=Decimal("20.00"))

    result = await menu(db_session, ctx)

    salad = next(dish for dish in result.dishes if dish.name == "Salada")
    assert (salad.missing_cost, salad.cmv_percent, result.missing_cost_count) == (True, Decimal("0.0"), 1)


async def test_the_limit_cuts_only_the_rows(db_session, ctx, make_recipe, make_item, add_balance):
    """Case 06."""
    for n, cents in enumerate((1000, 2000, 3000)):
        await priced(make_recipe, make_item, add_balance, f"Prato {n}", cents)
    free = await make_item(name="Sem custo")
    await make_recipe("Salada", lines=[(free, 500)], menu_price=Decimal("20.00"))

    result = await menu(db_session, ctx, limit=2)

    assert (len(result.dishes), result.total_dishes, result.missing_cost_count) == (2, 4, 1)


async def test_the_category(db_session, ctx, panel, make_recipe_category, company_b):
    """Case 07."""
    starters = next(dish.category_id for dish in (await menu(db_session, ctx)).dishes if dish.name == "Carpaccio")
    other = await make_recipe_category(company_b, name="Outra")

    only = await menu(db_session, ctx, category_id=starters)

    assert [dish.name for dish in only.dishes] == ["Carpaccio"] and only.total_dishes == 1
    for category_id in (other.id, uuid.uuid4()):
        assert await menu(db_session, ctx, category_id=category_id) == recipes.MenuCosts(0, 0, ())


async def test_a_limit_below_one(db_session, ctx):
    """Case 08."""
    with pytest.raises(ValueError):
        await menu(db_session, ctx, limit=0)


async def test_without_any_dish(db_session, ctx):
    """Case 09."""
    assert await menu(db_session, ctx) == recipes.MenuCosts(0, 0, ())


async def test_the_active_dishes(db_session, ctx, panel):
    """Case 10."""
    every = await recipes.get_active_dishes(db_session, ctx)
    starters = next(ref.category_id for ref in every if ref.name == "Carpaccio")

    assert [ref.name for ref in every] == ["Carpaccio", "Pizza"]
    assert [ref.name for ref in await recipes.get_active_dishes(db_session, ctx, category_id=starters)] == ["Carpaccio"]


async def test_another_company_is_apart(db_session, ctx, make_recipe, company_b):
    """Case 11."""
    await make_recipe("Pizza B", company=company_b)

    assert (await menu(db_session, ctx)).total_dishes == 0
    assert await recipes.get_active_dishes(db_session, ctx) == []


async def test_the_queries_do_not_grow(db_session, db_engine, ctx, make_recipe, make_item, add_balance):
    """Case 12."""

    async def statements() -> int:
        found = []

        def count(*args):
            found.append(1)

        event.listen(db_engine.sync_engine, "before_cursor_execute", count)
        try:
            await menu(db_session, ctx)
        finally:
            event.remove(db_engine.sync_engine, "before_cursor_execute", count)
        return len(found)

    await priced(make_recipe, make_item, add_balance, "Prato 0", 1000)
    few = await statements()
    for n in range(1, 6):
        await priced(make_recipe, make_item, add_balance, f"Prato {n}", 1000 + n)

    assert await statements() == few
