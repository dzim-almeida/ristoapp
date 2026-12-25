"""Costs of recipes computed on read (Tech-spec 02 §6.5, decision 2)."""

from contextlib import contextmanager
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.recipes.costing import Health, line_cost
from src.modules.recipes.database.model import RecipeType
from src.modules.recipes.services import costing
from src.modules.recipes.services.costing import DraftLine, compute_costs, cost_lines
from tests.modules.recipes.conftest import item_ref

pytestmark = pytest.mark.anyio

D = Decimal


@contextmanager
def count_queries(db_session):
    """Statements sent to the database inside the block."""
    statements: list[str] = []

    def before(conn, cursor, statement, *args):
        statements.append(statement)

    target = db_session.bind.sync_connection
    event.listen(target, "before_cursor_execute", before)
    try:
        yield statements
    finally:
        event.remove(target, "before_cursor_execute", before)


async def test_pomodoro_costs(db_session, ctx, reference):
    """Tech-spec 02 · case 15."""
    sauce = reference["sauce"]

    [cost] = (await compute_costs(db_session, ctx, [sauce.id])).values()

    assert [line.cost for line in cost.lines] == [D("16.80"), D("2.10"), D("5.80"), D("1.20")]
    assert not cost.missing_cost
    financials = cost.financials
    assert financials.ingredients_cost == D("25.90")
    assert financials.consolidated_cost == D("30.90")
    assert financials.cost_per_unit == D("12.3600")
    assert financials.cost_per_dose == D("3.09")
    assert financials.cost_per_portion == D("2.59")
    assert financials.ingredients_cost_per_unit == D("10.3600")


async def test_pizza_costs(db_session, ctx, reference):
    """Tech-spec 02 · case 16."""
    pizza, sauce = reference["pizza"], reference["sauce"]

    cost = (await compute_costs(db_session, ctx, [pizza.id]))[pizza.id]

    sauce_line, mozzarella_line = cost.lines
    assert (sauce_line.cost, sauce_line.sub_recipe_id) == (D("2.47"), sauce.id)
    assert (mozzarella_line.cost, mozzarella_line.sub_recipe_id) == (D("6.00"), None)
    financials = cost.financials
    assert financials.ingredients_cost == D("8.47")
    assert financials.consolidated_cost == D("14.97")
    assert financials.suggested_price == D("41.92")
    assert financials.profit == D("27.03")
    assert financials.margin_percent == D("64.4")
    assert (financials.cmv_percent, financials.health) == (D("20.2"), Health.PROFITABLE)


async def test_a_new_average_cost_shows_on_the_next_read(db_session, ctx, reference, add_movement):
    """Tech-spec 02 · case 17."""
    pizza, sauce = reference["pizza"], reference["sauce"]
    await add_movement(
        reference["tomato"],
        movement_type="purchase",
        quantity="1000",
        total_value=D("10.00"),
        unit_cost=D("0.01"),
        average_cost_after=D("0.01"),
    )

    costs = await compute_costs(db_session, ctx, [pizza.id, sauce.id])

    assert costs[sauce.id].financials.consolidated_cost == D("34.10")
    assert costs[sauce.id].financials.cost_per_unit == D("13.6400")
    assert costs[pizza.id].lines[0].cost == D("2.73")


async def test_an_item_without_cost_counts_as_zero_with_a_warning(
    db_session, ctx, make_item, make_recipe, reference
):
    """Tech-spec 02 · case 18."""
    basil = await make_item(name="Manjericão")  # no ledger line at all
    sauce = await make_recipe(
        "Molho Verde", recipe_type=RecipeType.SUB_RECIPE, lines=[(reference["tomato"], 2000), (basil, 50)]
    )
    dish = await make_recipe("Bruschetta", lines=[(item_ref(sauce), 200)])

    costs = await compute_costs(db_session, ctx, [sauce.id, dish.id])

    basil_line = costs[sauce.id].lines[1]
    assert (basil_line.cost, basil_line.missing_cost) == (D("0.00"), True)
    assert costs[sauce.id].missing_cost
    assert costs[dish.id].lines[0].missing_cost
    assert costs[dish.id].missing_cost


