"""Fixtures of the production module tests (Production 01 §6.10).

Companies, roles, headers, items and recipes come from the inventory and recipes tests
(imported by name, which registers them in this folder too).
"""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import delete

from src.modules.inventory.database.model import ConservationMode, InventoryItem, StockMovement
from src.modules.inventory.public import normalize_name

from src.modules.production.database.model import ProductionOrder, ProductionOrderCounter
from src.modules.recipes.database import repository as recipes_repository
from src.modules.recipes.database.model import Recipe, RecipeCategory, RecipeItem, RecipeShelfLife, RecipeType

# Fixtures of the inventory and recipes tests reused here
from tests.modules.inventory.conftest import (  # noqa: F401
    add_balance,
    add_movement,
    add_unlotted,
    admin_a,
    admin_b,
    admin_password,
    as_admin,
    as_admin_b,
    as_cook,
    as_stockist,
    category_a,
    committed_company,
    company_a,
    company_b,
    cook_a,
    error,
    headers_of,
    make_category,
    make_conservation_mode,
    make_item,
    make_lot,
    make_reservation,
    make_separation,
    usage_checks,
    stockist_a,
    with_cost,
)
from tests.modules.recipes.conftest import (  # noqa: F401
    ctx,
    make_recipe,
    make_recipe_category,
    purge_recipes,
    security_ctx,
)

ORDERS_URL = "/api/v1/production/orders"


def selection(*lines) -> dict:
    """Body of the preview and of the opening: selection((recipe, "15"), ...)."""
    return {"lines": [{"recipe_id": str(recipe.id), "quantity": str(quantity)} for recipe, quantity in lines]}


@pytest.fixture
async def kitchen(make_item, with_cost, make_recipe, make_recipe_category) -> dict:
    """§6.10: five items with balance and cost, and four recipes of company A.

    Molho de Tomate Rústico (REC-001, 3 L): Tomate 9000, Cebola 600, Alho 150, Sal 7.
    Massa Fresca (1 kg): Ovo 5, Sal 3. Lasanha (final dish). Caldo Antigo (inactive)."""
    items = {}
    for key, name, base, unit, balance, cost in (
        ("tomate", "Tomate Italiano", "g", "kg", 50000, "0.008"),
        ("cebola", "Cebola Branca", "g", "kg", 8000, "0.005"),
        ("alho", "Alho Descascado", "g", "kg", 2000, "0.03"),
        ("sal", "Sal Refinado", "g", "kg", 12000, "0.002"),
        ("ovo", "Ovo", "un", "un", 30, "0.9"),
    ):
        limits = {"min_stock": Decimal(10), "max_stock": Decimal(60)} if base == "un" else {}
        items[key] = await make_item(name=name, base_unit=base, unit=unit, **limits)
        await with_cost(items[key], balance, cost)
    bases = await make_recipe_category(name="Bases, Molhos & Caldos")
    molho_item = await make_item(name="Molho de Tomate Rústico", kind="semi_prepared", base_unit="ml", unit="l")
    molho = await make_recipe(
        "Molho de Tomate Rústico",
        recipe_type=RecipeType.SUB_RECIPE,
        category=bases,
        item=molho_item,
        lines=[(items["tomate"], 9000), (items["cebola"], 600), (items["alho"], 150), (items["sal"], 7)],
        yield_quantity=Decimal(3),
        yield_unit="l",
        yield_base=Decimal(3000),
    )
    massa = await make_recipe(
        "Massa Fresca",
        recipe_type=RecipeType.SUB_RECIPE,
        category=bases,
        lines=[(items["ovo"], 5), (items["sal"], 3)],
        yield_quantity=Decimal(1),
        yield_unit="kg",
        yield_base=Decimal(1000),
    )
    lasanha = await make_recipe("Lasanha", lines=[(items["tomate"], 200)])
    caldo = await make_recipe(
        "Caldo Antigo", recipe_type=RecipeType.SUB_RECIPE, lines=[(items["cebola"], 100)], is_active=False
    )
    return items | {"molho": molho, "massa": massa, "lasanha": lasanha, "caldo": caldo, "molho_item": molho_item}


