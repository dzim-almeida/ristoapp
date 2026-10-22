"""Recursive reads and the rules of the recipe tree (Tech-spec 02 §6.3, §6.6)."""

import pytest

from src.core.errors import AppError
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import RecipeType
from src.modules.recipes.services.tree import DraftLineRef, RecipeRef, check_cycles, check_depth
from tests.modules.recipes.conftest import item_ref
from tests.modules.recipes.test_recipe_costing import count_queries

pytestmark = pytest.mark.anyio


def ref(recipe) -> RecipeRef:
    return RecipeRef(id=recipe.id, recipe_type=RecipeType(recipe.recipe_type), inventory_item_id=recipe.inventory_item_id)


def lines_of(*items) -> list[DraftLineRef]:
    return [DraftLineRef(index=index, item_id=item.id) for index, item in enumerate(items)]


@pytest.fixture
async def tree(make_item, make_recipe) -> dict:
    """Pizza -> Molho Pomodoro -> Base de Tomate; the tomato goes straight into the sauce."""
    tomato = await make_item(name="Tomate Pelati")
    garlic = await make_item(name="Alho")
    base = await make_recipe("Base de Tomate", recipe_type=RecipeType.SUB_RECIPE, lines=[(garlic, 40)])
    sauce = await make_recipe(
        "Molho Pomodoro", recipe_type=RecipeType.SUB_RECIPE, lines=[(tomato, 2000), (item_ref(base), 500)]
    )
    pizza = await make_recipe("Pizza", lines=[(item_ref(sauce), 200)])
    return {"tomato": tomato, "garlic": garlic, "base": base, "sauce": sauce, "pizza": pizza}


@pytest.fixture
def chain(make_item, make_recipe):
    """Sub-recipes S1 -> S2 -> ... -> Sn (Sn uses only a raw item). Returns [S1, ..., Sn]."""

    async def build(size: int, prefix: str = "S"):
        flour = await make_item(name=f"Farinha {prefix}")
        recipes = []
        below = None
        for level in range(size, 0, -1):
            lines = [(item_ref(below), 100)] if below else [(flour, 100)]
            below = await make_recipe(f"{prefix}{level}", recipe_type=RecipeType.SUB_RECIPE, lines=lines)
            recipes.insert(0, below)
        return recipes

    return build


async def _refused(call) -> AppError:
    with pytest.raises(AppError) as exc_info:
        await call
    return exc_info.value


async def test_closure_down(db_session, company_a, tree):
    """Tech-spec 02 · case 24."""
    closure = await repository.closure_down(db_session, company_id=company_a.id, recipe_ids=[tree["pizza"].id])

    assert closure == {tree["pizza"].id, tree["sauce"].id, tree["base"].id}


async def test_where_used(db_session, company_a, tree):
    """Tech-spec 02 · case 25."""
    used = await repository.where_used(db_session, company_id=company_a.id, item_ids=[tree["tomato"].id])

    assert used == {tree["sauce"].id: 1, tree["pizza"].id: 2}


async def test_a_cycle_through_another_sub_recipe_is_refused(db_session, ctx, tree):
    """Tech-spec 02 · case 26."""
    base, sauce = tree["base"], tree["sauce"]

    error = await _refused(
        check_cycles(db_session, ctx, recipe=ref(base), lines=lines_of(tree["garlic"], item_ref(sauce)))
    )

    assert (error.status_code, error.code) == (422, "CIRCULAR_REFERENCE")
    assert error.message == "Referência circular: Base de Tomate → Molho Pomodoro → Base de Tomate."
    assert error.field == "items.1.inventory_item_id"


async def test_a_sub_recipe_using_its_own_item_is_refused(db_session, ctx, tree):
    """Tech-spec 02 · case 27."""
    sauce = tree["sauce"]

    error = await _refused(check_cycles(db_session, ctx, recipe=ref(sauce), lines=lines_of(item_ref(sauce))))

    assert error.code == "CIRCULAR_REFERENCE"
    assert error.message == "Referência circular: Molho Pomodoro → Molho Pomodoro."
    assert error.field == "items.0.inventory_item_id"


async def test_new_recipes_and_final_dishes_skip_the_cycle_check(db_session, ctx, tree):
    """Tech-spec 02 · case 28."""
    lines = lines_of(item_ref(tree["sauce"]))

    with count_queries(db_session) as statements:
        await check_cycles(db_session, ctx, recipe=None, lines=lines)
        await check_cycles(db_session, ctx, recipe=ref(tree["pizza"]), lines=lines)

    assert statements == []


async def test_a_dish_over_five_sub_recipes_is_accepted(db_session, ctx, chain):
    """Tech-spec 02 · case 29."""
    recipes = await chain(5)

    await check_depth(db_session, ctx, recipe=None, recipe_type=RecipeType.FINAL_DISH, lines=lines_of(item_ref(recipes[0])))


async def test_a_sixth_level_below_the_chain_is_refused(db_session, ctx, chain):
    """Tech-spec 02 · case 30."""
    recipes = await chain(5)
    [extra] = await chain(1, prefix="Extra")

    error = await _refused(
        check_depth(
            db_session, ctx, recipe=ref(recipes[4]), recipe_type=RecipeType.SUB_RECIPE, lines=lines_of(item_ref(extra))
        )
    )

    assert (error.status_code, error.code, error.field) == (422, "MAX_DEPTH_EXCEEDED", "items")
    assert error.message == "A composição passa do limite de 5 níveis de sub-receitas."


async def test_a_new_dish_on_chains_of_five_and_six(db_session, ctx, chain):
    """Tech-spec 02 · case 31."""
    five = await chain(5)
    six = await chain(6, prefix="T")  # written straight, past the limit

    await check_depth(db_session, ctx, recipe=None, recipe_type=RecipeType.FINAL_DISH, lines=lines_of(item_ref(five[0])))
    error = await _refused(
        check_depth(db_session, ctx, recipe=None, recipe_type=RecipeType.FINAL_DISH, lines=lines_of(item_ref(six[0])))
    )

    assert error.code == "MAX_DEPTH_EXCEEDED"


async def test_levels_above_follow_the_longest_chain(db_session, ctx, chain, make_recipe):
    """Levels above use the longest chain, also when a shorter one reaches the same recipe
    (Revision 2 of the spec)."""
    recipes = await chain(4)  # S1 -> S2 -> S3 -> S4
    # S1 also uses S4 directly: shortest distance 1, longest 3
    await make_recipe(
        "S0", recipe_type=RecipeType.SUB_RECIPE, lines=[(item_ref(recipes[0]), 10), (item_ref(recipes[3]), 10)]
    )
    [extra] = await chain(1, prefix="Extra")

    # S0 -> S1 -> S2 -> S3 -> S4: 4 levels above S4; S4 + Extra would make 6
    error = await _refused(
        check_depth(
            db_session, ctx, recipe=ref(recipes[3]), recipe_type=RecipeType.SUB_RECIPE, lines=lines_of(item_ref(extra))
        )
    )

    assert error.code == "MAX_DEPTH_EXCEEDED"
