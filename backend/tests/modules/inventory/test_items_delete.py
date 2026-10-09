"""DELETE /api/v1/inventory/items/{item_id} (Inventory 04 §4.6 and §6.5)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem, InventoryItemPackage, StockMovement
from tests.modules.inventory.conftest import TO_UNITS, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"


async def _remaining(db_session, item_id) -> dict[str, int]:
    item_id = uuid.UUID(str(item_id))
    counts = {}
    for name, model, column in (
        ("items", InventoryItem, InventoryItem.id),
        ("packages", InventoryItemPackage, InventoryItemPackage.item_id),
        ("movements", StockMovement, StockMovement.item_id),
    ):
        counts[name] = await db_session.scalar(select(func.count()).select_from(model).where(column == item_id))
    return counts


async def test_delete_newly_created_item_cascades(client, as_stockist, as_admin, created_item, db_session):
    """Inventory 04 · case 35."""
    response = await client.delete(f"{URL}/{created_item['id']}", headers=as_stockist)

    assert response.status_code == 204
    assert response.content == b""
    assert await _remaining(db_session, created_item["id"]) == {"items": 0, "packages": 0, "movements": 0}
    read = await client.get(f"{URL}/{created_item['id']}", headers=as_admin)
    assert (read.status_code, error(read)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_delete_leaves_the_full_snapshot(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 36."""
    await client.delete(f"{URL}/{created_item['id']}", headers=as_admin)

    [row] = [row for row in await audit_rows(company_a) if row.action == "delete"]
    assert (row.entity_type, str(row.entity_id), str(row.item_id), row.entity_name) == (
        "item",
        created_item["id"],
        created_item["id"],
        "Milho em conserva",
    )
    changes = row.changes
    assert changes["name"] == {"from": "Milho em conserva", "to": None}
    assert changes["min_stock"] == {"from": "5000.0000", "to": None}
    packages = changes["packages"]["from"]
    assert changes["packages"]["to"] is None
    assert sorted(package["name"] for package in packages) == ["Caixa", "Lata"]
    assert set(packages[0]) == {"id", "name", "factor", "is_active"}
    [movement] = changes["movements"]["from"]
    assert movement == {
        "id": movement["id"],
        "movement_type": "initial_balance",
        "input_quantity": "10.000",
        "input_unit": None,
        "package_id": next(p["id"] for p in packages if p["name"] == "Lata"),
        "applied_factor": "1200.0000",
        "quantity": "12000.0000",
        "total_value": "129.00",
        "unit_cost": "0.01075000",
    }


async def test_delete_after_a_base_unit_change(client, as_admin, created_item, db_session):
    """Inventory 04 · case 37."""
    await client.post(f"{URL}/{created_item['id']}/base-unit-change", json=TO_UNITS, headers=as_admin)

    response = await client.delete(f"{URL}/{created_item['id']}", headers=as_admin)

    assert response.status_code == 204
    assert await _remaining(db_session, created_item["id"]) == {"items": 0, "packages": 0, "movements": 0}


async def test_delete_inactive_newly_created_item(client, as_admin, make_item):
    """Inventory 04 · case 38."""
    item = await make_item(is_active=False)

    response = await client.delete(f"{URL}/{item.id}", headers=as_admin)

    assert response.status_code == 204


async def test_delete_refused_after_a_purchase(client, as_admin, make_item, add_movement, db_session):
    """Inventory 04 · case 39."""
    item = await make_item()
    await add_movement(item)
    await add_movement(item, movement_type="purchase", total_value=Decimal("10.00"), unit_cost=Decimal("0.01"))

    response = await client.delete(f"{URL}/{item.id}", headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_NOT_NEWLY_CREATED")
    assert (await _remaining(db_session, item.id))["movements"] == 2


async def test_delete_by_cook_or_of_another_company(client, as_cook, as_admin, created_item, make_item, make_category, company_b):
    """Inventory 04 · case 40."""
    category_b = await make_category(company_b, name="Secos")
    item_b = await make_item(company_b, category_b)

    cook = await client.delete(f"{URL}/{created_item['id']}", headers=as_cook)
    other = await client.delete(f"{URL}/{item_b.id}", headers=as_admin)

    assert cook.status_code == 403
    assert (other.status_code, error(other)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_category_can_be_deleted_after_its_item(client, as_admin, created_item):
    """Inventory 04 · case 41."""
    category_id = created_item["category"]["id"]
    await client.delete(f"{URL}/{created_item['id']}", headers=as_admin)

    listed = (await client.get("/api/v1/inventory/categories", headers=as_admin)).json()["data"]
    deleted = await client.delete(f"/api/v1/inventory/categories/{category_id}", headers=as_admin)

    assert next(c["item_count"] for c in listed if c["id"] == category_id) == 0
    assert deleted.status_code == 204