@pytest.fixture
async def invalid_selections(kitchen, make_recipe, company_b):
    """Case 12: (body, status, code, field) of each refused selection."""
    other = await make_recipe("Molho B", recipe_type=RecipeType.SUB_RECIPE, company=company_b)
    molho = kitchen["molho"]
    many = {"lines": [{"recipe_id": str(uuid.uuid4()), "quantity": "1"} for _ in range(21)]}
    return [
        (selection((molho, "15"), (molho, "3")), 422, "DUPLICATE_RECIPE", "lines.1.recipe_id"),
        ({"lines": [{"recipe_id": str(uuid.uuid4()), "quantity": "1"}]}, 404, "RECIPE_NOT_FOUND", "lines.0.recipe_id"),
        (selection((molho, "15"), (other, "1")), 404, "RECIPE_NOT_FOUND", "lines.1.recipe_id"),
        (selection((kitchen["lasanha"], "1")), 422, "RECIPE_NOT_SUB_RECIPE", "lines.0.recipe_id"),
        (selection((kitchen["caldo"], "1")), 422, "RECIPE_INACTIVE", "lines.0.recipe_id"),
        ({"lines": []}, 422, "VALIDATION_ERROR", None),
        (many, 422, "VALIDATION_ERROR", None),
        (selection((molho, "0")), 422, "VALIDATION_ERROR", None),
        (selection((molho, "1.2345")), 422, "VALIDATION_ERROR", None),
        ({"lines": [{"recipe_id": str(molho.id), "quantity": 15}]}, 422, "VALIDATION_ERROR", None),
    ]


async def purge_production(session, company_id) -> None:
    """Remove the production data of a company committed by a test (items go with the orders)."""
    await session.execute(delete(ProductionOrder).where(ProductionOrder.company_id == company_id))
    await session.execute(delete(ProductionOrderCounter).where(ProductionOrderCounter.company_id == company_id))


@pytest.fixture
async def committed_production_company(committed_company):
    """The inventory's committed_company, with orders and recipes removed before its own
    cleanup (both hold RESTRICT foreign keys to the items)."""
    yield committed_company
    async with committed_company["factory"]() as session:
        await purge_production(session, committed_company["company"].id)
        await purge_recipes(session, committed_company["company"].id)
        await session.commit()


@pytest.fixture
def open_order(client, as_admin):
    """Open one order through the route (admin by default); returns its CreatedOrderOut."""

    async def opener(recipe, quantity: str, headers: dict | None = None) -> dict:
        response = await client.post(ORDERS_URL, json=selection((recipe, quantity)), headers=headers or as_admin)
        assert response.status_code == 201, response.text
        return response.json()["data"][0]

    return opener


def _item(company, admin_id, category_id, name: str, **fields) -> InventoryItem:
    values = {
        "company_id": company.id,
        "created_by": admin_id,
        "category_id": category_id,
        "name": name,
        "normalized_name": normalize_name(name),
        "base_unit": "g",
        "unit": "kg",
        "min_stock": Decimal(5000),
        "max_stock": Decimal(60000),
    }
    return InventoryItem(**(values | fields))


