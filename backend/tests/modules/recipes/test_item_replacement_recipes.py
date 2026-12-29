"""The recipes when the unit of an item changes (Tech-spec 23 §10)."""

import asyncio
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.core.errors import AppError
from src.modules.inventory.services.references import claim_item_references
from src.modules.recipes.database.model import RecipeItem, RecipeType
from src.modules.recipes.public import recipe_replacement
from src.modules.recipes.services.costing import compute_costs
from tests.item_replacement import conversion_of, plan_of, replace
from tests.modules.recipes.conftest import RECIPES_URL, item_ref, pizza_body

pytestmark = pytest.mark.anyio


@pytest.fixture
async def cheese(make_item, add_balance):
    """10 kg at R$ 50.00/kg."""
    item = await make_item(name="Queijo")
    await add_balance(item, 10000, Decimal("0.05"))
    return item


async def _line(session, recipe) -> RecipeItem:
    return await session.scalar(
        select(RecipeItem).where(RecipeItem.recipe_id == recipe.id).execution_options(populate_existing=True)
    )


@pytest.mark.parametrize(
    ("grams", "units", "quantity", "costs", "deviation"),
    [
        (1000, 50, "5.000", ("50.00", "50.00"), "0.0"),  # case 1
        (7, 2, "0.001", ("0.35", "0.25"), "-28.6"),  # case 2: a box of 5 kg
        (3, 2, "0.001", ("0.15", "0.25"), "66.7"),  # case 3
    ],
)
async def test_the_quantity_and_the_cost_of_the_line(
    db_session, ctx, cheese, make_recipe, grams, units, quantity, costs, deviation
):
    recipe = await make_recipe("Pizza", lines=[(cheese, grams)])
    [change] = (await plan_of(db_session, ctx, recipe_replacement, cheese, conversion_of(cheese, "un", 10000, units))).recipes
    assert (str(change.new_quantity), change.new_unit, change.old_quantity, change.old_unit) == (quantity, "un", grams, "g")
    assert (str(change.old_line_cost), str(change.new_line_cost)) == costs
    assert (str(change.deviation_percent), change.is_zero) == (deviation, False)
    replaced = await replace(db_session, ctx, cheese, "un", 10000, units, handlers=[recipe_replacement])
    line = await _line(db_session, recipe)
    assert (line.inventory_item_id, line.input_unit) == (replaced.new.id, "un")
    assert line.gross_quantity == line.net_quantity == line.gross_base == Decimal(quantity)
    [found] = (await compute_costs(db_session, ctx, [recipe.id]))[recipe.id].lines
    assert str(found.cost) == costs[1]


async def test_a_quantity_that_vanishes_has_to_be_corrected(db_session, ctx, cheese, make_recipe):
    """Case 4, and case 5 for the same recipe."""
    recipe = await make_recipe("Pesto", lines=[(cheese, 1)])
    other = await make_recipe("Pizza", lines=[(cheese, 5000)])
    chosen = [(recipe.id, Decimal("0.002")), (other.id, Decimal("1.5"))]
    plan = await plan_of(db_session, ctx, recipe_replacement, cheese, conversion_of(cheese, "un", 10000, 2))
    assert [(change.name, change.is_zero, change.new_line_cost, change.deviation_percent) for change in plan.recipes] == [
        ("Pesto", True, None, None), ("Pizza", False, Decimal("250.00"), Decimal("0.0")),
    ]  # fmt: skip
    async with db_session.begin_nested() as savepoint:
        with pytest.raises(AppError) as refused:
            await replace(db_session, ctx, cheese, "un", 10000, 2, handlers=[recipe_replacement])
        await savepoint.rollback()
    assert refused.value.code == "UNIT_CHANGE_ZERO_QUANTITY"
    assert refused.value.message == "A quantidade ficou zerada em: Pesto. Informe a quantidade nova."
    await replace(db_session, ctx, cheese, "un", 10000, 2, handlers=[recipe_replacement], recipe_quantities=chosen)
    rows = dict((await db_session.execute(select(RecipeItem.recipe_id, RecipeItem.gross_base))).tuples().all())
    assert rows == dict(chosen)


