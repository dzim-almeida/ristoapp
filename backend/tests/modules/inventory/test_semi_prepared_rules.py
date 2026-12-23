"""What only the recipe may change on a semi-prepared item, and items used by recipes
(Inventory 12 §4, §6.5 and §6.6)."""

from decimal import Decimal

import pytest
from sqlalchemy import func, select, text

from src.modules.inventory.database.model import InventoryItem, InventoryItemPackage, StockMovement
from tests.modules.inventory.conftest import ITEMS_URL, error

pytestmark = pytest.mark.anyio

MOVEMENTS_URL = "/api/v1/inventory/movements"
MANAGED = "SEMI_PREPARED_MANAGED_BY_RECIPE"


@pytest.fixture
async def semi_prepared(make_item) -> InventoryItem:
    """Molho Pomodoro, the item of a sub-recipe (base g shown in kg, no ledger line)."""
    return await make_item(name="Molho Pomodoro", kind="semi_prepared")


@pytest.fixture
async def raw(make_item) -> InventoryItem:
    return await make_item(name="Tomate Pelati")


def _patch(client, item, body, headers):
    return client.patch(f"{ITEMS_URL}/{item.id}", json=body, headers=headers)


@pytest.mark.parametrize(
    "body",
    [
        {"name": "Molho Pomodoro", "min_stock": "3", "max_stock": "20"},
        {"description": "Base das massas"},
        {"sku": "SP-001"},
        {"unit": "g"},
        {"correction_factor": "1.05"},
    ],
)
async def test_semi_prepared_keeps_editable_fields(client, as_admin, semi_prepared, body):
    """Inventory 12 · case 11: everything but the name stays editable."""
    response = await _patch(client, semi_prepared, body, as_admin)

    assert response.status_code == 200


async def test_semi_prepared_category_is_managed_by_the_recipe(client, as_admin, semi_prepared, make_category):
    """Inventory 12 · case 11 (category_id), changed by Inventory 47 (decision 10): locked like the name."""
    category = await make_category(name="Molhos")

    response = await _patch(client, semi_prepared, {"category_id": str(category.id)}, as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["field"]) == ("SEMI_PREPARED_MANAGED_BY_RECIPE", "category_id")


async def test_semi_prepared_name_is_managed_by_the_recipe(client, as_admin, semi_prepared, company_a, audit_rows):
    """Inventory 12 · case 11 (new name)."""
    response = await _patch(client, semi_prepared, {"name": "Molho da casa", "sku": "SP-002"}, as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["field"]) == (MANAGED, "name")
    assert await audit_rows(company_a) == []


@pytest.mark.parametrize("is_active", [False, True])
async def test_semi_prepared_status_is_managed_by_the_recipe(client, as_admin, semi_prepared, is_active):
    """Inventory 12 · case 12, also for the current status (D6)."""
    response = await client.patch(
        f"{ITEMS_URL}/{semi_prepared.id}/status", json={"is_active": is_active}, headers=as_admin
    )

    assert response.status_code == 409
    assert error(response)["code"] == MANAGED