async def seed_committed_molho(setup: dict) -> Recipe:
    """Tomate Italiano with 50 kg at 0.008/g and the Molho (3 L, Tomate 9 kg), committed in the
    company of committed_production_company (concurrency tests)."""
    company, admin_id, factory = setup["company"], setup["admin_id"], setup["factory"]
    async with factory() as session:
        tomate = _item(company, admin_id, setup["category"].id, "Tomate Italiano")
        molho_item = _item(
            company,
            admin_id,
            setup["category"].id,
            "Molho de Tomate Rústico",
            kind="semi_prepared",
            base_unit="ml",
            unit="l",
        )
        session.add_all([tomate, molho_item])
        await session.flush()
        session.add(
            StockMovement(
                company_id=company.id,
                created_by=admin_id,
                item_id=tomate.id,
                movement_type="initial_balance",
                input_quantity=Decimal(50000),
                input_unit="g",
                applied_factor=Decimal(1),
                quantity=Decimal(50000),
                total_value=Decimal("400.00"),
                unit_cost=Decimal("0.008"),
                average_cost_after=Decimal("0.008"),
                actor_name="Admin C",
                balance_after=Decimal(50000),
            )
        )
        category = RecipeCategory(
            company_id=company.id, created_by=admin_id, name="Bases", normalized_name="bases", is_active=True
        )
        session.add(category)
        await session.flush()
        molho = Recipe(
            company_id=company.id,
            created_by=admin_id,
            code_number=await recipes_repository.next_code_number(session, company_id=company.id),
            recipe_type="sub_recipe",
            name="Molho de Tomate Rústico",
            normalized_name=normalize_name("Molho de Tomate Rústico"),
            category_id=category.id,
            inventory_item_id=molho_item.id,
            yield_quantity=Decimal(3),
            yield_unit="l",
            yield_base=Decimal(3000),
            portions=10,
            labor_cost=Decimal(0),
            losses_cost=Decimal(0),
        )
        session.add(molho)
        mode = ConservationMode(
            company_id=company.id,
            created_by=admin_id,
            name="Refrigerado",
            normalized_name="refrigerado",
            temperature_range="até 4 °C",
            default_shelf_life_hours=72,
        )
        session.add(mode)
        await session.flush()
        # Production 07: a recipe without shelf life does not open an order (decision 56)
        session.add(
            RecipeShelfLife(
                company_id=company.id, recipe_id=molho.id, conservation_mode_id=mode.id, position=0, shelf_life_hours=72
            )
        )
        session.add(
            RecipeItem(
                company_id=company.id,
                recipe_id=molho.id,
                inventory_item_id=tomate.id,
                position=0,
                input_unit="g",
                gross_quantity=Decimal(9000),
                net_quantity=Decimal(9000),
                correction_factor=Decimal(1),
                gross_base=Decimal(9000),
            )
        )
        await session.commit()
    return molho


@pytest.fixture
async def five_orders(db_session, client, as_admin, as_cook, kitchen, open_order, add_movement) -> dict:
    """Production 03 §10, in this order: A = Molho 15 L completed with 15 L, B = Molho 10 L
    (opened by the cook) completed with 7 L (−30%), C = Massa 2 kg pending, D = Molho 5 L
    cancelled without use, E = Massa 1 kg cancelled with a loss (Queima). 50 kg more Tomate
    at the same average, so the three Molho orders fit. created_at one minute apart: now()
    ties inside the test transaction."""
    from datetime import UTC, datetime, timedelta

    from sqlalchemy import update

    await add_movement(
        kitchen["tomate"],
        movement_type="purchase",
        quantity="50000",
        total_value=Decimal("400.00"),
        unit_cost=Decimal("0.008"),
        average_cost_after=Decimal("0.008"),
    )
    orders = {}
    orders["A"] = await open_order(kitchen["molho"], "15")
    orders["B"] = await open_order(kitchen["molho"], "10", headers=as_cook)
    orders["C"] = await open_order(kitchen["massa"], "2")
    orders["D"] = await open_order(kitchen["molho"], "5")
    orders["E"] = await open_order(kitchen["massa"], "1")
    for key, quantity in (("A", "15"), ("B", "7")):
        response = await client.post(
            f"{ORDERS_URL}/{orders[key]['id']}/completion", json={"actual_quantity": quantity}, headers=as_admin
        )
        assert response.status_code == 200, response.text
    for key, body in (
        ("D", {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}),
        ("E", {"kind": "loss", "category": "prep_error", "justification": "Massa queimou no forno"}),
    ):
        response = await client.post(f"{ORDERS_URL}/{orders[key]['id']}/cancellation", json=body, headers=as_admin)
        assert response.status_code == 200, response.text
    start = datetime.now(UTC) - timedelta(hours=1)
    for minutes, key in enumerate("ABCDE"):
        await db_session.execute(
            update(ProductionOrder)
            .where(ProductionOrder.id == uuid.UUID(orders[key]["id"]))
            .values(created_at=start + timedelta(minutes=minutes))
        )
    return orders


