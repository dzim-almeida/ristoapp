"""POST /api/v1/production/orders (Production 01 §10, cases 14 to 23)."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem
from src.modules.production.database.model import ProductionOrder, ProductionOrderCounter, ProductionOrderItem
from src.modules.recipes.database.model import RecipeType
from tests.modules.production.conftest import ORDERS_URL, selection

pytestmark = pytest.mark.anyio

YEAR = datetime.now(UTC).year


def code(number: int) -> str:
    return f"OP-{YEAR}-{number:03d}"


async def _orders(db_session, company) -> list[ProductionOrder]:
    result = await db_session.scalars(
        select(ProductionOrder).where(ProductionOrder.company_id == company.id).order_by(ProductionOrder.code_number)
    )
    return list(result)


async def _count(db_session, model) -> int:
    return await db_session.scalar(select(func.count()).select_from(model))


async def test_opening_copies_the_recipe_and_reserves_nothing(db_session, client, as_stockist, stockist_a, company_a, kitchen):
    """Case 14."""
    response = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "15")), headers=as_stockist)

    assert response.status_code == 201, response.text
    [order] = await _orders(db_session, company_a)
    assert (order.code_year, order.code_number, order.status) == (YEAR, 1, "pending")
    assert (order.created_by, order.created_by_name) == (stockist_a[0].id, "Estoquista A")
    assert (order.recipe_id, order.recipe_code, order.recipe_name, order.category_name) == (
        kitchen["molho"].id,
        "REC-001",
        "Molho de Tomate Rústico",
        "Bases, Molhos & Caldos",
    )
    assert (order.recipe_normalized_name, order.output_item_id, order.unit) == (
        "molho de tomate rustico",
        kitchen["molho_item"].id,
        "l",
    )
    assert (order.recipe_yield_quantity, order.recipe_yield_base, order.planned_quantity, order.planned_base) == (
        Decimal("3.000"),
        Decimal("3000.0000"),
        Decimal("15.000"),
        Decimal("15000.0000"),
    )
    items = list(
        await db_session.scalars(
            select(ProductionOrderItem).where(ProductionOrderItem.order_id == order.id).order_by(ProductionOrderItem.position)
        )
    )
    assert [(row.item_id, row.required_base) for row in items] == [
        (kitchen["tomate"].id, Decimal(45000)),
        (kitchen["cebola"].id, Decimal(3000)),
        (kitchen["alho"].id, Decimal(750)),
        (kitchen["sal"].id, Decimal(35)),
    ]


async def test_codes_follow_each_other_in_the_order_sent(client, as_stockist, kitchen):
    """Case 15."""
    first = await client.post(
        ORDERS_URL, json=selection((kitchen["molho"], "15"), (kitchen["massa"], "2")), headers=as_stockist
    )
    second = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "1")), headers=as_stockist)

    assert [order["code"] for order in first.json()["data"]] == [code(1), code(2)]
    assert [order["code"] for order in second.json()["data"]] == [code(3)]


@pytest.mark.parametrize("role", ["admin", "stockist"])
async def test_every_role_opens(client, headers_of, kitchen, role):
    """Case 16."""
    response = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "1")), headers=headers_of[role])

    assert response.status_code == 201


async def test_a_semi_prepared_line_reserves_its_own_item(
    db_session, client, as_stockist, kitchen, make_recipe, with_cost
):
    """Case 19 (decision 6): the Caldo's item, not its ingredients; with or without stock."""
    caldo = await make_recipe("Caldo Base", recipe_type=RecipeType.SUB_RECIPE, lines=[(kitchen["cebola"], 1000)])
    caldo_item = await db_session.get(InventoryItem, caldo.inventory_item_id)
    await with_cost(caldo_item, 5000, "0.006")
    risoto = await make_recipe(
        "Base de Risoto", recipe_type=RecipeType.SUB_RECIPE, lines=[(caldo_item, 500), (kitchen["tomate"], 1000)]
    )

    response = await client.post(ORDERS_URL, json=selection((risoto, "2.5")), headers=as_stockist)

    assert response.status_code == 201, response.text
    order_id = uuid.UUID(response.json()["data"][0]["id"])
    rows = await db_session.scalars(select(ProductionOrderItem).where(ProductionOrderItem.order_id == order_id))
    assert {row.item_id: row.required_base for row in rows} == {caldo.inventory_item_id: Decimal(500), kitchen["tomate"].id: Decimal(1000)}


