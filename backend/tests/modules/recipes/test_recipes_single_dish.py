"""POST /recipes/{id}/single-dish and its preview (Tech-spec 28)."""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.database.model import Recipe, RecipeAuditLog, RecipeCategory, RecipeItem, RecipeType
from src.modules.recipes.public import get_production_recipes
from src.modules.sales.services.planning import LinkTarget, PlanProduct, _requirements
from tests.modules.recipes.conftest import RECIPES_URL

pytestmark = pytest.mark.anyio

D = Decimal


def _url(recipe_id, *, preview: bool = False) -> str:
    return f"{RECIPES_URL}/{recipe_id}/single-dish{'/preview' if preview else ''}"


@pytest.fixture
async def lasagna(ingredients, make_recipe) -> Recipe:
    """4 portions: 1,000 g of tomato (8.40) and 500 g of mozzarella (20.00); labor 10.00, extras 6.00
    and fees 3.00. Consolidated 47.40, 11.85 a portion."""
    return await make_recipe(
        "Lasanha",
        lines=[(ingredients["tomato"], 1000), (ingredients["mozzarella"], 500)],
        portions=4,
        labor_cost=D("10.00"),
        additional_costs=D("6.00"),
        other_fees=D("3.00"),
    )


@pytest.fixture
def send(client, as_admin):
    async def factory(recipe, mode: str = "divide", portions: int = 4, *, preview: bool = False, headers=None, **fields):
        body = {"mode": mode, "portions": portions} | fields
        return await client.post(_url(getattr(recipe, "id", recipe), preview=preview), json=body, headers=headers or as_admin)

    return factory


async def _lines(db_session, recipe) -> list[RecipeItem]:
    rows = await db_session.scalars(
        select(RecipeItem).where(RecipeItem.recipe_id == recipe.id).order_by(RecipeItem.position)
        .execution_options(populate_existing=True)
    )
    return list(rows)


async def test_divide_by_the_portions(send, lasagna, db_session):
    """Tech-spec 28 · case 01."""
    before = [(line.id, line.position) for line in await _lines(db_session, lasagna)]

    response = await send(lasagna)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["portions"], data["yield_quantity"], data["yield_unit"]) == (1, "1.000", "un")
    assert [(row["unit"], row["gross_quantity"], row["net_quantity"]) for row in data["items"]] == [
        ("g", "250.000", "250.000"), ("g", "125.000", "125.000"),
    ]
    financials = data["financials"]
    assert (financials["labor_cost"], financials["additional_costs"], financials["other_fees"]) == ("2.50", "1.50", "0.75")
    assert (financials["menu_price"], financials["markup"]) == ("42.00", "2.80")
    assert financials["consolidated_cost_per_portion"] == "11.85"
    assert [(line.id, line.position) for line in await _lines(db_session, lasagna)] == before


@pytest.mark.parametrize("mode", ["divide", "keep"])
@pytest.mark.parametrize("merge", [True, False])
async def test_the_preview_is_what_is_saved(send, lasagna, db_session, mode, merge):
    """Case 02."""
    response = await send(lasagna, mode, preview=True, merge_other_fees=merge)
    assert response.status_code == 200, response.text
    shown = response.json()["data"]
    await db_session.refresh(lasagna)
    assert (lasagna.portions, lasagna.labor_cost) == (4, D("10.00"))
    assert [line.gross_quantity for line in await _lines(db_session, lasagna)] == [1000, 500]

    saved = (await send(lasagna, mode, merge_other_fees=merge)).json()["data"]

    assert [(row["unit"], row["gross_quantity"]) for row in saved["items"]] == [
        (row["unit_after"], row["gross_after"]) for row in shown["items"]
    ]
    financials = saved["financials"]
    assert shown["after"] == {
        "labor_cost": financials["labor_cost"], "additional_costs": financials["additional_costs"],
        "other_fees": financials["other_fees"], "cost_per_dish": financials["consolidated_cost_per_portion"],
    }
    assert shown["portions"] == 4
    assert shown["before"] == {
        "labor_cost": "10.00", "additional_costs": "6.00", "other_fees": "3.00", "cost_per_dish": "11.85",
    }


async def test_a_small_quantity_changes_the_unit(send, ingredients, make_recipe, db_session):
    """Case 03."""
    recipe = await make_recipe("Pizza", lines=[(ingredients["tomato"], 50)], portions=8)
    [line] = await _lines(db_session, recipe)
    line.input_unit, line.gross_quantity, line.net_quantity = "kg", D("0.050"), D("0.040")
    await db_session.flush()

    [row] = (await send(recipe, portions=8, preview=True)).json()["data"]["items"]
    assert row == {"name": "Tomate Pelati", "unit_before": "kg", "gross_before": "0.050", "unit_after": "g", "gross_after": "6.250"}
    assert (await send(recipe, portions=8)).status_code == 200

    [line] = await _lines(db_session, recipe)
    assert (line.input_unit, line.gross_quantity, line.net_quantity, line.gross_base, line.correction_factor) == (
        "g", D("6.25"), D(5), D("6.25"), D("1.25"),
    )


