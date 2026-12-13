"""POST /recipes and GET /recipes/{recipe_id} (Tech-spec 03 §4.1 to §4.5)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.recipes.database.model import Recipe, RecipeType
from tests.modules.recipes.conftest import RECIPES_URL, error, item_ref, pizza_body, sauce_body

pytestmark = pytest.mark.anyio

ITEMS_URL = "/api/v1/inventory/items"


def detail_fields(response) -> list[str]:
    return [detail["field"] for detail in error(response)["details"]]


async def _count(db_session, model, company) -> int:
    return await db_session.scalar(select(func.count()).select_from(model).where(model.company_id == company.id))


async def test_create_the_sauce(client, as_stockist, recipe_category, ingredients):
    """Tech-spec 03 · case 01."""
    response = await client.post(RECIPES_URL, json=sauce_body(recipe_category.id, ingredients), headers=as_stockist)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert (data["code"], data["recipe_type"], data["yield_unit"]) == ("REC-001", "sub_recipe", "kg")
    assert data["financials"] == {
        "ingredients_cost": "25.90",
        "cost_per_portion": "2.59",
        "ingredients_cost_per_unit": "10.3600",
        "labor_cost": "5.00",
        "losses_cost": "0.00",
        "consolidated_cost": "30.90",
        "cost_per_unit": "12.3600",
        "cost_per_dose": "3.09",
    }
    assert data["inventory_item"]["unit"] == "kg"
    assert data["inventory_item"]["is_active"] is True
    assert [line["cost"] for line in data["items"]] == ["16.80", "2.10", "5.80", "1.20"]
    assert [step["text"] for step in data["steps"]] == [
        "Refogar o alho e a cebola no azeite.",
        "Juntar o tomate e cozinhar por 40 minutos.",
    ]


async def test_the_sauce_item_in_the_inventory(client, as_admin, created_sauce):
    """Tech-spec 03 · case 02."""
    response = await client.get(f"{ITEMS_URL}/{created_sauce['inventory_item']['id']}", headers=as_admin)

    item = response.json()["data"]
    assert (item["kind"], item["name"], item["category"]["name"]) == ("semi_prepared", "Molho Pomodoro", "Massas")  # the sub-recipe's category (Tech-spec 20)
    assert Decimal(item["stock"]) == Decimal("5.000")
    assert Decimal(item["average_cost"]) == Decimal("12.36")  # per kg
    assert (Decimal(item["min_stock"]), Decimal(item["max_stock"])) == (Decimal(2), Decimal(10))


async def test_create_the_pizza(client, as_admin, recipe_category, ingredients, created_sauce):
    """Tech-spec 03 · case 03."""
    body = pizza_body(recipe_category.id, created_sauce["inventory_item"]["id"], ingredients["mozzarella"].id)

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["code"] == "REC-002"
    sauce_line, mozzarella_line = data["items"]
    assert sauce_line["inventory_item"]["sub_recipe_id"] == created_sauce["id"]
    assert (sauce_line["cost"], sauce_line["correction_factor"]) == ("2.47", "1.0000")
    assert mozzarella_line["correction_factor"] == "1.0667"
    assert (mozzarella_line["gross_quantity"], mozzarella_line["net_quantity"]) == ("160.000", "150.000")
    assert mozzarella_line["cost"] == "6.40"  # the gross quantity: 160 g × R$ 0.04
    financials = data["financials"]
    assert financials["ingredients_cost"] == "8.87"
    assert financials["consolidated_cost"] == "15.37"  # 8.87 + 3.50 + 1.80 + 1.20
    assert financials["suggested_price"] == "43.04"
    assert (financials["profit"], financials["cmv_percent"], financials["health"]) == ("26.63", "21.1", "profitable")
    assert data["serving_container"] == "Prato raso 30 cm"


async def test_the_pizza_line_keeps_the_gross_base(db_session, created_pizza):
    """Tech-spec 03 · case 03 (gross_base)."""
    from src.modules.recipes.database.model import RecipeItem

    rows = (
        await db_session.scalars(
            select(RecipeItem).where(RecipeItem.recipe_id == uuid.UUID(created_pizza["id"])).order_by(RecipeItem.position)
        )
    ).all()

    assert [row.gross_base for row in rows] == [Decimal(200), Decimal(160)]


async def test_sub_recipe_without_initial_stock(client, as_admin, db_session, recipe_category, ingredients):
    """Tech-spec 03 · case 04."""
    body = sauce_body(recipe_category.id, ingredients, initial_stock="0")

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 201
    item_id = uuid.UUID(response.json()["data"]["inventory_item"]["id"])
    lines = await db_session.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.item_id == item_id))
    assert lines == 0


async def test_initial_stock_without_theoretical_cost(
    client, as_admin, db_session, company_a, recipe_category, ingredients, make_item
):
    """Tech-spec 03 · case 05."""
    basil = await make_item(name="Manjericão")  # no cost at all
    body = sauce_body(
        recipe_category.id,
        ingredients,
        items=[{"inventory_item_id": str(basil.id), "unit": "g", "gross_quantity": "100", "correction_factor": "1.00"}],
        labor_cost="0.00",
    )
    items_before = await _count(db_session, InventoryItem, company_a)

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("THEORETICAL_COST_REQUIRED", "initial_stock")
    assert await _count(db_session, InventoryItem, company_a) == items_before
    assert await _count(db_session, Recipe, company_a) == 0


@pytest.mark.parametrize(
    ("is_active", "message"),
    [
        (True, "Já existe uma ficha com este nome."),
        (False, "Já existe uma ficha inativa com este nome. Reative-a em vez de cadastrar outra."),
    ],
)
async def test_a_taken_recipe_name(client, as_admin, recipe_category, ingredients, make_recipe, is_active, message):
    """Tech-spec 03 · case 06."""
    await make_recipe("Pizza Margherita", is_active=is_active)
    body = pizza_body(recipe_category.id, ingredients["tomato"].id, ingredients["mozzarella"].id, name="pizza margherita")

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["field"], error(response)["message"]) == (
        "RECIPE_ALREADY_EXISTS",
        "name",
        message,
    )


@pytest.mark.parametrize(
    ("is_active", "message"),
    [(True, "Já existe um insumo com este nome."), (False, "Já existe um insumo inativo com este nome.")],
)
async def test_a_sub_recipe_with_the_name_of_an_item(
    client, as_admin, db_session, company_a, recipe_category, ingredients, make_item, is_active, message
):
    """Tech-spec 03 · case 07."""
    await make_item(name="Molho Pomodoro", is_active=is_active)
    items_before = await _count(db_session, InventoryItem, company_a)

    response = await client.post(RECIPES_URL, json=sauce_body(recipe_category.id, ingredients), headers=as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["field"], error(response)["message"]) == (
        "ITEM_ALREADY_EXISTS",
        "name",
        message,
    )
    assert await _count(db_session, InventoryItem, company_a) == items_before
    assert await _count(db_session, Recipe, company_a) == 0


async def test_a_final_dish_with_the_name_of_an_item(client, as_admin, recipe_category, ingredients):
    """Tech-spec 03 · case 08."""
    body = pizza_body(recipe_category.id, ingredients["tomato"].id, ingredients["mozzarella"].id, name="Mussarela")

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 201


async def test_category_of_another_company_or_inactive(
    client, as_admin, company_b, ingredients, make_recipe_category
):
    """Tech-spec 03 · case 09."""
    other = await make_recipe_category(company_b, name="Massas")
    inactive = await make_recipe_category(name="Antigas", is_active=False)
    tomato, mozzarella = ingredients["tomato"].id, ingredients["mozzarella"].id

    not_found = await client.post(RECIPES_URL, json=pizza_body(other.id, tomato, mozzarella), headers=as_admin)
    refused = await client.post(RECIPES_URL, json=pizza_body(inactive.id, tomato, mozzarella), headers=as_admin)

    assert (not_found.status_code, error(not_found)["code"], error(not_found)["field"]) == (
        404,
        "CATEGORY_NOT_FOUND",
        "category_id",
    )
    assert (refused.status_code, error(refused)["code"], error(refused)["field"]) == (
        422,
        "CATEGORY_INACTIVE",
        "category_id",
    )


def _line(item_id, **overrides) -> dict:
    return {"inventory_item_id": str(item_id), "unit": "g", "gross_quantity": "100", "correction_factor": "1.00"} | overrides


async def test_composition_items_of_another_company_or_inactive(
    client, as_admin, company_b, recipe_category, make_item, make_category
):
    """Tech-spec 03 · case 10."""
    other = await make_item(company_b, await make_category(company_b, name="Secos"), name="Arroz B")
    inactive = await make_item(name="Arroz Velho", is_active=False)

    responses = [
        await client.post(
            RECIPES_URL, json=pizza_body(recipe_category.id, item_id, item_id, items=[_line(item_id)]), headers=as_admin
        )
        for item_id in (other.id, inactive.id)
    ]

    assert [(error(r)["code"], error(r)["field"]) for r in responses] == [
        ("COMPOSITION_ITEM_NOT_FOUND", "items.0.inventory_item_id"),
        ("COMPOSITION_ITEM_INACTIVE", "items.0.inventory_item_id"),
    ]
    assert error(responses[1])["message"] == "Este insumo está inativo. Escolha outro ou reative-o no estoque."


async def test_the_same_item_twice(client, as_admin, recipe_category, ingredients):
    """Tech-spec 03 · case 11."""
    tomato = ingredients["tomato"].id
    body = pizza_body(recipe_category.id, tomato, tomato, items=[_line(tomato), _line(tomato, gross_quantity="50")])

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422,
        "DUPLICATE_ITEM",
        "items.1.inventory_item_id",
    )


async def test_a_unit_of_another_kind(client, as_admin, recipe_category, ingredients):
    """Tech-spec 03 · case 12."""
    tomato = ingredients["tomato"].id
    body = pizza_body(recipe_category.id, tomato, tomato, items=[_line(tomato, unit="ml")])

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert (error(response)["code"], error(response)["field"], error(response)["message"]) == (
        "UNIT_NOT_ALLOWED",
        "items.0.unit",
        "Esta unidade não combina com a unidade do insumo.",
    )


@pytest.mark.parametrize(
    ("line", "field", "message"),
    [
        (
            {"net_quantity": "90", "correction_factor": "1.10"},
            "items.0.net_quantity",
            "Informe a quantidade líquida ou o fator de correção.",
        ),
        ({"correction_factor": None}, "items.0.net_quantity", "Informe a quantidade líquida ou o fator de correção."),
        (
            {"net_quantity": "110", "correction_factor": None},
            "items.0.net_quantity",
            "A quantidade líquida não pode ser maior que a bruta.",
        ),
        ({"correction_factor": "0.99"}, "items.0.correction_factor", None),
    ],
)
async def test_net_quantity_and_factor_rules(client, as_admin, recipe_category, ingredients, line, field, message):
    """Tech-spec 03 · case 13."""
    tomato = ingredients["tomato"].id
    body_line = {k: v for k, v in (_line(tomato) | line).items() if v is not None}
    body = pizza_body(recipe_category.id, tomato, tomato, items=[body_line])

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 422
    [detail] = error(response)["details"]
    assert detail["field"] == field
    if message:
        assert detail["message"] == message


async def test_a_factor_that_zeroes_the_net_quantity(client, as_admin, recipe_category, ingredients):
    """Tech-spec 03 · case 14: 0.001 g / 3.00 = 0.000333 -> 0.000 (with FC 2.00, 0.0005 rounds
    half up to 0.001; Revision 2 of the spec)."""
    tomato = ingredients["tomato"].id
    body = pizza_body(recipe_category.id, tomato, tomato, items=[_line(tomato, gross_quantity="0.001", correction_factor="3.00")])

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert (error(response)["code"], error(response)["field"]) == ("NET_QUANTITY_ZERO", "items.0.correction_factor")


async def test_composition_and_steps_bounds(client, as_admin, recipe_category, ingredients, make_item):
    """Tech-spec 03 · case 15."""
    tomato = ingredients["tomato"].id
    many = [await make_item(name=f"Insumo {index:02d}") for index in range(51)]
    bodies = [
        pizza_body(recipe_category.id, tomato, tomato, items=[]),
        pizza_body(recipe_category.id, tomato, tomato, items=[_line(item.id) for item in many]),
        pizza_body(recipe_category.id, tomato, tomato, items=[_line(tomato)], steps=["Passo"] * 51),
        pizza_body(recipe_category.id, tomato, tomato, items=[_line(tomato)], steps=["   "]),
    ]

    responses = [await client.post(RECIPES_URL, json=body, headers=as_admin) for body in bodies]

    assert [response.status_code for response in responses] == [422] * 4
    assert error(responses[0])["details"][0] == {"field": "items", "message": "Inclua ao menos um insumo na composição."}
    assert error(responses[3])["details"][0] == {"field": "steps.0", "message": "O passo não pode ficar vazio."}


async def test_fields_of_the_other_type(client, as_admin, recipe_category, ingredients):
    """Tech-spec 03 · case 16."""
    tomato = ingredients["tomato"].id
    bodies = [
        pizza_body(recipe_category.id, tomato, ingredients["mozzarella"].id, losses_cost="1.00"),
        sauce_body(recipe_category.id, ingredients, menu_price="10.00"),
        sauce_body(recipe_category.id, ingredients, control_unit="g"),
    ]

    responses = [await client.post(RECIPES_URL, json=body, headers=as_admin) for body in bodies]

    assert [response.status_code for response in responses] == [422] * 3
    assert [detail_fields(response) for response in responses] == [["losses_cost"], ["menu_price"], ["control_unit"]]


async def test_menu_price_rules(client, as_admin, recipe_category, ingredients):
    """Tech-spec 03 · case 17."""
    base = pizza_body(recipe_category.id, ingredients["tomato"].id, ingredients["mozzarella"].id)
    without = {key: value for key, value in base.items() if key != "menu_price"}
    bodies = [without, base | {"menu_price": "0.00"}, base | {"menu_price": 42}]

    responses = [await client.post(RECIPES_URL, json=body, headers=as_admin) for body in bodies]

    assert [response.status_code for response in responses] == [422] * 3
    assert all(detail_fields(response) == ["menu_price"] for response in responses)


async def test_a_dish_over_six_sub_recipes(client, as_admin, recipe_category, make_item, add_balance, make_recipe):
    """Tech-spec 03 · case 18."""
    flour = await make_item(name="Farinha")
    await add_balance(flour, 1000)
    below = None
    for level in range(6, 0, -1):
        lines = [(item_ref(below), 100)] if below else [(flour, 100)]
        below = await make_recipe(f"S{level}", recipe_type=RecipeType.SUB_RECIPE, lines=lines)
    body = pizza_body(
        recipe_category.id,
        below.inventory_item_id,
        flour.id,
        items=[{"inventory_item_id": str(below.inventory_item_id), "unit": "kg", "gross_quantity": "0.100", "correction_factor": "1.00"}],
    )

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "MAX_DEPTH_EXCEEDED")


async def test_the_cook_cannot_create(client, as_cook, recipe_category, ingredients):
    """Tech-spec 03 · case 19."""
    body = pizza_body(recipe_category.id, ingredients["tomato"].id, ingredients["mozzarella"].id)

    response = await client.post(RECIPES_URL, json=body, headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_the_cook_reads_without_values(client, as_cook, created_pizza):
    """Tech-spec 03 · case 20."""
    response = await client.get(f"{RECIPES_URL}/{created_pizza['id']}", headers=as_cook)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["financials"] is None
    assert [line["cost"] for line in data["items"]] == [None, None]
    assert [line["gross_quantity"] for line in data["items"]] == ["0.200", "160.000"]
    assert len(data["steps"]) == 2


async def test_read_another_company_or_unknown(client, as_admin, company_b, make_recipe):
    """Tech-spec 03 · case 21."""
    other = await make_recipe("Prato B", company=company_b)

    for recipe_id in (other.id, uuid.uuid4()):
        response = await client.get(f"{RECIPES_URL}/{recipe_id}", headers=as_admin)
        assert (response.status_code, error(response)["code"], error(response)["message"]) == (
            404,
            "RECIPE_NOT_FOUND",
            "Ficha técnica não encontrada.",
        )


async def test_validation_errors_name_the_field_without_the_tag(client, as_admin, recipe_category, ingredients):
    """Tech-spec 03 · case 22."""
    response = await client.post(RECIPES_URL, json=sauce_body(recipe_category.id, ingredients, name=" "), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["details"][0]["field"] == "name"


@pytest.mark.parametrize(("minutes", "status"), [(35, 201), (6000, 422), (-1, 422)])
async def test_prep_time(client, as_admin, recipe_category, ingredients, minutes, status):
    """Tech-spec 03 · case 52 (Revision 1)."""
    body = pizza_body(recipe_category.id, ingredients["tomato"].id, ingredients["mozzarella"].id, prep_time_minutes=minutes)

    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == status
    if status == 201:
        assert response.json()["data"]["prep_time_minutes"] == 35
