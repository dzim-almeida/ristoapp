"""Deletion and change of unit of the same item under real concurrency (Inventory 04 §10.6; Inventory 63).

Real sessions and commits; the first request to lock the item keeps the lock for 0.3 s,
so the second one always arrives while the first transaction is still open.
"""

import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, InventoryItemPackage, InventoryItemReplacement, StockMovement
from tests.item_replacement import allow_password, confirm, preview
from tests.modules.inventory.conftest import ITEMS_URL

pytestmark = pytest.mark.anyio

TO_UNITS = {"unit": "un", "new_quantity": "24"}


@pytest.fixture
def slow_first_lock(monkeypatch):
    """The first get_item(for_update=True) keeps the row lock for 0.3 s."""
    original = repository.get_item
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        item = await original(*args, **kwargs)
        if kwargs.get("for_update"):
            calls += 1
            if calls == 1:
                await asyncio.sleep(0.3)
        return item

    monkeypatch.setattr(repository, "get_item", slow)


@pytest.fixture
async def committed_item(committed_company, item_payload) -> str:
    body = item_payload(category_id=str(committed_company["category"].id), group_id=str(committed_company["group"].id))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(ITEMS_URL, json=body, headers=committed_company["admin"])
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


@pytest.fixture
async def token(committed_company, committed_item) -> str:
    await allow_password(committed_company)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await preview(client, committed_company["admin"], committed_item, **TO_UNITS)
    assert response.status_code == 200, response.text
    return response.json()["data"]["review_token"]


async def _race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.gather(one, two)


async def _count(factory, model, column, item_id) -> int:
    async with factory() as session:
        return await session.scalar(select(func.count()).select_from(model).where(column == uuid.UUID(item_id)))


def _change(item_id, headers, token):
    return lambda client: confirm(client, headers, item_id, token, **TO_UNITS)


def _delete(item_id, headers):
    return lambda client: client.delete(f"{ITEMS_URL}/{item_id}", headers=headers)


async def test_delete_waits_for_the_change_of_unit(committed_company, committed_item, token, slow_first_lock):
    """Inventory 04 · case 60: the item that gave way stays, with its history."""
    admin, factory = committed_company["admin"], committed_company["factory"]

    async def later(client):
        await asyncio.sleep(0.4)  # the password of the change takes longer than the head start of _race
        return await _delete(committed_item, admin)(client)

    change, delete = await _race(_change(committed_item, admin, token), later)

    assert change.status_code == 201, change.text
    assert (delete.status_code, delete.json()["error"]["code"]) == (409, "ITEM_REPLACED")
    assert await _count(factory, StockMovement, StockMovement.item_id, committed_item) == 2


async def test_the_change_of_unit_waits_for_the_delete(committed_company, committed_item, token, slow_first_lock):
    """Inventory 04 · case 61."""
    admin, factory = committed_company["admin"], committed_company["factory"]

    delete, change = await _race(_delete(committed_item, admin), _change(committed_item, admin, token))

    assert delete.status_code == 204
    assert (change.status_code, change.json()["error"]["code"]) == (404, "ITEM_NOT_FOUND")
    assert await _count(factory, StockMovement, StockMovement.item_id, committed_item) == 0


async def test_a_double_click_changes_the_unit_once(committed_company, committed_item, token, slow_first_lock):
    """Inventory 04 · case 62."""
    admin, factory = committed_company["admin"], committed_company["factory"]
    click = _change(committed_item, admin, token)

    first, second = await _race(click, click)

    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json()["data"]["item"]["id"] == second.json()["data"]["item"]["id"]
    assert await _count(factory, InventoryItemReplacement, InventoryItemReplacement.old_item_id, committed_item) == 1
    assert await _count(factory, InventoryItem, InventoryItem.id, committed_item) == 1
    assert await _count(factory, InventoryItemPackage, InventoryItemPackage.item_id, committed_item) == 2