async def test_semi_prepared_base_unit_is_managed_by_the_recipe(client, as_admin, semi_prepared):
    """Inventory 12 · case 13."""
    body = {"unit": "un", "equivalent": {"quantity": "200", "unit": "g"}}
    response = await client.post(f"{ITEMS_URL}/{semi_prepared.id}/unit-change/preview", json=body, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == MANAGED


async def test_semi_prepared_has_no_packages(client, as_admin, semi_prepared):
    """Inventory 12 · case 14."""
    body = {"name": "Balde", "factor": {"quantity": "5", "unit": "kg"}}

    response = await client.post(f"{ITEMS_URL}/{semi_prepared.id}/packages", json=body, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == MANAGED


def _movement(item, movement_type: str, **fields) -> dict:
    return {"movement_type": movement_type, "item_id": str(item.id), "quantity": "1", "unit": "kg"} | fields


MOVEMENTS = [
    ("purchase", {"cost": {"unit_price": "12.00"}}),
    ("production_use", {"reason": "Requisição cozinha"}),
    ("waste", {"reason": "Validade vencida"}),
    ("stock_adjustment", {"direction": "increase", "unit_price": "12.00", "reason": "Sobra na contagem"}),
]


@pytest.mark.parametrize("fixture", ["semi_prepared", "raw"])
async def test_manual_movements(client, as_admin, semi_prepared, raw, add_balance, fixture):
    """Inventory 12 · case 15, revised by Inventory 40: the semi-prepared item takes the Saída, the Perda
    and the Ajuste from the "Sem lote" (decision 152) and no Entrada; the raw one takes the four."""
    item = semi_prepared if fixture == "semi_prepared" else raw
    await add_balance(item, 10000)
    statuses = {}
    for movement_type, fields in MOVEMENTS:
        response = await client.post(MOVEMENTS_URL, json=_movement(item, movement_type, **fields), headers=as_admin)
        statuses[movement_type] = (response.status_code, response.json().get("error", {}).get("code"))

    assert statuses == {
        "purchase": (409, "SEMI_PREPARED_PURCHASE_NOT_ALLOWED") if fixture == "semi_prepared" else (201, None),
        "production_use": (201, None),
        "waste": (201, None),
        "stock_adjustment": (201, None),
    }


async def test_raw_item_keeps_the_current_behavior(client, as_admin, raw):
    """Inventory 12 · case 16: the calls of cases 11 to 15 on a raw item."""
    assert (await _patch(client, raw, {"name": "Tomate pelado"}, as_admin)).status_code == 200
    package = {"name": "Lata", "factor": {"quantity": "2.5", "unit": "kg"}}
    assert (await client.post(f"{ITEMS_URL}/{raw.id}/packages", json=package, headers=as_admin)).status_code == 201
    body = {"unit": "un", "equivalent": {"quantity": "200", "unit": "g"}}
    change = await client.post(f"{ITEMS_URL}/{raw.id}/unit-change/preview", json=body, headers=as_admin)
    assert change.status_code == 200
    status = await client.patch(f"{ITEMS_URL}/{raw.id}/status", json={"is_active": False}, headers=as_admin)
    assert status.status_code == 200
    await client.patch(f"{ITEMS_URL}/{raw.id}/status", json={"is_active": True}, headers=as_admin)
    purchase = _movement(raw, "purchase", cost={"unit_price": "12.00"})
    assert (await client.post(MOVEMENTS_URL, json=purchase, headers=as_admin)).status_code == 201


async def _count(db_session, model, column, item) -> int:
    return await db_session.scalar(select(func.count()).select_from(model).where(column == item.id))


async def test_delete_item_used_by_a_recipe(
    client, as_admin, db_session, raw, make_package, add_balance, company_a, audit_rows
):
    """Inventory 12 · case 17: any RESTRICT foreign key to the item refuses the deletion (D4)."""
    await make_package(raw)
    await add_balance(raw, 3000)
    # A real table, dropped with the test transaction: a temporary table cannot reference
    # a permanent one (Inventory 12, Revision 3)
    await db_session.execute(
        text("CREATE TABLE recipe_line_stub (item_id uuid REFERENCES inventory_items(id) ON DELETE RESTRICT)")
    )
    await db_session.execute(text("INSERT INTO recipe_line_stub VALUES (:id)"), {"id": raw.id})

    response = await client.delete(f"{ITEMS_URL}/{raw.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "ITEM_IN_USE"
    assert error(response)["message"] == (
        "Este insumo está em uso em fichas, compras, listas, grupos de contagem ou vendas e não pode ser excluído."
        " Inative-o, se não usa mais."
    )
    assert (
        await _count(db_session, InventoryItem, InventoryItem.id, raw),
        await _count(db_session, InventoryItemPackage, InventoryItemPackage.item_id, raw),
        await _count(db_session, StockMovement, StockMovement.item_id, raw),
    ) == (1, 1, 1)
    assert [row.action for row in await audit_rows(company_a)] == []