async def test_three_levels_pass_the_cost_up(db_session, ctx, make_recipe, reference):
    """Tech-spec 02 · case 19."""
    base = await make_recipe("Base de Tomate", recipe_type=RecipeType.SUB_RECIPE, lines=[(reference["tomato"], 1000)])
    sauce = await make_recipe(
        "Molho da Casa",
        recipe_type=RecipeType.SUB_RECIPE,
        lines=[(item_ref(base), 500), (reference["onion"], 350)],
    )
    pizza = await make_recipe("Pizza da Casa", lines=[(item_ref(sauce), 200)])

    costs = await compute_costs(db_session, ctx, [pizza.id, sauce.id, base.id])

    base_unit = costs[base.id].financials.unit_cost_base
    assert base_unit == D("0.00336000")  # 8.40 / 2500 g
    assert costs[sauce.id].lines[0].cost == line_cost(D(500), base_unit) == D("1.68")
    sauce_unit = costs[sauce.id].financials.unit_cost_base
    assert sauce_unit == D("0.00151200")  # (1.68 + 2.10) / 2500 g
    assert costs[pizza.id].lines[0].cost == line_cost(D(200), sauce_unit) == D("0.30")


async def test_a_shared_sub_recipe_is_costed_once(db_session, ctx, make_recipe, reference, monkeypatch):
    """Tech-spec 02 · case 20."""
    sauce = reference["sauce"]
    other = await make_recipe("Lasanha", lines=[(item_ref(sauce), 300)])
    calls: list = []
    original = costing.financials_of

    def counted(recipe, ingredients):
        calls.append(recipe.id)
        return original(recipe, ingredients)

    monkeypatch.setattr(costing, "financials_of", counted)

    costs = await compute_costs(db_session, ctx, [reference["pizza"].id, other.id])

    assert calls.count(sauce.id) == 1
    assert costs[other.id].lines[0].cost == D("3.71")  # 300 g × 0.01236


async def test_recipes_of_another_company_are_absent(db_session, ctx, make_recipe, company_b):
    """Tech-spec 02 · case 21."""
    other = await make_recipe("Prato B", company=company_b)

    assert await compute_costs(db_session, ctx, [other.id]) == {}


async def test_cost_lines_without_a_saved_recipe(db_session, ctx, reference):
    """Tech-spec 02 · case 22."""
    lines = [
        DraftLine(item_id=reference["sauce"].inventory_item_id, gross_base=D(200)),
        DraftLine(item_id=reference["mozzarella"].id, gross_base=D(150)),
    ]

    result = await cost_lines(db_session, ctx, lines)

    assert [line.cost for line in result] == [D("2.47"), D("6.00")]
    assert result[0].sub_recipe_id == reference["sauce"].id


async def test_the_number_of_queries_does_not_grow_with_the_tree(db_session, ctx, make_item, add_balance, make_recipe):
    """Tech-spec 02 · case 23."""
    flour = await make_item(name="Farinha")
    await add_balance(flour, 10000, D("0.005"))
    # With an item that was never bought, as the tree has: only then the lineage is read (Inventory 62)
    single = await make_recipe("Pão", lines=[(flour, 500), (await make_item(name="Fermento"), 10)])
    chain = []
    previous = None
    for level in range(4):
        lines = [(flour, 100)] + ([(item_ref(previous), 100)] if previous else [])
        previous = await make_recipe(f"Base {level}", recipe_type=RecipeType.SUB_RECIPE, lines=lines)
        chain.append(previous)
    dishes = [await make_recipe(f"Prato {index}", lines=[(item_ref(previous), 50), (flour, 10)]) for index in range(15)]
    tree = [recipe.id for recipe in [*chain, *dishes, single]]
    await db_session.flush()

    with count_queries(db_session) as one:
        await compute_costs(db_session, ctx, [single.id])
    with count_queries(db_session) as twenty:
        costs = await compute_costs(db_session, ctx, tree)

    assert len(tree) == 20 and len(costs) == 20
    assert len(one) == len(twenty)
