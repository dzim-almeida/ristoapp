"""The cost and the menu price of each product, recorded at the confirmation (Sales 23 §10)."""

from decimal import Decimal as D

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from src.modules.recipes.database.model import Recipe, RecipeItem
from src.modules.recipes.public import get_dish_financials
from src.modules.sales.database.model import SalePosting, SalePostingProduct
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, recipe_line, resale_line, sold

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"
PRODUCT_KEYS = {
    "position", "code", "name", "quantity", "unit_price", "revenue", "target_kind", "recipe_code", "recipe_name", "item_id",
}  # fmt: skip


async def confirm(client, headers, body: dict) -> dict:
    response = await client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def recorded(db_session, posting_id: str) -> list[tuple]:
    """(unit_cost, menu_price, missing_cost) of each product, as stored."""
    rows = await db_session.execute(
        select(SalePostingProduct.unit_cost, SalePostingProduct.menu_price, SalePostingProduct.missing_cost)
        .where(SalePostingProduct.posting_id == posting_id)
        .order_by(SalePostingProduct.position)
    )
    return [tuple(row) for row in rows]


async def test_a_dish_keeps_the_numbers_of_its_recipe(client, as_admin, db_session, ctx, kitchen, link_recipe):
    """Case 01: by file and by the manual entry."""
    pizza = kitchen["pizza"]
    await link_recipe("1577", pizza)
    dish = (await get_dish_financials(db_session, ctx, [pizza.id]))[pizza.id]

    by_file = await confirm(client, as_admin, file_body(sold("1577", "PIZZA GRANDE", "10")))
    by_hand = await confirm(client, as_admin, manual_body(recipe_line(pizza, "3")))

    expected = [(dish.unit_cost, dish.menu_price, dish.missing_cost)]
    assert dish.unit_cost > 0
    assert await recorded(db_session, by_file["id"]) == expected
    assert await recorded(db_session, by_hand["id"]) == expected


async def test_a_dish_of_four_portions_costs_one_portion(client, as_admin, db_session, kitchen, make_recipe):
    """Case 02: 1200 g at 0.010 is 12.00 for four portions."""
    tray = await make_recipe("Travessa", lines=[(kitchen["farinha"], 1200)], portions=4)

    data = await confirm(client, as_admin, manual_body(recipe_line(tray, "1")))

    assert await recorded(db_session, data["id"]) == [(D("3.00"), D("42.00"), False)]


async def test_a_dish_with_an_ingredient_without_cost(client, as_admin, db_session, kitchen, make_item, make_recipe):
    """Case 03."""
    salt = await make_item(name="Sal")
    dish = await make_recipe("Pão", lines=[(kitchen["farinha"], 500), (salt, 10)])

    data = await confirm(client, as_admin, manual_body(recipe_line(dish, "1")))

    assert await recorded(db_session, data["id"]) == [(D("5.00"), D("42.00"), True)]


async def test_a_resale_item_keeps_its_average_cost(client, as_admin, db_session, make_item, with_cost):
    """Case 04: 8 places, no menu price."""
    water = await make_item(name="Água", base_unit="un", unit="un", is_resale=True)
    await with_cost(water, 40, "3.45678912")

    data = await confirm(client, as_admin, manual_body(resale_line(water, "2")))

    assert await recorded(db_session, data["id"]) == [(D("3.45678912"), None, False)]


async def test_a_resale_item_without_cost(client, as_admin, db_session, make_item):
    """Case 05."""
    water = await make_item(name="Água", base_unit="un", unit="un", is_resale=True)

    data = await confirm(client, as_admin, manual_body(resale_line(water, "2")))

    assert await recorded(db_session, data["id"]) == [(D(0), None, True)]


async def test_an_ignored_product_keeps_nothing(client, as_admin, db_session, kitchen, link_recipe, make_link):
    """Case 06."""
    await link_recipe("1577", kitchen["pizza"])
    await make_link(key="99", code="99", name="TAXA", target_kind="ignore")

    data = await confirm(client, as_admin, file_body(sold("1577", "PIZZA GRANDE", "1"), sold("99", "TAXA", "1")))

    dish, ignored = await recorded(db_session, data["id"])
    assert dish[0] is not None
    assert ignored == (None, None, None)