async def test_the_order_keeps_the_copied_name(db_session, client, as_stockist, company_a, kitchen):
    """Case 20."""
    await client.post(ORDERS_URL, json=selection((kitchen["molho"], "15")), headers=as_stockist)
    kitchen["molho"].name = "Molho Rústico da Casa"
    await db_session.flush()

    [order] = await _orders(db_session, company_a)
    await db_session.refresh(order)
    assert order.recipe_name == "Molho de Tomate Rústico"


async def test_the_opening_refuses_an_invalid_selection(db_session, client, as_stockist, invalid_selections):
    """Case 21."""
    for body, status_code, code_, field in invalid_selections:
        response = await client.post(ORDERS_URL, json=body, headers=as_stockist)
        assert response.status_code == status_code, (code_, response.text)
        assert response.json()["error"]["code"] == code_
        if field:
            assert response.json()["error"]["field"] == field
    for model in (ProductionOrder, ProductionOrderCounter):
        assert await _count(db_session, model) == 0, model


async def test_opening_a_dish_says_only_preparations_do(client, as_stockist, kitchen):
    """Inventory 70 · case 11."""
    response = await client.post(ORDERS_URL, json=selection((kitchen["lasanha"], "1")), headers=as_stockist)

    assert response.json()["error"]["message"] == "Só preparos abrem ordem de produção."


async def test_each_company_has_its_own_codes_and_stock(
    db_session, client, as_stockist, as_admin_b, kitchen, company_b, make_item, make_category, with_cost, make_recipe
):
    """Case 22."""
    category = await make_category(company_b, name="Secos")
    tomate_b = await make_item(company_b, category=category, name="Tomate Italiano")
    await with_cost(tomate_b, 50000, "0.01")
    molho_b = await make_recipe(
        "Molho de Tomate Rústico", recipe_type=RecipeType.SUB_RECIPE, company=company_b, lines=[(tomate_b, 9000)]
    )

    a = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "15")), headers=as_stockist)
    b = await client.post(ORDERS_URL, json=selection((molho_b, "12.5")), headers=as_admin_b)

    assert (a.status_code, b.status_code) == (201, 201), b.text
    assert a.json()["data"][0]["code"] == b.json()["data"][0]["code"] == code(1)


async def test_the_response_lists_the_created_orders(client, as_stockist, kitchen):
    """Case 23."""
    response = await client.post(
        ORDERS_URL, json=selection((kitchen["massa"], "2"), (kitchen["molho"], "15")), headers=as_stockist
    )

    data = response.json()["data"]
    assert [(order["code"], order["recipe"]["name"]) for order in data] == [
        (code(1), "Massa Fresca"),
        (code(2), "Molho de Tomate Rústico"),
    ]
    assert all(uuid.UUID(order["id"]) for order in data)
    assert data[1]["recipe"] == {
        "id": str(kitchen["molho"].id),
        "code": "REC-001",
        "name": "Molho de Tomate Rústico",
        "category_name": "Bases, Molhos & Caldos",
    }


async def test_opening_needs_no_stock(db_session, client, as_stockist, kitchen):
    """Production 20 · case 02: 60 kg of Tomate with 50 kg in stock (count decision 88)."""
    response = await client.post(ORDERS_URL, json=selection((kitchen["molho"], "20")), headers=as_stockist)

    assert response.status_code == 201, response.text
