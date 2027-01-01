"""Cost, price and CMV % of the dishes in the public contract (Tech-spec 24 §10)."""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal as D

import pytest
from sqlalchemy import event

from src.modules.recipes.database.model import RecipeType
from src.modules.recipes.public import DishFinancials, Health, get_dish_financials
from tests.modules.recipes.conftest import RECIPES_URL, item_ref

pytestmark = pytest.mark.anyio


@contextmanager
def statements_of(db_session) -> Iterator[list[str]]:
    statements: list[str] = []

    def before(conn, cursor, statement, *args):
        statements.append(statement)

    target = db_session.bind.sync_connection
    event.listen(target, "before_cursor_execute", before)
    try:
        yield statements
    finally:
        event.remove(target, "before_cursor_execute", before)


async def test_reference_pizza_as_its_recipe_screen_shows(db_session, ctx, reference):
    """Case 01."""
    pizza = reference["pizza"]

    found = await get_dish_financials(db_session, ctx, [pizza.id])

    assert found == {
        pizza.id: DishFinancials(
            recipe_id=pizza.id,
            code=f"REC-{pizza.code_number:03d}",
            name="Pizza",
            is_active=True,
            unit_cost=D("8.47"),
            menu_price=D("42.00"),
            cmv_percent=D("20.2"),
            health=Health.PROFITABLE,
            missing_cost=False,
        )
    }


async def test_same_values_as_the_recipe_list(client, db_session, ctx, as_admin, reference, make_item, make_recipe):
    """Case 02."""
    salt = await make_item(name="Sal")
    await make_recipe("Lasanha", lines=[(reference["mozzarella"], 900)], portions=4, menu_price=D("30.00"))
    await make_recipe("Salada", lines=[(reference["tomato"], 700), (salt, 5)], menu_price=D("12.50"))

    response = await client.get(RECIPES_URL, params={"recipe_type": "final_dish"}, headers=as_admin)
    found = await get_dish_financials(db_session, ctx)

    rows = response.json()["data"]
    assert len(rows) == 3
    assert {
        (str(d.recipe_id), d.code, d.name, d.is_active, d.unit_cost, d.menu_price, d.cmv_percent, d.health, d.missing_cost)
        for d in found.values()
    } == {
        (
            row["id"], row["code"], row["name"], row["is_active"], D(row["cost_per_portion"]), D(row["menu_price"]),
            row["cmv_percent"] and D(row["cmv_percent"]), row["health"], row["missing_cost"],
        )
        for row in rows
    }  # fmt: skip


async def test_a_dish_of_four_portions_costs_one_portion(db_session, ctx, make_item, add_balance, make_recipe):
    """Case 03."""
    beef = await make_item(name="Carne")
    await add_balance(beef, 5000, D("0.03092"))
    dish = await make_recipe("Travessa", lines=[(beef, 1000)], portions=4)

    [found] = (await get_dish_financials(db_session, ctx, [dish.id])).values()

    assert (found.unit_cost, found.cmv_percent) == (D("7.73"), D("18.4"))


async def test_an_ingredient_without_cost_is_reported(db_session, ctx, ingredients, make_item, make_recipe):
    """Case 04: directly in the dish and inside a sub-recipe. No verdict on a partial cost (review R1)."""
    salt = await make_item(name="Sal")
    direct = await make_recipe("Salada", lines=[(ingredients["mozzarella"], 100), (salt, 5)])
    brine = await make_recipe("Salmoura", recipe_type=RecipeType.SUB_RECIPE, lines=[(salt, 100)])
    nested = await make_recipe("Pescado", lines=[(item_ref(brine), 50), (ingredients["mozzarella"], 200)])

    found = await get_dish_financials(db_session, ctx, [direct.id, nested.id])

    assert (found[direct.id].unit_cost, found[direct.id].missing_cost) == (D("4.00"), True)
    assert (found[nested.id].unit_cost, found[nested.id].missing_cost) == (D("8.00"), True)
    assert {(dish.cmv_percent, dish.health) for dish in found.values()} == {(None, None)}


async def test_without_ids_only_active_dishes_of_the_company(
    db_session, ctx, reference, make_recipe, dish_b
):
    """Cases 05 and 07."""
    await make_recipe("Pizza Antiga", lines=[(reference["mozzarella"], 100)], is_active=False)

    assert set(await get_dish_financials(db_session, ctx)) == {reference["pizza"].id}


@pytest.fixture
async def dish_b(make_recipe, company_b):
    """An active dish of company B."""
    return await make_recipe("Prato B", company=company_b)


async def test_an_inactive_dish_comes_when_asked_by_id(db_session, ctx, ingredients, make_recipe):
    """Case 06."""
    old = await make_recipe("Pizza Antiga", lines=[(ingredients["mozzarella"], 100)], is_active=False)

    [found] = (await get_dish_financials(db_session, ctx, [old.id])).values()

    assert (found.recipe_id, found.is_active, found.unit_cost) == (old.id, False, D("4.00"))


async def test_sub_recipe_unknown_and_other_company_ids_are_absent(db_session, ctx, reference, dish_b):
    """Case 07."""
    pizza = reference["pizza"]

    found = await get_dish_financials(db_session, ctx, [pizza.id, reference["sauce"].id, dish_b.id, uuid.uuid4()])

    assert set(found) == {pizza.id}


async def test_an_empty_collection_is_not_every_dish(db_session, ctx, reference):
    """Case 08."""
    with statements_of(db_session) as statements:
        assert await get_dish_financials(db_session, ctx, []) == {}

    assert statements == []


@pytest.mark.parametrize("by_id", [True, False])
async def test_queries_do_not_grow_with_the_dishes(db_session, ctx, reference, make_recipe, by_id):
    """Case 09."""
    ids = [reference["pizza"].id]
    with statements_of(db_session) as one:
        assert len(await get_dish_financials(db_session, ctx, ids if by_id else None)) == 1
    for number in range(19):
        dish = await make_recipe(f"Prato {number}", lines=[(reference["mozzarella"], 100), (item_ref(reference["sauce"]), 50)])
        ids.append(dish.id)
    with statements_of(db_session) as twenty:
        assert len(await get_dish_financials(db_session, ctx, ids if by_id else None)) == 20

    assert len(one) == len(twenty)
    assert not [statement for statement in twenty if "FOR UPDATE" in statement or "FOR SHARE" in statement]
