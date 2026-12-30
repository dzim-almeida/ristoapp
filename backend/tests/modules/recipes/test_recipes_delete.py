"""DELETE of a recipe nobody ever used (Tech-spec 33 §10, cases 01 to 13)."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.production.database.model import ProductionOrder
from src.modules.recipes.database.model import (
    Recipe,
    RecipeAuditLog,
    RecipeItem,
    RecipeShelfLife,
    RecipeStep,
    RecipeType,
)
from src.modules.sales.database.model import SalePostingProduct
from src.modules.stock_count.database.model import StockCountItem
from tests.modules.inventory.conftest import with_cost  # noqa: F401
from tests.modules.production.conftest import kitchen, open_order  # noqa: F401
from tests.modules.recipes.conftest import RECIPES_URL, error, item_ref, sauce_body
from tests.modules.sales.conftest import make_link, make_posting  # noqa: F401
from tests.modules.stock_count.conftest import make_execution, make_group  # noqa: F401

pytestmark = pytest.mark.anyio

IN_COMPOSITION = "RECIPE_USED_IN_COMPOSITION"
ORDER_MESSAGE = "Este preparo já teve ordem de produção e não pode ser excluído. Inative-o."
SALES_MESSAGE = (
    "Este prato já entrou em vendas ou está ligado a um produto do caixa e não pode ser excluído. Inative-o."
)
ITEM_MESSAGE = (
    "O insumo deste preparo já tem movimentação, lote ou contagem no Estoque. A ficha não pode ser excluída."
    " Inative-a."
)


def _delete(client, recipe_id, headers):
    return client.delete(f"{RECIPES_URL}/{recipe_id}", headers=headers)


async def _count(session, model, column, value) -> int:
    return await session.scalar(select(func.count()).select_from(model).where(column == uuid.UUID(str(value))))


async def _gone(session, recipe_id) -> bool:
    return await _count(session, Recipe, Recipe.id, recipe_id) == 0


async def _refused(client, session, recipe, headers, code: str, message: str | None = None) -> None:
    response = await _delete(client, recipe.id, headers)

    assert (response.status_code, error(response)["code"]) == (409, code), response.text
    if message is not None:
        assert error(response)["message"] == message
    assert not await _gone(session, recipe.id)
    assert await _count(session, RecipeAuditLog, RecipeAuditLog.recipe_id, recipe.id) == 0


async def test_a_new_dish(client, as_admin, db_session, created_pizza, ingredients):
    """Tech-spec 33 · case 01."""
    response = await _delete(client, created_pizza["id"], as_admin)

    assert (response.status_code, response.content) == (204, b"")
    assert await _gone(db_session, created_pizza["id"])
    for model in (RecipeItem, RecipeStep):
        assert await _count(db_session, model, model.recipe_id, created_pizza["id"]) == 0
    assert await _count(db_session, InventoryItem, InventoryItem.id, ingredients["mozzarella"].id) == 1


async def test_a_new_sub_recipe_takes_its_item(client, as_admin, db_session, created_sauce):
    """Tech-spec 33 · case 02: the recipe, the item and its initial balance."""
    item_id = created_sauce["inventory_item"]["id"]
    assert await _count(db_session, StockMovement, StockMovement.item_id, item_id) == 1

    response = await _delete(client, created_sauce["id"], as_admin)

    assert response.status_code == 204, response.text
    assert await _gone(db_session, created_sauce["id"])
    assert await _count(db_session, InventoryItem, InventoryItem.id, item_id) == 0
    assert await _count(db_session, StockMovement, StockMovement.item_id, item_id) == 0
    assert await _count(db_session, RecipeShelfLife, RecipeShelfLife.recipe_id, created_sauce["id"]) == 0


async def test_the_name_is_free_and_the_code_is_not_reused(
    client, as_admin, recipe_category, ingredients, created_sauce
):
    """Tech-spec 33 · case 03."""
    assert (await _delete(client, created_sauce["id"], as_admin)).status_code == 204

    body = sauce_body(recipe_category.id, ingredients)
    response = await client.post(RECIPES_URL, json=body, headers=as_admin)

    assert response.status_code == 201, response.text
    assert (created_sauce["code"], response.json()["data"]["code"]) == ("REC-001", "REC-002")


@pytest.mark.parametrize("is_active", [True, False])
async def test_a_sub_recipe_in_a_composition(client, as_admin, db_session, make_recipe, is_active):
    """Tech-spec 33 · case 04."""
    base = await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE)
    await make_recipe("Pizza", lines=[(item_ref(base), 100)], is_active=is_active)

    await _refused(
        client,
        db_session,
        base,
        as_admin,
        IN_COMPOSITION,
        "Este preparo está na composição de Pizza e não pode ser excluído. Tire-o dessas fichas ou inative-o.",
    )


@pytest.mark.parametrize(
    ("users", "listed"),
    [
        (["Calzone", "Ábaco"], "Ábaco e Calzone"),
        (["Calzone", "Ábaco", "Bife"], "Ábaco, Bife e Calzone"),
        (["Esfiha", "Calzone", "Ábaco", "Bife", "Doce"], "Ábaco, Bife, Calzone e mais 2"),
    ],
)
async def test_the_names_of_the_users(client, as_admin, db_session, make_recipe, users, listed):
    """Tech-spec 33 · case 05: at most three, in alphabetical order."""
    base = await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE)
    for name in users:
        await make_recipe(name, lines=[(item_ref(base), 100)])

    message = f"Este preparo está na composição de {listed} e não pode ser excluído. Tire-o dessas fichas ou inative-o."
    await _refused(client, db_session, base, as_admin, IN_COMPOSITION, message)


async def test_used_only_by_another_sub_recipe(client, as_admin, db_session, make_recipe):
    """Tech-spec 33 · case 06."""
    base = await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE)
    await make_recipe("Molho", recipe_type=RecipeType.SUB_RECIPE, lines=[(item_ref(base), 100)])

    await _refused(client, db_session, base, as_admin, IN_COMPOSITION)


@pytest.mark.parametrize("status", ["pending", "completed", "cancelled"])
async def test_a_sub_recipe_with_a_production_order(
    client, as_admin, admin_a, db_session, kitchen, open_order, status  # noqa: F811
):
    """Tech-spec 33 · case 07."""
    opened = await open_order(kitchen["molho"], "15")
    order = await db_session.get(ProductionOrder, uuid.UUID(opened["id"]))
    closed = {"closed_at": datetime.now(UTC), "closed_by": admin_a[0].id, "closed_by_name": "Admin A"}
    columns = {
        "pending": {},
        "completed": closed | {"status": "completed", "actual_quantity": 15, "actual_base": 15000, "real_cost": 1},
        "cancelled": closed | {"status": "cancelled", "cancel_kind": "unused", "justification": "Planejado a mais"},
    }[status]
    for name, value in columns.items():
        setattr(order, name, value)
    await db_session.flush()

    await _refused(client, db_session, kitchen["molho"], as_admin, "RECIPE_IN_USE", ORDER_MESSAGE)


def _product(posting, recipe) -> SalePostingProduct:
    return SalePostingProduct(
        company_id=posting.company_id,
        posting_id=posting.id,
        position=0,
        product_name=recipe.name.upper(),
        quantity=Decimal(1),
        target_kind="recipe",
        recipe_id=recipe.id,
        recipe_code="REC-001",
        recipe_name=recipe.name,
    )


@pytest.mark.parametrize("use", ["posted", "reversed", "linked"])
async def test_a_dish_in_the_sales(
    client, as_admin, admin_a, db_session, make_recipe, make_posting, make_link, use  # noqa: F811
):
    """Tech-spec 33 · case 08."""
    dish = await make_recipe("Pizza")
    if use == "linked":
        await make_link(target_kind="recipe", recipe_id=dish.id)
    else:
        reversal = {
            "status": "reversed",
            "reversed_at": datetime.now(UTC),
            "reversed_by": admin_a[0].id,
            "reversed_by_name": "Admin A",
            "reversal_reason": "Arquivo errado",
        }
        posting = await make_posting(**(reversal if use == "reversed" else {}))
        db_session.add(_product(posting, dish))
        await db_session.flush()

    await _refused(client, db_session, dish, as_admin, "RECIPE_IN_USE", SALES_MESSAGE)


@pytest.mark.parametrize("use", ["adjustment", "count", "count_group"])
async def test_the_item_of_the_sub_recipe_was_used(
    client, as_admin, db_session, make_recipe, add_movement, make_execution, make_group, use  # noqa: F811
):
    """Tech-spec 33 · case 09."""
    base = await make_recipe("Base", recipe_type=RecipeType.SUB_RECIPE)
    item = await db_session.get(InventoryItem, base.inventory_item_id)
    if use == "adjustment":
        await add_movement(item, movement_type="stock_adjustment", quantity="100", reason="Ajuste")
    elif use == "count_group":
        await make_group("Bases", items=[item])
    else:
        execution = await make_execution()
        db_session.add(
            StockCountItem(
                company_id=item.company_id,
                execution_id=execution.id,
                item_id=item.id,
                position=0,
                item_name=item.name,
                category_name="Bases",
                kind=item.kind,
                base_unit=item.base_unit,
                unit=item.unit,
            )
        )
        await db_session.flush()

    await _refused(client, db_session, base, as_admin, "RECIPE_ITEM_IN_USE", ITEM_MESSAGE)


async def test_an_inactive_recipe_without_use(client, as_admin, db_session, make_recipe):
    """Tech-spec 33 · case 10."""
    dish = await make_recipe("Antigo", is_active=False)

    assert (await _delete(client, dish.id, as_admin)).status_code == 204
    assert await _gone(db_session, dish.id)


async def test_only_the_admin_of_the_company(
    client, as_admin_b, as_stockist, as_cook, db_session, make_recipe
):
    """Tech-spec 33 · case 11."""
    dish = await make_recipe("Pizza")

    for headers in (as_stockist, as_cook):
        response = await _delete(client, dish.id, headers)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    response = await _delete(client, dish.id, as_admin_b)

    assert (response.status_code, error(response)["code"]) == (404, "RECIPE_NOT_FOUND")
    assert not await _gone(db_session, dish.id)


async def test_the_history_keeps_who_deleted_and_what_it_was(
    client, as_admin, admin_a, db_session, created_pizza, ingredients
):
    """Tech-spec 33 · case 12."""
    assert (await _delete(client, created_pizza["id"], as_admin)).status_code == 204

    stmt = select(RecipeAuditLog).where(
        RecipeAuditLog.recipe_id == uuid.UUID(created_pizza["id"]), RecipeAuditLog.action == "delete"
    )
    [entry] = (await db_session.scalars(stmt)).all()

    assert (entry.actor_name, entry.recipe_name) == (admin_a[0].name, "Pizza Margherita")
    assert entry.changes["name"] == {"from": "Pizza Margherita", "to": None}
    assert entry.changes["menu_price"] == {"from": "42.00", "to": None}
    assert entry.changes["steps"] == {"from": 2, "to": None}
    removed = sorted(line["name"] for line in entry.changes["items"]["removed"])
    assert removed == ["Molho Pomodoro", "Mussarela"]
    assert (entry.changes["items"]["added"], entry.changes["items"]["changed"]) == ([], [])


async def test_deleting_twice(client, as_admin, make_recipe):
    """Tech-spec 33 · case 13."""
    dish = await make_recipe("Pizza")

    assert (await _delete(client, dish.id, as_admin)).status_code == 204
    response = await _delete(client, dish.id, as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "RECIPE_NOT_FOUND")