async def test_keep_only_corrects_the_portions(send, lasagna):
    """Case 04: the cost of a dish was shown divided by mistake."""
    data = (await send(lasagna, "keep")).json()["data"]

    assert (data["portions"], [row["gross_quantity"] for row in data["items"]]) == (1, ["1000.000", "500.000"])
    financials = data["financials"]
    assert (financials["labor_cost"], financials["additional_costs"], financials["other_fees"]) == ("10.00", "6.00", "3.00")
    assert financials["consolidated_cost_per_portion"] == "47.40"


async def test_other_fees_join_the_extras(send, lasagna, make_recipe, ingredients):
    """Case 05: added before dividing, so the cents are rounded once."""
    recipe = await make_recipe(
        "Pizza", lines=[(ingredients["tomato"], 1000)], portions=4, additional_costs=D("1.02"), other_fees=D("1.02")
    )

    divided = (await send(recipe, merge_other_fees=True)).json()["data"]["financials"]
    kept = (await send(lasagna, "keep", merge_other_fees=True)).json()["data"]["financials"]

    assert (divided["additional_costs"], divided["other_fees"]) == ("0.51", "0.00")
    assert (kept["additional_costs"], kept["other_fees"], kept["consolidated_cost"]) == ("9.00", "0.00", "47.40")


async def _consumption_of_one_sale(db_session, ctx, recipe) -> dict:
    found = await get_production_recipes(db_session, ctx, [recipe.id])
    sold = PlanProduct(
        **{name: None for name in PlanProduct.__dataclass_fields__}
        | {"target_kind": LinkTarget.RECIPE, "recipe_id": recipe.id, "quantity": D(1)}
    )
    return {need.item_id: need.quantity for need in _requirements([sold], found)}


@pytest.mark.parametrize("old_yield", [1, 4])
@pytest.mark.parametrize("mode", ["divide", "keep"])
async def test_the_old_yield_becomes_one(send, ingredients, make_recipe, db_session, ctx, old_yield, mode):
    """Case 06: the sales divide the consumption by the yield."""
    recipe = await make_recipe(
        "Risoto", lines=[(ingredients["tomato"], 1000)], portions=4,
        yield_quantity=D(old_yield), yield_base=D(old_yield),
    )

    assert (await send(recipe, mode)).status_code == 200

    await db_session.refresh(recipe)
    assert (recipe.yield_quantity, recipe.yield_unit, recipe.yield_base) == (1, "un", 1)
    expected = D(250) if mode == "divide" else D(1000)
    assert await _consumption_of_one_sale(db_session, ctx, recipe) == {ingredients["tomato"].id: expected}


async def test_a_quantity_that_would_vanish(send, ingredients, make_recipe, db_session):
    """Case 07."""
    recipe = await make_recipe(
        "Pizza", lines=[(ingredients["tomato"], "0.001"), (ingredients["onion"], 100), (ingredients["garlic"], "0.001")], portions=4
    )

    for preview in (True, False):
        response = await send(recipe, preview=preview)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "SINGLE_DISH_QUANTITY_ZERO"
        assert response.json()["error"]["message"] == (
            "A quantidade de Tomate Pelati e Alho fica zerada depois de dividir. Ajuste a ficha antes."
        )
    await db_session.refresh(recipe)
    assert recipe.portions == 4


async def test_a_production_is_refused(send, ingredients, make_recipe):
    """Case 08."""
    sauce = await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, lines=[(ingredients["tomato"], 100)])

    response = await send(sauce, portions=10)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "RECIPE_NOT_FINAL_DISH")
    assert response.json()["error"]["message"] == "Só a ficha de um prato pode ser dividida."


async def test_the_recipe_changed_meanwhile(send, lasagna, db_session):
    """Case 09."""
    for portions in (3, 8):
        response = await send(lasagna, portions=portions)
        assert (response.status_code, response.json()["error"]["code"]) == (409, "RECIPE_PORTIONS_CHANGED")
    assert (await send(lasagna)).status_code == 200
    for preview in (True, False):
        again = await send(lasagna, preview=preview)
        assert (again.status_code, again.json()["error"]["message"]) == (
            409, "Esta ficha mudou. Abra de novo para ver como está.",
        )
    assert [line.gross_quantity for line in await _lines(db_session, lasagna)] == [250, 125]


