"""PATCH /recipes/{recipe_id} (Tech-spec 03 §4.6, §6.4)."""

import uuid

import pytest

from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.database.model import RecipeType
from tests.modules.recipes.conftest import RECIPES_URL, error, item_ref

pytestmark = pytest.mark.anyio


def _url(recipe) -> str:
    return f"{RECIPES_URL}/{recipe['id'] if isinstance(recipe, dict) else recipe.id}"


def _line(item_id, unit="g", gross="100") -> dict:
    return {"inventory_item_id": str(item_id), "unit": unit, "gross_quantity": gross, "correction_factor": "1.00"}


def _lines_of(recipe_out: dict) -> list[dict]:
    """The lines of a RecipeOut as a PATCH sends them back."""
    return [
        {
            "inventory_item_id": line["inventory_item"]["id"],
            "unit": line["unit"],
            "gross_quantity": line["gross_quantity"],
            "net_quantity": line["net_quantity"],
        }
        for line in recipe_out["items"]
    ]


async def test_a_new_price_recomputes_the_financials(client, as_admin, created_pizza):
    """Tech-spec 03 · case 23."""
    response = await client.patch(_url(created_pizza), json={"menu_price": "45.00"}, headers=as_admin)

    assert response.status_code == 200
    financials = response.json()["data"]["financials"]
    assert financials["menu_price"] == "45.00"
    assert (financials["profit"], financials["margin_percent"], financials["cmv_percent"]) == ("29.63", "65.8", "19.7")