@pytest.fixture
async def kitchen_semi(kitchen, make_item, make_lot, add_unlotted, make_recipe, make_recipe_category, make_conservation_mode):
    """Production 07 §10: Risoto Base (sub-recipe, 2 kg) uses Caldo de Frango (semi-prepared,
    1 L per yield) and Tomate (500 g). Caldo has 0.5 L without lot, OP-2026-050 (2 L, expires in
    30 h) and OP-2026-051 (4 L, in 200 h). The recipe accepts Refrigerado (72 h) and Congelado (720 h)."""
    from src.modules.recipes.database.model import RecipeShelfLife

    caldo = await make_item(name="Caldo de Frango", kind="semi_prepared", base_unit="ml", unit="l")
    await add_unlotted(caldo, 500)
    soon = await make_lot(caldo, code="OP-2026-050", quantity=2000, expires_in=30)
    later = await make_lot(caldo, code="OP-2026-051", quantity=4000, expires_in=200)
    category = await make_recipe_category(name="Pratos de base")
    risoto_item = await make_item(name="Risoto Base", kind="semi_prepared", base_unit="g", unit="kg")
    risoto = await make_recipe(
        "Risoto Base",
        recipe_type=RecipeType.SUB_RECIPE,
        category=category,
        item=risoto_item,
        lines=[(caldo, 1000), (kitchen["tomate"], 500)],
        yield_quantity=Decimal(2),
        yield_unit="kg",
        yield_base=Decimal(2000),
        with_shelf_life=False,
    )
    frozen = await make_conservation_mode(name="Congelado", temperature_range="−18 °C ou menos", default_hours=720, max_hours=None)
    cold = await make_conservation_mode(name="Refrigerado Risoto", default_hours=72, max_hours=120)
    return kitchen | {
        "caldo": caldo,
        "soon": soon,
        "later": later,
        "risoto": risoto,
        "risoto_item": risoto_item,
        "cold": cold,
        "frozen": frozen,
        "shelf": RecipeShelfLife,
    }


@pytest.fixture
async def risoto(db_session, kitchen_semi):
    """Risoto Base with its two shelf lives: Refrigerado 72 h first, Congelado 720 h."""
    shelf = kitchen_semi["shelf"]
    recipe = kitchen_semi["risoto"]
    for position, (mode, hours) in enumerate(((kitchen_semi["cold"], 72), (kitchen_semi["frozen"], 720))):
        db_session.add(
            shelf(company_id=recipe.company_id, recipe_id=recipe.id, conservation_mode_id=mode.id, position=position, shelf_life_hours=hours)
        )
    await db_session.flush()
    return kitchen_semi


@pytest.fixture
def read_in(client, as_admin):
    """Read a label of a lot inside an order through the route (Production 20)."""

    async def read(order: dict, lot, number: int = 1, *, headers=None, **body):
        payload = {"lot_id": str(lot.id), "portion_number": number} | body
        response = await client.post(f"{ORDERS_URL}/{order['id']}/label-uses", json=payload, headers=headers or as_admin)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return read


@pytest.fixture
def separate_for(client, as_admin, separation_routes):
    """Separate a quantity of a lot (whole) or of "Sem lote" through the route (deactivated in the app
    since the Operational 09 rev. 2: the dormant router is mounted for the test)."""

    async def separate(*, lot=None, item=None, quantity: str, headers=None):
        body = {"quantity": quantity} | ({"lot_id": str(lot.id)} if lot else {"item_id": str(item.id)})
        response = await client.post("/api/v1/inventory/separations", json=body, headers=headers or as_admin)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return separate