async def test_the_correction_factor_stays(db_session, ctx, cheese, make_recipe):
    """Cases 5 and 6: the net quantity follows it, and never vanishes."""
    recipe, small = await make_recipe("Pizza", lines=[(cheese, 1000)]), await make_recipe("Molho", lines=[(cheese, 7)])
    for each, net in ((recipe, "800"), (small, "0.5")):
        line = await _line(db_session, each)
        line.net_quantity, line.correction_factor = Decimal(net), Decimal(line.gross_quantity) / Decimal(net)
    await db_session.flush()
    chosen = [(recipe.id, Decimal(4))]
    await replace(db_session, ctx, cheese, "un", 10000, 2, handlers=[recipe_replacement], recipe_quantities=chosen)
    line, tiny = await _line(db_session, recipe), await _line(db_session, small)
    assert (line.gross_quantity, line.net_quantity, line.correction_factor) == (4, Decimal("3.2"), Decimal("1.25"))
    assert (tiny.gross_quantity, tiny.net_quantity, tiny.correction_factor) == (Decimal("0.001"), Decimal("0.001"), 14)


async def test_litres_into_kilos_are_whole_grams(db_session, ctx, make_item, add_balance, make_recipe):
    """Case 7."""
    oil = await make_item(name="Azeite", base_unit="ml", unit="l")
    await add_balance(oil, 1000, Decimal("0.058"))
    recipe = await make_recipe("Salada", lines=[(oil, 15)])
    await replace(db_session, ctx, oil, "kg", 1000, 915, handlers=[recipe_replacement])
    line = await _line(db_session, recipe)
    assert (line.input_unit, line.gross_quantity) == ("g", 14)  # 13.725


async def test_every_recipe_of_the_company_and_no_other(
    db_session, ctx, cheese, make_recipe, make_item, company_b, make_category
):
    """Cases 8 and 10."""
    sauce = await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, lines=[(cheese, 200)])
    retired = await make_recipe("Antiga", lines=[(cheese, 200)], is_active=False)
    pizza = await make_recipe("Pizza", lines=[(item_ref(sauce), 300)])
    foreign_item = await make_item(company_b, await make_category(company_b, name="Frios"), name="Queijo")
    foreign = await make_recipe("Pizza", company=company_b, lines=[(foreign_item, 200)])
    plan = await plan_of(db_session, ctx, recipe_replacement, cheese, conversion_of(cheese, "un", 10000, 50))
    assert plan.moved == {"recipes": 2}
    assert {(change.name, change.is_active) for change in plan.recipes} == {("Molho", True), ("Antiga", False)}
    replaced = await replace(db_session, ctx, cheese, "un", 10000, 50, handlers=[recipe_replacement])
    for recipe, item_id in (
        (sauce, replaced.new.id), (retired, replaced.new.id), (pizza, sauce.inventory_item_id), (foreign, foreign_item.id),
    ):  # fmt: skip
        assert (await _line(db_session, recipe)).inventory_item_id == item_id


async def test_a_correction_is_of_a_recipe_that_uses_the_item(
    db_session, ctx, cheese, make_recipe, make_item, company_b, make_category
):
    """Case 9."""
    mine = await make_recipe("Pizza", lines=[(cheese, 200)])
    unrelated = await make_recipe("Bolo", lines=[(await make_item(name="Farinha"), 200)])
    foreign_item = await make_item(company_b, await make_category(company_b, name="Frios"), name="Queijo")
    foreign = await make_recipe("Pizza", company=company_b, lines=[(foreign_item, 200)])
    first = (mine.id, Decimal(1))
    for wrong, code, field in (
        ((unrelated.id, Decimal(1)), "UNIT_CHANGE_RECIPE_INVALID", "recipes.1.recipe_id"),
        ((foreign.id, Decimal(1)), "UNIT_CHANGE_RECIPE_INVALID", "recipes.1.recipe_id"),
        ((mine.id, Decimal(0)), "VALIDATION_ERROR", "recipes.1.quantity"),
        ((mine.id, Decimal("1.0001")), "VALIDATION_ERROR", "recipes.1.quantity"),
    ):
        async with db_session.begin_nested() as savepoint:
            with pytest.raises(AppError) as refused:
                await replace(
                    db_session, ctx, cheese, "un", 10000, 50, handlers=[recipe_replacement],
                    recipe_quantities=[first, wrong],
                )  # fmt: skip
            await savepoint.rollback()
        assert (refused.value.status_code, refused.value.code, refused.value.field) == (422, code, field)