async def test_renaming_the_sauce_renames_its_item(client, as_admin, db_session, company_a, created_sauce, audit_rows):
    """Tech-spec 03 · case 24."""
    response = await client.patch(_url(created_sauce), json={"name": "Molho Pomodoro Rústico"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Molho Pomodoro Rústico"
    item = await db_session.get(InventoryItem, uuid.UUID(created_sauce["inventory_item"]["id"]))
    await db_session.refresh(item)
    assert item.name == "Molho Pomodoro Rústico"
    updates = [row for row in await audit_rows(company_a) if row.action == "update" and row.entity_id == item.id]
    assert [row.changes for row in updates] == [{"name": {"from": "Molho Pomodoro", "to": "Molho Pomodoro Rústico"}}]


async def test_renaming_the_sauce_to_a_taken_item_name(client, as_admin, created_sauce, ingredients):
    """Tech-spec 03 · case 25."""
    response = await client.patch(_url(created_sauce), json={"name": "Mussarela"}, headers=as_admin)
    read = await client.get(_url(created_sauce), headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (409, "ITEM_ALREADY_EXISTS", "name")
    assert read.json()["data"]["name"] == "Molho Pomodoro"


@pytest.mark.parametrize("body", [{"recipe_type": "final_dish"}, {"initial_stock": "1.000"}, {"control_unit": "l"}])
async def test_type_unit_of_control_and_stock_are_not_editable(client, as_admin, created_sauce, body):
    """Tech-spec 03 · case 26."""
    response = await client.patch(_url(created_sauce), json=body, headers=as_admin)

    assert response.status_code == 422


async def test_fields_of_the_other_type(client, as_admin, created_sauce, created_pizza):
    """Tech-spec 03 · case 27."""
    dish = await client.patch(_url(created_pizza), json={"losses_cost": "1.00"}, headers=as_admin)
    sub = await client.patch(_url(created_sauce), json={"markup": "3.00"}, headers=as_admin)

    assert [(r.status_code, error(r)["code"], error(r)["field"]) for r in (dish, sub)] == [
        (422, "FIELD_NOT_APPLICABLE", "losses_cost"),
        (422, "FIELD_NOT_APPLICABLE", "markup"),
    ]
    assert error(dish)["message"] == "Este campo não se aplica a este tipo de ficha."


async def test_null_in_required_and_optional_fields(client, as_admin, created_pizza):
    """Tech-spec 03 · case 28."""
    required = await client.patch(_url(created_pizza), json={"name": None}, headers=as_admin)
    optional = await client.patch(_url(created_pizza), json={"description": None}, headers=as_admin)

    assert required.status_code == 422
    assert error(required)["details"] == [{"field": "name", "message": "Este campo não pode ficar vazio."}]
    assert optional.status_code == 200
    assert optional.json()["data"]["description"] is None


async def test_a_line_whose_item_was_inactivated_later_stays(client, as_admin, db_session, created_sauce, ingredients):
    """Tech-spec 03 · case 29."""
    garlic = ingredients["garlic"]
    garlic.is_active = False
    await db_session.flush()

    response = await client.patch(_url(created_sauce), json={"items": _lines_of(created_sauce)}, headers=as_admin)

    assert response.status_code == 200, response.text
    garlic_line = response.json()["data"]["items"][3]
    assert (garlic_line["inventory_item"]["id"], garlic_line["inventory_item"]["is_active"]) == (str(garlic.id), False)


async def test_adding_another_inactive_item_is_refused(client, as_admin, created_sauce, make_item):
    """Tech-spec 03 · case 30."""
    old = await make_item(name="Orégano Velho", is_active=False)
    lines = [*_lines_of(created_sauce), _line(old.id)]

    response = await client.patch(_url(created_sauce), json={"items": lines}, headers=as_admin)

    assert (error(response)["code"], error(response)["field"]) == ("COMPOSITION_ITEM_INACTIVE", "items.4.inventory_item_id")


async def test_a_cycle_through_the_api(client, as_admin, make_item, add_balance, make_recipe):
    """Tech-spec 03 · case 31."""
    garlic = await make_item(name="Alho")
    await add_balance(garlic, 1000)
    base = await make_recipe("Base de Tomate", recipe_type=RecipeType.SUB_RECIPE, lines=[(garlic, 40)])
    sauce = await make_recipe("Molho Pomodoro", recipe_type=RecipeType.SUB_RECIPE, lines=[(item_ref(base), 500)])
    lines = [_line(garlic.id), _line(sauce.inventory_item_id, unit="kg", gross="0.100")]

    response = await client.patch(_url(base), json={"items": lines}, headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422,
        "CIRCULAR_REFERENCE",
        "items.1.inventory_item_id",
    )
    assert error(response)["message"] == "Referência circular: Base de Tomate → Molho Pomodoro → Base de Tomate."


async def test_depth_through_the_api(client, as_admin, make_item, add_balance, make_recipe):
    """Tech-spec 03 · case 32."""
    flour = await make_item(name="Farinha")
    await add_balance(flour, 1000)
    below = None
    chain = []
    for level in range(5, 0, -1):
        lines = [(item_ref(below), 100)] if below else [(flour, 100)]
        below = await make_recipe(f"S{level}", recipe_type=RecipeType.SUB_RECIPE, lines=lines)
        chain.insert(0, below)
    extra = await make_recipe("Extra", recipe_type=RecipeType.SUB_RECIPE, lines=[(flour, 100)])

    response = await client.patch(
        _url(chain[4]), json={"items": [_line(flour.id), _line(extra.inventory_item_id, unit="kg", gross="0.100")]}, headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (422, "MAX_DEPTH_EXCEEDED")


async def test_steps_are_replaced(client, as_admin, created_pizza):
    """Tech-spec 03 · case 33."""
    response = await client.patch(_url(created_pizza), json={"steps": ["Assar por 8 minutos.", "Servir."]}, headers=as_admin)

    assert [(step["position"], step["text"]) for step in response.json()["data"]["steps"]] == [
        (0, "Assar por 8 minutos."),
        (1, "Servir."),
    ]


async def test_a_new_yield_flows_to_the_dish_on_read(client, as_admin, created_sauce, created_pizza):
    """Tech-spec 03 · case 34."""
    response = await client.patch(_url(created_sauce), json={"yield_quantity": "2.000"}, headers=as_admin)
    pizza = await client.get(_url(created_pizza), headers=as_admin)

    assert response.json()["data"]["financials"]["cost_per_unit"] == "15.4500"
    assert pizza.json()["data"]["items"][0]["cost"] == "3.09"  # 200 g × 30.90 / 2000 g


async def test_an_inactive_recipe_can_be_edited(client, as_admin, make_recipe):
    """Tech-spec 03 · case 35."""
    dish = await make_recipe("Prato Antigo", is_active=False)

    response = await client.patch(_url(dish), json={"menu_price": "30.00"}, headers=as_admin)

    assert response.status_code == 200


async def test_the_cook_and_another_company(client, as_cook, as_admin, created_pizza, company_b, make_recipe):
    """Tech-spec 03 · case 36."""
    other = await make_recipe("Prato B", company=company_b)

    cook = await client.patch(_url(created_pizza), json={"menu_price": "30.00"}, headers=as_cook)
    foreign = await client.patch(_url(other), json={"menu_price": "30.00"}, headers=as_admin)

    assert (cook.status_code, foreign.status_code) == (403, 404)
    assert error(foreign)["code"] == "RECIPE_NOT_FOUND"


async def test_prep_time_can_be_cleared(client, as_admin, make_recipe):
    """Tech-spec 03 · case 53 (Revision 1)."""
    dish = await make_recipe("Risoto", prep_time_minutes=35)

    response = await client.patch(_url(dish), json={"prep_time_minutes": None}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["prep_time_minutes"] is None