async def test_later_changes_do_not_reach_the_sale(client, as_admin, db_session, kitchen, with_cost):
    """Case 07: a dearer purchase, another recipe and a new menu price."""
    pizza = kitchen["pizza"]
    data = await confirm(client, as_admin, manual_body(recipe_line(pizza, "1"), resale_line(kitchen["coca"], "1")))
    before = await recorded(db_session, data["id"])

    await with_cost(kitchen["farinha"], 1000, "0.500")
    await with_cost(kitchen["coca"], 10, "9.00")
    await db_session.execute(update(RecipeItem).where(RecipeItem.recipe_id == pizza.id).values(gross_base=D(900)))
    await db_session.execute(update(Recipe).where(Recipe.id == pizza.id).values(menu_price=D("99.00")))
    later = await confirm(client, as_admin, manual_body(recipe_line(pizza, "1"), resale_line(kitchen["coca"], "1")))

    assert await recorded(db_session, data["id"]) == before
    assert await recorded(db_session, later["id"]) != before


async def test_an_inactive_dish_keeps_its_cost(client, as_admin, db_session, kitchen, link_recipe):
    """Case 08: accepted with a warning, so the cost is recorded too."""
    await link_recipe("1577", kitchen["pizza"])
    await db_session.execute(update(Recipe).where(Recipe.id == kitchen["pizza"].id).values(is_active=False))

    data = await confirm(client, as_admin, file_body(sold("1577", "PIZZA GRANDE", "1")))

    assert await recorded(db_session, data["id"]) == [(D("9.80"), D("42.00"), False)]


async def test_the_answers_do_not_change(client, as_admin, kitchen):
    """Case 09."""
    data = await confirm(client, as_admin, manual_body(recipe_line(kitchen["pizza"], "1")))
    detail = (await client.get(f"{URL}/{data['id']}", headers=as_admin)).json()["data"]

    assert set(data["products"][0]) == set(detail["products"][0]) == PRODUCT_KEYS


@pytest.mark.parametrize(
    ("target", "columns"),
    [
        ("recipe", {"unit_cost": D(1), "menu_price": D(1)}),
        ("recipe", {"unit_cost": D(1), "missing_cost": False}),
        ("recipe", {"menu_price": D(1), "missing_cost": False}),
        ("recipe", {"unit_cost": D(-1), "menu_price": D(1), "missing_cost": False}),
        ("recipe", {"unit_cost": D(1), "menu_price": D(0), "missing_cost": False}),
        ("resale_item", {"unit_cost": D(1), "menu_price": D(1), "missing_cost": False}),
        ("ignore", {"unit_cost": D(1), "missing_cost": False}),
    ],
)
async def test_the_columns_agree_with_the_destination(db_session, company_a, kitchen, make_posting, target, columns):
    """Case 10."""
    posting = await make_posting()
    destination = {
        "recipe": {"recipe_id": kitchen["pizza"].id, "recipe_code": "REC-001", "recipe_name": "Pizza Grande"},
        "resale_item": {"item_id": kitchen["coca"].id},
        "ignore": {},
    }[target]
    with pytest.raises(IntegrityError) as refused:
        async with db_session.begin_nested():
            db_session.add(
                SalePostingProduct(
                    company_id=company_a.id, posting_id=posting.id, position=1, product_name="Produto", quantity=D(1),
                    target_kind=target, **destination, **columns,
                )  # fmt: skip
            )
            await db_session.flush()

    assert refused.value.orig.diag.constraint_name == "ck_sale_posting_products_cost_columns_consistent"


async def test_each_company_records_its_own_cost(
    client, as_admin, as_admin_b, db_session, company_a, company_b, make_category, make_item, with_cost, make_recipe
):
    """Case 11."""
    category_b = await make_category(company_b, name="Secos")
    dishes = {}
    for company, category, cost in ((company_a, None, "0.010"), (company_b, category_b, "0.050")):
        flour = await make_item(company, category, name="Farinha")
        await with_cost(flour, 1000, cost)
        dishes[company.id] = await make_recipe("Pão", company=company, lines=[(flour, 100)])

    await confirm(client, as_admin, manual_body(recipe_line(dishes[company_a.id], "1")))
    await confirm(client, as_admin_b, manual_body(recipe_line(dishes[company_b.id], "1")))

    rows = await db_session.execute(
        select(SalePosting.company_id, SalePostingProduct.company_id, SalePostingProduct.unit_cost).join(
            SalePostingProduct, SalePostingProduct.posting_id == SalePosting.id
        )
    )
    assert {tuple(row) for row in rows} == {
        (company_a.id, company_a.id, D("1.00")),
        (company_b.id, company_b.id, D("5.00")),
    }