async def test_an_edit_changes_the_fingerprint(client, as_admin, db_session, ctx, created_pizza, ingredients):
    """Case 11: and an edit of a recipe without the item does not."""
    cheese = ingredients["mozzarella"]
    conversion = conversion_of(cheese, "un", 5000, 25)

    async def fingerprint() -> str:
        return (await plan_of(db_session, ctx, recipe_replacement, cheese, conversion)).fingerprint

    first = await fingerprint()
    assert await fingerprint() == first
    sauce = next(line["inventory_item"]["sub_recipe_id"] for line in created_pizza["items"] if line["inventory_item"]["sub_recipe_id"])
    changed = await client.patch(f"{RECIPES_URL}/{sauce}", json={"description": "Outra"}, headers=as_admin)
    assert changed.status_code == 200, changed.text
    assert await fingerprint() == first
    lines = [
        {"inventory_item_id": line["inventory_item"]["id"], "unit": line["unit"], "gross_quantity": "90", "net_quantity": "90"}
        for line in created_pizza["items"]
    ]
    edited = await client.patch(f"{RECIPES_URL}/{created_pizza['id']}", json={"items": lines}, headers=as_admin)
    assert edited.status_code == 200, edited.text
    assert await fingerprint() != first


async def test_an_item_without_cost_shows_no_values(db_session, ctx, make_item, make_recipe):
    """Case 13."""
    item = await make_item(name="Sálvia")
    await make_recipe("Pizza", lines=[(item, 200)])
    [change] = (await plan_of(db_session, ctx, recipe_replacement, item, conversion_of(item, "un", 200, 1))).recipes
    assert (change.new_quantity, change.old_line_cost, change.new_line_cost, change.deviation_percent) == (1, None, None, None)


async def test_the_worst_comes_first(db_session, ctx, cheese, make_recipe):
    for name, grams in (("Bolo", 5000), ("Arroz", 5000), ("Pesto", 1), ("Molho", 7), ("Pizza", 3)):
        await make_recipe(name, lines=[(cheese, grams)])
    plan = await plan_of(db_session, ctx, recipe_replacement, cheese, conversion_of(cheese, "un", 10000, 2))
    assert [change.name for change in plan.recipes] == ["Pesto", "Pizza", "Molho", "Arroz", "Bolo"]


async def test_the_cost_of_the_dishes_stays(db_session, ctx, cheese, make_recipe):
    """Acceptance: today the same change takes a dish of R$ 25.90 to R$ 24,900.00."""
    recipes = [await make_recipe(name, lines=[(cheese, 498)], labor_cost=Decimal(1)) for name in ("A", "B", "C", "D")]
    ids = [recipe.id for recipe in recipes]
    before = await compute_costs(db_session, ctx, ids)
    await replace(db_session, ctx, cheese, "un", 10000, 50, handlers=[recipe_replacement])
    after = await compute_costs(db_session, ctx, ids)
    for each in ids:
        assert after[each].financials.consolidated_cost == before[each].financials.consolidated_cost == Decimal("25.90")


@pytest.mark.parametrize("write", ["create", "edit", "status", "import"])
async def test_every_write_waits_for_the_change(
    client, committed_recipes_company, security_ctx, write
):
    """Case 12: with the references claimed, the request stops before reading any item."""
    from src.modules.auth.public import CompanyRole, SecurityContext

    data = committed_recipes_company
    ctx = SecurityContext(user_id=data["admin_id"], company_id=data["company"].id, role=CompanyRole.ADMIN, name="Admin C")
    missing = "00000000-0000-0000-0000-000000000000"
    method, url, body = {
        "create": ("POST", RECIPES_URL, {"json": pizza_body(missing, missing, missing)}),
        "edit": ("PATCH", f"{RECIPES_URL}/{missing}", {"json": {"description": "Outra"}}),
        "status": ("PATCH", f"{RECIPES_URL}/{missing}/status", {"json": {"is_active": False}}),
        "import": ("POST", f"{RECIPES_URL}/import/confirm", {
            "files": {"file": ("fichas.csv", "Prato;Ingrediente;Quantidade bruta\n".encode())},
            "data": {"mapping": "{}", "file_hash": "0" * 64, "ids": "[1]"},
        }),
    }[write]
    async with data["factory"]() as session:
        await claim_item_references(session, ctx)
        request = asyncio.create_task(client.request(method, url, **body, headers=data["admin"]))
        done, _ = await asyncio.wait({request}, timeout=0.7)
        assert not done
        await session.rollback()
    response = await asyncio.wait_for(request, 10)
    assert response.status_code in (400, 404, 422), response.text
