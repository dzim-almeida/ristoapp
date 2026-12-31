"""One sale is one portion, as the recipe screen counts it (Sales 24 §10, cases 03 to 09)."""

from datetime import date
from decimal import Decimal as D

import pytest
from sqlalchemy import select, update

from src.modules.recipes.database.model import Recipe
from src.modules.recipes.public import get_dish_financials
from src.modules.sales.database.model import SalePostingProduct
from src.modules.sales.public import SalesWindow, get_sales_summaries
from tests.modules.sales.conftest import SALES_URL, manual_body, recipe_line, resale_line

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"
DAY = date(2026, 11, 10)

# (portions, yield_base, expected grams of one sold, of a recipe of 1200 g)
SHAPES = [(1, 1, "1.200"), (4, 1, "0.300"), (1, 2, "1.200"), (4, 2, "0.300")]


async def preview(client, headers, body: dict) -> dict:
    response = await client.post(f"{URL}/preview", json=body, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def confirm(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def expected(data: dict) -> dict[str, tuple[str, str]]:
    return {item["name"]: (item["requested"], item["total_value"]) for item in data["items"]}


@pytest.fixture
def tray(kitchen, make_recipe):
    async def make(portions: int = 4, yield_base: int = 1, grams: int = 1200):
        return await make_recipe(
            "Travessa", lines=[(kitchen["farinha"], grams)], portions=portions, yield_quantity=D(yield_base),
            yield_base=D(yield_base),
        )  # fmt: skip

    return make


@pytest.mark.parametrize(("portions", "yield_base", "requested"), SHAPES)
async def test_one_sold_is_one_portion_at_the_cost_of_the_recipe(
    client, as_admin, db_session, ctx, tray, portions, yield_base, requested
):
    """Cases 03 and 04."""
    dish = await tray(portions, yield_base)

    data = await confirm(client, as_admin, manual_body(recipe_line(dish, "1")))

    unit_cost = (await get_dish_financials(db_session, ctx, [dish.id]))[dish.id].unit_cost
    recorded = await db_session.scalar(
        select(SalePostingProduct.unit_cost).where(SalePostingProduct.posting_id == data["id"])
    )
    assert expected(data) == {"Farinha": (requested, str(unit_cost))}
    assert recorded == unit_cost


async def test_the_review_shows_what_the_confirmation_stores(client, as_admin, tray):
    """Case 05."""
    body = manual_body(recipe_line(await tray(), "3"))

    reviewed = expected(await preview(client, as_admin, body))
    stored = expected(await confirm(client, as_admin, body))

    assert reviewed == stored == {"Farinha": ("0.900", "9.00")}


@pytest.mark.parametrize(("quantity", "requested"), [("1", "0.033"), ("3", "0.100")])
async def test_a_share_that_is_not_exact_rounds_once(client, as_admin, tray, quantity, requested):
    """Case 06."""
    data = await confirm(client, as_admin, manual_body(recipe_line(await tray(portions=3, grams=100), quantity)))

    assert expected(data)["Farinha"][0] == requested


async def test_a_preparation_is_shared_too(client, as_admin, kitchen, make_recipe):
    """Case 07: it stays one item, without going down to its ingredients."""
    dish = await make_recipe("Lasanha", lines=[(kitchen["molho"], 800), (kitchen["queijo"], 400)], portions=4)

    data = await confirm(client, as_admin, manual_body(recipe_line(dish, "1")))

    assert {name: requested for name, (requested, _) in expected(data).items()} == {
        "Molho Base": "0.200", "Queijo": "0.100",
    }  # fmt: skip


async def test_a_stored_posting_does_not_follow_the_recipe(client, as_admin, db_session, ctx, kitchen, tray):
    """Case 08."""
    dish = await tray()
    data = await confirm(client, as_admin, manual_body(recipe_line(dish, "2"), start=DAY, end=DAY))

    await db_session.execute(update(Recipe).where(Recipe.id == dish.id).values(portions=1))

    detail = (await client.get(f"{URL}/{data['id']}", headers=as_admin)).json()["data"]
    flour = kitchen["farinha"].id
    summary = (await get_sales_summaries(db_session, ctx, {"day": SalesWindow(DAY, DAY)}))["day"]
    assert expected(detail) == expected(data) == {"Farinha": ("0.600", "6.00")}
    assert summary.items is not None
    assert summary.items[flour].quantity == D(600)


async def test_a_resale_item_stays_one_to_one(client, as_admin, kitchen, tray):
    """Case 09."""
    data = await confirm(client, as_admin, manual_body(recipe_line(await tray(), "1"), resale_line(kitchen["coca"], "2")))

    assert expected(data) == {"Farinha": ("0.300", "3.00"), "Coca Lata": ("2.000", "8.00")}
