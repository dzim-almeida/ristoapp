"""Suppliers on the registration of an item under real concurrency (Inventory 57 §6.3, cases 15 and 16).

Real sessions and commits; the first request keeps its critical read open for 0.3 s, so the second one
always arrives while the first transaction is still open.
"""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import supplier_repository
from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.database.supplier_model import SupplierItem
from tests.modules.inventory.conftest import error, insert_supplier
from tests.modules.inventory.test_supplier_items_concurrency import slow_first_call

pytestmark = pytest.mark.anyio

ITEMS = "/api/v1/inventory/items"
SUPPLIERS = "/api/v1/inventory/suppliers"


def _body(company_data, name: str, suppliers: list) -> dict:
    return {
        "name": name,
        "group_id": str(company_data["group"].id),
        "category_id": str(company_data["category"].id),
        "unit": "kg",
        "min_stock": "5",
        "max_stock": "30",
        "initial_stock": {"quantity": "0", "unit": "kg"},
        "suppliers": [{"supplier_id": str(supplier.id), "price": None} for supplier in suppliers],
    }


async def _suppliers(company_data, count: int):
    async with company_data["factory"]() as session:
        made = [await insert_supplier(session, company_data["company"], company_data["admin_id"], name=f"Fornecedor {i}") for i in range(count)]
        await session.commit()
        return made


def _slow_locked_read(monkeypatch) -> None:
    """The first read that LOCKS the supplier (the single save) keeps the lock for 0.3 s."""
    original = supplier_repository.get_supplier
    slept = False

    async def slow(*args, **kwargs):
        nonlocal slept
        result = await original(*args, **kwargs)
        if kwargs.get("lock") and not slept:
            slept = True
            await asyncio.sleep(0.3)
        return result

    monkeypatch.setattr(supplier_repository, "get_supplier", slow)


async def _race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.wait_for(asyncio.gather(one, two), timeout=30)


async def test_two_registrations_with_the_same_suppliers_in_opposite_orders_do_not_deadlock(committed_company, monkeypatch):
    """Inventory 57 · case 15."""
    one, two = await _suppliers(committed_company, 2)
    slow_first_call(monkeypatch, supplier_repository, "get_supplier")
    headers = committed_company["admin"]

    def create(name, suppliers):
        async def call(client):
            return await client.post(ITEMS, json=_body(committed_company, name, suppliers), headers=headers)

        return call

    responses = await _race(create("Farinha", [one, two]), create("Açúcar", [two, one]))

    assert [response.status_code for response in responses] == [201, 201]
    async with committed_company["factory"]() as session:
        assert await session.scalar(select(func.count()).select_from(SupplierItem)) == 4


async def test_a_registration_waits_for_the_inactivation_and_is_then_refused(committed_company, monkeypatch):
    """Inventory 57 · case 16: the supplier of the registration is never linked after it was inactivated."""
    [supplier] = await _suppliers(committed_company, 1)
    headers = committed_company["admin"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        updated_at = (await client.get(f"{SUPPLIERS}/{supplier.id}", headers=headers)).json()["data"]["updated_at"]
    _slow_locked_read(monkeypatch)

    async def inactivate(client):
        return await client.patch(
            f"{SUPPLIERS}/{supplier.id}", json={"expected_updated_at": updated_at, "is_active": False}, headers=headers
        )

    async def create(client):
        return await client.post(ITEMS, json=_body(committed_company, "Farinha", [supplier]), headers=headers)

    saved, created = await _race(inactivate, create)

    assert saved.status_code == 200
    assert created.status_code == 409 and error(created)["code"] == "SUPPLIER_INACTIVE"
    async with committed_company["factory"]() as session:
        assert await session.scalar(select(func.count()).select_from(InventoryItem)) == 0
        assert await session.scalar(select(func.count()).select_from(SupplierItem)) == 0