async def test_two_applications_at_once(committed_recipes_company):
    """Case 10, with real commits."""
    data = committed_recipes_company
    owner = {"company_id": data["company"].id, "created_by": data["admin_id"]}
    async with data["factory"]() as session:
        category = RecipeCategory(**owner, name="Massas", normalized_name="massas")
        flour = InventoryItem(
            **owner, category_id=data["category"].id, group_id=data["group"].id, name="Farinha", normalized_name="farinha",
            base_unit="g", unit="kg",
        )
        session.add_all([category, flour])
        await session.flush()
        recipe = Recipe(
            **owner, code_number=1, recipe_type="final_dish", name="Pão", normalized_name="pao", category_id=category.id,
            yield_quantity=1, yield_unit="un", yield_base=1, portions=4, additional_costs=0, other_fees=0,
            markup=D("2.80"), menu_price=D(10),
        )
        session.add(recipe)
        await session.flush()
        session.add(
            RecipeItem(
                company_id=owner["company_id"], recipe_id=recipe.id, inventory_item_id=flour.id, position=0, input_unit="g",
                gross_quantity=400, net_quantity=400, correction_factor=1, gross_base=400,
            )
        )
        await session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        body = {"mode": "divide", "portions": 4}
        responses = await asyncio.gather(
            *(client.post(_url(recipe.id), json=body, headers=data["admin"]) for _ in range(3))
        )

    assert sorted(response.status_code for response in responses) == [200, 409, 409]
    async with data["factory"]() as session:
        assert (await _lines(session, recipe))[0].gross_quantity == 100


async def test_inactive_items_and_dishes_are_corrected_too(send, lasagna, ingredients, db_session):
    """Case 11."""
    ingredients["tomato"].is_active = False
    lasagna.is_active = False
    await db_session.flush()

    response = await send(lasagna)

    assert (response.status_code, response.json()["data"]["portions"]) == (200, 1)


async def test_who_can_and_where(send, lasagna, as_stockist, as_cook, as_admin_b):
    """Case 12."""
    for preview in (True, False):
        assert (await send(lasagna, preview=preview, headers=as_admin_b)).json()["error"]["code"] == "RECIPE_NOT_FOUND"
        assert (await send(uuid.uuid4(), preview=preview)).status_code == 404
        assert (await send(lasagna, preview=preview, headers=as_cook)).status_code == 403
    assert (await send(lasagna, headers=as_stockist)).status_code == 200


@pytest.mark.parametrize(
    "body",
    [
        {"mode": "divide", "portions": 1}, {"mode": "half", "portions": 4}, {"mode": "divide"},
        {"mode": "divide", "portions": 4, "extra": 1}, {"mode": "divide", "portions": 4, "merge_other_fees": "yes"},
    ],
)
async def test_invalid_bodies(client, as_admin, lasagna, body):
    """Case 13."""
    for preview in (True, False):
        response = await client.post(_url(lasagna.id, preview=preview), json=body, headers=as_admin)
        assert (response.status_code, response.json()["error"]["code"]) == (422, "VALIDATION_ERROR")


async def _entries(db_session, recipe) -> list[RecipeAuditLog]:
    return list(await db_session.scalars(select(RecipeAuditLog).where(RecipeAuditLog.recipe_id == recipe.id)))


async def test_the_division_goes_to_the_history(send, lasagna, ingredients, db_session, admin_a):
    """Tech-spec 32 · case 10."""
    await send(lasagna, preview=True)
    assert await _entries(db_session, lasagna) == []  # the preview writes nothing

    assert (await send(lasagna)).status_code == 200

    [entry] = await _entries(db_session, lasagna)
    assert (entry.action, entry.actor_name, entry.recipe_name) == ("single_dish", admin_a[0].name, "Lasanha")
    changes = dict(entry.changes)
    items = changes.pop("items")
    assert changes == {
        "portions": {"from": 4, "to": 1},
        "labor_cost": {"from": "10.00", "to": "2.50"},
        "additional_costs": {"from": "6.00", "to": "1.50"},
        "other_fees": {"from": "3.00", "to": "0.75"},
    }
    assert (items["added"], items["removed"]) == ([], [])
    assert [(row["name"], row["from"]["gross"], row["to"]["gross"]) for row in items["changed"]] == [
        (ingredients["tomato"].name, "1000.000", "250.000"),
        (ingredients["mozzarella"].name, "500.000", "125.000"),
    ]


async def test_keeping_the_quantities_goes_to_the_history(send, lasagna, db_session):
    """Tech-spec 32 · case 10: only the number of portions and the merged fees."""
    assert (await send(lasagna, "keep", merge_other_fees=True)).status_code == 200

    [entry] = await _entries(db_session, lasagna)
    assert entry.action == "single_dish"
    assert entry.changes == {
        "portions": {"from": 4, "to": 1},
        "additional_costs": {"from": "6.00", "to": "9.00"},
        "other_fees": {"from": "3.00", "to": "0.00"},
    }


async def test_a_refused_division_records_nothing(send, lasagna, db_session):
    """Tech-spec 32 · case 10: another number of portions."""
    assert (await send(lasagna, portions=5)).status_code == 409

    assert await _entries(db_session, lasagna) == []
