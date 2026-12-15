"""GET /api/v1/inventory/items/{item_id}/history (Inventory 04 §4.8)."""

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.inventory.database.model import InventoryAuditLog, InventoryItem
from tests.modules.inventory.conftest import ITEMS_URL, error, package_id

pytestmark = pytest.mark.anyio


def _history(item_id) -> str:
    return f"{ITEMS_URL}/{item_id}/history"


async def test_history_of_a_new_item(client, as_admin, created_item):
    """Inventory 04 · case 54."""
    response = await client.get(_history(created_item["id"]), headers=as_admin)

    assert response.status_code == 200
    entries = response.json()["data"]
    assert sorted((e["entity_type"], e["action"], e["entity_name"]) for e in entries) == [
        ("item", "create", "Milho em conserva"),
        ("package", "create", "Caixa"),
        ("package", "create", "Lata"),
    ]
    item_entry = next(e for e in entries if e["entity_type"] == "item")
    assert set(item_entry) == {
        "id", "entity_type", "entity_id", "entity_name", "action", "changes", "actor_name", "created_at",
    }  # fmt: skip
    assert (item_entry["entity_id"], item_entry["actor_name"]) == (created_item["id"], "Admin A")
    assert item_entry["changes"]["name"] == {"from": None, "to": "Milho em conserva"}


async def test_history_lists_newest_first_with_deleted_packages(committed_company, item_payload):
    """Inventory 04 · case 55; Inventory 09 · case 07 (an old valuation rule change stays as
    logged). Real commits: each request gets its own now()."""
    admin, cook = committed_company["admin"], committed_company["cook"]
    body = item_payload(category_id=str(committed_company["category"].id), group_id=str(committed_company["group"].id))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        item = (await client.post(ITEMS_URL, json=body, headers=admin)).json()["data"]
        item_id = item["id"]
        await client.patch(f"{ITEMS_URL}/{item_id}", json={"name": "Milho verde"}, headers=admin)
        # The rule change route is gone (ADR-001): an entry of the old screen, as it was logged
        async with committed_company["factory"]() as session:
            author = await session.scalar(select(InventoryItem.created_by).where(InventoryItem.id == item_id))
            session.add(
                InventoryAuditLog(
                    company_id=committed_company["company"].id,
                    created_by=author,
                    actor_name="Admin C",
                    entity_type="item",
                    entity_id=uuid.UUID(item_id),
                    item_id=uuid.UUID(item_id),
                    entity_name="Milho verde",
                    action="update",
                    changes={"valuation_method": {"from": "moving_average", "to": "last_purchase"}},
                )
            )
            await session.commit()
        created = await client.post(
            f"{ITEMS_URL}/{item_id}/packages", json={"name": "Fardo", "factor": {"quantity": "6", "unit": "kg"}}, headers=admin
        )
        fardo = package_id(created.json()["data"], "Fardo")
        await client.delete(f"{ITEMS_URL}/{item_id}/packages/{fardo}", headers=admin)

        as_admin = (await client.get(_history(item_id), headers=admin)).json()
        as_cook = await client.get(_history(item_id), headers=cook)

    entries = as_admin["data"]
    assert [(e["entity_type"], e["action"], e["entity_name"]) for e in entries[:4]] == [
        ("package", "delete", "Fardo"),
        ("package", "create", "Fardo"),
        ("item", "update", "Milho verde"),
        ("item", "update", "Milho verde"),
    ]
    assert entries[2]["changes"] == {"valuation_method": {"from": "moving_average", "to": "last_purchase"}}
    assert entries[3]["changes"] == {"name": {"from": "Milho em conserva", "to": "Milho verde"}}
    assert {e["action"] for e in entries[4:]} == {"create"}
    assert as_admin["meta"]["total_items"] == 7
    # Inventory 04 · case 56, revised by Inventory 33: the history is closed to the cook
    assert as_cook.status_code == 403


async def test_history_is_paginated(client, as_admin, created_item):
    """Inventory 04 · case 57."""
    response = await client.get(_history(created_item["id"]), params={"page_size": 2}, headers=as_admin)

    body = response.json()
    assert len(body["data"]) == 2
    assert body["meta"] == {"page": 1, "page_size": 2, "total_items": 3, "total_pages": 2}


async def test_history_of_another_company_or_deleted_item(
    client, as_admin, created_item, make_item, make_category, company_b
):
    """Inventory 04 · case 58."""
    category_b = await make_category(company_b, name="Secos")
    item_b = await make_item(company_b, category_b)
    await client.delete(f"{ITEMS_URL}/{created_item['id']}", headers=as_admin)

    for item_id in (item_b.id, created_item["id"], uuid.uuid4()):
        response = await client.get(_history(item_id), headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_history_ignores_other_items_and_categories(client, as_admin, created_item, item_payload):
    """Inventory 04 · case 59."""
    other = item_payload(name="Ervilha", sku=None)
    await client.post(ITEMS_URL, json=other, headers=as_admin)
    await client.post("/api/v1/inventory/categories", json={"name": "Carnes"}, headers=as_admin)

    entries = (await client.get(_history(created_item["id"]), headers=as_admin)).json()["data"]

    assert {e["entity_name"] for e in entries} == {"Milho em conserva", "Lata", "Caixa"}
