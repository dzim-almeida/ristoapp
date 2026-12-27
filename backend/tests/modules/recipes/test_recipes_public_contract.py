"""Public contract of the recipes module, used by production (Tech-spec 09 §10, cases 01 to 08)."""

import uuid
from decimal import Decimal

import pytest

from src.modules.inventory.public import Unit
from src.modules.recipes.database.model import RecipeType
from src.modules.recipes.public import (
    ProductionRecipeLine,
    ProductionRecipeType,
    TheoreticalCost,
    get_production_recipes,
    get_recipe_ids_in_category,
    get_theoretical_costs,
)
from src.modules.recipes.services.costing import compute_costs

pytestmark = pytest.mark.anyio


@pytest.fixture
def no_commit(db_session, monkeypatch):
    """The contract never commits: the caller's use case owns the transaction."""

    async def refuse() -> None:
        raise AssertionError("the recipes contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)


@pytest.fixture
async def rustic(make_item, add_balance, make_recipe, make_recipe_category, make_category):
    """Molho de Tomate Rústico: sub-recipe of 3 L in "Bases, Molhos & Caldos" with Tomate
    9000 g (0.008/g) and Cebola 600 g (0.005/g), labor R$ 20.00 and losses R$ 5.00."""
    tomate = await make_item(name="Tomate")
    cebola = await make_item(name="Cebola")
    await add_balance(tomate, 50000, Decimal("0.008"))
    await add_balance(cebola, 8000, Decimal("0.005"))
    category = await make_recipe_category(name="Bases, Molhos & Caldos")
    output = await make_item(name="Molho de Tomate Rústico", kind="semi_prepared", base_unit="ml", unit="l")
    recipe = await make_recipe(
        "Molho de Tomate Rústico",
        recipe_type=RecipeType.SUB_RECIPE,
        category=category,
        item=output,
        lines=[(tomate, 9000), (cebola, 600)],
        yield_quantity=Decimal(3),
        yield_unit="l",
        yield_base=Decimal(3000),
        labor_cost=Decimal("20.00"),
        losses_cost=Decimal("5.00"),
    )
    return {"recipe": recipe, "tomate": tomate, "cebola": cebola, "output": output, "category": category}


async def test_get_production_recipes_reads_what_an_order_copies(db_session, ctx, rustic, no_commit):
    """Case 01."""
    recipe = rustic["recipe"]

    [found] = (await get_production_recipes(db_session, ctx, [recipe.id])).values()

    assert (found.id, found.code, found.name, found.recipe_type, found.category_name, found.is_active) == (
        recipe.id,
        "REC-001",
        "Molho de Tomate Rústico",
        ProductionRecipeType.SUB_RECIPE,
        "Bases, Molhos & Caldos",
        True,
    )
    assert (found.output_item_id, found.yield_quantity, found.yield_unit, found.yield_base) == (
        rustic["output"].id,
        Decimal("3.000"),
        Unit.L,
        Decimal("3000.0000"),
    )
    assert found.lines == [
        ProductionRecipeLine(item_id=rustic["tomate"].id, gross_base=Decimal("9000.0000")),
        ProductionRecipeLine(item_id=rustic["cebola"].id, gross_base=Decimal("600.0000")),
    ]


async def test_production_recipes_bring_the_portions(db_session, ctx, rustic, make_recipe, no_commit):
    """Sales 24 · cases 01 and 02: doses of a sub-recipe and portions of a dish."""
    tray = await make_recipe("Travessa", lines=[(rustic["tomate"], 100)], portions=4)

    found = await get_production_recipes(db_session, ctx, [rustic["recipe"].id, tray.id])

    assert (found[rustic["recipe"].id].portions, found[tray.id].portions) == (10, 4)


async def test_get_production_recipes_returns_any_type_and_status_of_the_company(
    db_session, ctx, rustic, make_recipe, company_b
):
    """Case 02 (D1)."""
    dish = await make_recipe("Pizza Margherita", lines=[(rustic["tomate"], 100)])
    inactive = await make_recipe("Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, is_active=False)
    other = await make_recipe("Molho B", recipe_type=RecipeType.SUB_RECIPE, company=company_b)

    found = await get_production_recipes(db_session, ctx, [dish.id, inactive.id, other.id, uuid.uuid4()])

    assert set(found) == {dish.id, inactive.id}
    assert (found[dish.id].recipe_type, found[dish.id].output_item_id) == (ProductionRecipeType.FINAL_DISH, None)
    assert found[inactive.id].is_active is False


async def test_a_semi_prepared_line_is_not_expanded(db_session, ctx, rustic, make_item, add_balance, make_recipe):
    """Case 03 (D4)."""
    caldo = await make_recipe("Caldo Base", recipe_type=RecipeType.SUB_RECIPE, lines=[(rustic["cebola"], 300)])
    caldo_item = type("Ref", (), {"id": caldo.inventory_item_id})()
    risoto = await make_recipe(
        "Base de Risoto", recipe_type=RecipeType.SUB_RECIPE, lines=[(caldo_item, 500), (rustic["tomate"], 100)]
    )

    found = (await get_production_recipes(db_session, ctx, [risoto.id]))[risoto.id]

    assert [line.item_id for line in found.lines] == [caldo.inventory_item_id, rustic["tomate"].id]


async def test_an_empty_list_skips_the_database(db_session, ctx, monkeypatch):
    """Case 04."""

    async def refuse(*args, **kwargs):
        raise AssertionError("no query expected")

    for name in ("execute", "scalars", "scalar"):
        monkeypatch.setattr(db_session, name, refuse)

    assert await get_production_recipes(db_session, ctx, []) == {}
    assert await get_theoretical_costs(db_session, ctx, []) == {}


async def test_theoretical_cost_leaves_the_recipe_labor_and_losses_out(db_session, ctx, rustic, no_commit):
    """Case 05 (D2)."""
    recipe = rustic["recipe"]

    costs = await get_theoretical_costs(db_session, ctx, [recipe.id])

    assert costs == {
        recipe.id: TheoreticalCost(
            ingredients_cost=Decimal("75.00"),
            ingredients_unit_cost_base=Decimal("0.02500000"),
            missing_cost=False,
        )
    }


async def test_a_sub_recipe_line_enters_at_its_consolidated_cost(db_session, ctx, rustic, make_recipe):
    """Case 06: the Caldo has labor, which reaches the recipe that uses it."""
    caldo = await make_recipe(
        "Caldo Base",
        recipe_type=RecipeType.SUB_RECIPE,
        lines=[(rustic["cebola"], 1000)],
        labor_cost=Decimal("10.00"),
    )
    caldo_item = type("Ref", (), {"id": caldo.inventory_item_id})()
    risoto = await make_recipe(
        "Base de Risoto", recipe_type=RecipeType.SUB_RECIPE, lines=[(caldo_item, 500), (rustic["tomate"], 1000)]
    )

    costs = await get_theoretical_costs(db_session, ctx, [risoto.id])
    expected = (await compute_costs(db_session, ctx, [risoto.id]))[risoto.id]

    # Caldo: (5.00 + 10.00) ÷ 2500 g = 0.006/g → 500 g = 3.00; Tomate 1000 g = 8.00
    assert costs[risoto.id].ingredients_cost == expected.ingredients_cost == Decimal("11.00")
    assert costs[risoto.id].ingredients_unit_cost_base == Decimal("0.00440000")


async def test_an_item_without_average_cost_counts_as_zero(db_session, ctx, rustic, make_item, make_recipe):
    """Case 07."""
    sal = await make_item(name="Sal")
    recipe = await make_recipe(
        "Molho Simples", recipe_type=RecipeType.SUB_RECIPE, lines=[(sal, 50), (rustic["tomate"], 1000)]
    )

    cost = (await get_theoretical_costs(db_session, ctx, [recipe.id]))[recipe.id]

    assert (cost.ingredients_cost, cost.missing_cost) == (Decimal("8.00"), True)


async def test_neither_function_commits(db_session, ctx, rustic, no_commit):
    """Case 08."""
    await get_production_recipes(db_session, ctx, [rustic["recipe"].id])
    await get_theoretical_costs(db_session, ctx, [rustic["recipe"].id])


async def test_recipe_ids_in_a_category_of_any_type_and_status(
    db_session, ctx, rustic, make_recipe, make_recipe_category, company_b, no_commit
):
    """The production list filters by the category the recipe is in now."""
    category = rustic["category"]
    inactive = await make_recipe("Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, category=category, is_active=False)
    dish = await make_recipe("Lasanha", category=category)
    await make_recipe("Pão", category=await make_recipe_category(name="Padaria"))
    other = await make_recipe_category(company_b, name="Bases, Molhos & Caldos")

    found = await get_recipe_ids_in_category(db_session, ctx, category.id)

    assert set(found) == {rustic["recipe"].id, inactive.id, dish.id}
    assert await get_recipe_ids_in_category(db_session, ctx, other.id) == []
    assert await get_recipe_ids_in_category(db_session, ctx, uuid.uuid4()) == []


# --- shelf lives (Tech-spec 10 §6.4) ------------------------------------------------------------


async def test_production_recipes_bring_the_shelf_lives_in_order(
    db_session, ctx, rustic, make_conservation_mode, no_commit
):
    """Tech-spec 10 · case 21."""
    from src.modules.recipes.database.model import RecipeShelfLife
    from src.modules.recipes.public import ProductionShelfLife

    recipe = rustic["recipe"]
    frozen = await make_conservation_mode(name="Congelado", temperature_range="−18 °C", default_hours=720, max_hours=None)
    db_session.add(
        RecipeShelfLife(
            company_id=recipe.company_id, recipe_id=recipe.id, conservation_mode_id=frozen.id, position=1, shelf_life_hours=480
        )
    )
    await db_session.flush()

    [found] = (await get_production_recipes(db_session, ctx, [recipe.id])).values()

    assert [(line.name, line.temperature_range, line.hours) for line in found.shelf_lives] == [
        ("Refrigerado", "até 4 °C", 72),
        ("Congelado", "−18 °C", 480),
    ]
    assert all(isinstance(line, ProductionShelfLife) for line in found.shelf_lives)


async def test_sub_recipe_without_shelf_life_comes_with_an_empty_list(db_session, ctx, make_recipe, no_commit):
    """Tech-spec 10 · case 22."""
    old = await make_recipe("Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, with_shelf_life=False)

    [found] = (await get_production_recipes(db_session, ctx, [old.id])).values()

    assert found.shelf_lives == []
