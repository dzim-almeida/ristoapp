"""How the recipes use each inventory item (Tech-spec 17; count decision 118)."""

import pytest
from sqlalchemy import event

from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.public import ItemRecipeUse, get_item_recipe_use

pytestmark = pytest.mark.anyio


async def _use(session, ctx, *items) -> dict:
    return await get_item_recipe_use(session, ctx, [item.id for item in items])


async def test_item_of_a_sub_recipe_only(db_session, ctx, make_item, make_recipe):
    """Tech-spec 17 · case 01."""
    tomato = await make_item(name="Tomate")
    await make_recipe("Molho", recipe_type="sub_recipe", lines=[(tomato, 2000)])

    assert await _use(db_session, ctx, tomato) == {tomato.id: ItemRecipeUse.SUB_RECIPE_ONLY}


async def test_item_of_a_final_dish(db_session, ctx, make_item, make_recipe):
    """Tech-spec 17 · case 02."""
    cheese = await make_item(name="Queijo")
    await make_recipe("Pizza", lines=[(cheese, 160)])

    assert await _use(db_session, ctx, cheese) == {cheese.id: ItemRecipeUse.DIRECT}


async def test_item_in_both_is_direct(db_session, ctx, make_item, make_recipe):
    """Tech-spec 17 · case 03."""
    tomato = await make_item(name="Tomate")
    await make_recipe("Molho", recipe_type="sub_recipe", lines=[(tomato, 2000)])
    await make_recipe("Salada", lines=[(tomato, 300)])

    assert await _use(db_session, ctx, tomato) == {tomato.id: ItemRecipeUse.DIRECT}


async def test_only_the_immediate_use_counts(db_session, ctx, make_item, make_recipe):
    """Tech-spec 17 · case 04: the dish uses the sauce, not the tomato of the sauce."""
    tomato = await make_item(name="Tomate")
    sauce = await make_recipe("Molho", recipe_type="sub_recipe", lines=[(tomato, 2000)])
    sauce_item = await db_session.get(InventoryItem, sauce.inventory_item_id)
    await make_recipe("Pizza", lines=[(sauce_item, 100)])

    assert await _use(db_session, ctx, tomato, sauce_item) == {
        tomato.id: ItemRecipeUse.SUB_RECIPE_ONLY,
        sauce_item.id: ItemRecipeUse.DIRECT,
    }


async def test_inactive_dish_does_not_count(db_session, ctx, make_item, make_recipe):
    """Tech-spec 17 · case 05."""
    tomato = await make_item(name="Tomate")
    await make_recipe("Molho", recipe_type="sub_recipe", lines=[(tomato, 2000)])
    await make_recipe("Salada antiga", lines=[(tomato, 300)], is_active=False)

    assert await _use(db_session, ctx, tomato) == {tomato.id: ItemRecipeUse.SUB_RECIPE_ONLY}


async def test_items_out_of_the_active_recipes_are_absent(db_session, ctx, make_item, make_recipe):
    """Tech-spec 17 · case 06."""
    old, loose = await make_item(name="Antigo"), await make_item(name="Solto")
    await make_recipe("Prato antigo", lines=[(old, 300)], is_active=False)

    assert await _use(db_session, ctx, old, loose) == {}


async def test_other_company_is_not_read(
    db_session, ctx, company_b, make_category, make_item, make_recipe
):
    """Tech-spec 17 · case 07."""
    mine = await make_item(name="Tomate")
    await make_recipe("Salada", lines=[(mine, 300)])
    theirs = await make_item(company_b, await make_category(company_b, name="Hortifrúti"), name="Tomate")
    await make_recipe("Salada B", company=company_b, lines=[(theirs, 300)])

    assert await _use(db_session, ctx, mine, theirs) == {mine.id: ItemRecipeUse.DIRECT}


async def test_one_query_whatever_the_items(db_engine, db_session, ctx, make_item, make_recipe):
    """Tech-spec 17 · case 08."""
    items = [await make_item(name=f"Insumo {n}") for n in range(10)]
    await make_recipe("Salada", lines=[(item, 100) for item in items])
    statements: list[str] = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", record)
    try:
        assert len(await _use(db_session, ctx, *items)) == 10
        assert len(statements) == 1
        assert await get_item_recipe_use(db_session, ctx, []) == {}
        assert len(statements) == 1
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", record)
