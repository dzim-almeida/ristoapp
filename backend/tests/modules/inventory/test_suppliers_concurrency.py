"""Suppliers under real concurrency (Inventory 52 §10, cases 28 and 29).

Real sessions and commits; the first request keeps its critical read open for 0.3 s, so the
second one always arrives while the first transaction is still open.
"""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import supplier_repository
from src.modules.inventory.database.supplier_model import Supplier, SupplierVendor
from tests.modules.inventory.conftest import error, insert_supplier, insert_vendor

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/suppliers"


def slow_first_call(monkeypatch, name: str, *, only_locked: bool = False) -> None:
    """The first call of supplier_repository.<name> sleeps 0.3 s after reading."""
    original = getattr(supplier_repository, name)
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        result = await original(*args, **kwargs)
        if not only_locked or kwargs.get("lock"):
            calls += 1
            if calls == 1:
                await asyncio.sleep(0.3)
        return result

    monkeypatch.setattr(supplier_repository, name, slow)


async def _race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.wait_for(asyncio.gather(one, two), timeout=30)


async def test_two_creates_with_the_same_name_make_one_201_and_one_409(committed_company, monkeypatch):
    """Inventory 52 · case 28."""
    slow_first_call(monkeypatch, "find_supplier_by_name")
    headers = committed_company["admin"]

    async def create(client):
        return await client.post(BASE, json={"name": "Distribuidora Alvorada"}, headers=headers)

    responses = await _race(create, create)

    assert sorted(response.status_code for response in responses) == [201, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert error(loser)["code"] == "SUPPLIER_ALREADY_EXISTS"
    async with committed_company["factory"]() as session:
        count = await session.scalar(
            select(func.count()).select_from(Supplier).where(Supplier.company_id == committed_company["company"].id)
        )
    assert count == 1


async def test_two_saves_with_the_same_token_make_one_200_and_one_409_and_one_primary(
    committed_company, monkeypatch
):
    """Inventory 52 · case 29."""
    company, admin_id = committed_company["company"], committed_company["admin_id"]
    async with committed_company["factory"]() as session:
        supplier = await insert_supplier(session, company, admin_id, name="Alvorada")
        ana = await insert_vendor(session, supplier, admin_id, name="Ana Lima", is_primary=True)
        bruno = await insert_vendor(session, supplier, admin_id, name="Bruno Dias")
        await session.commit()
        token = supplier.updated_at.isoformat()
    slow_first_call(monkeypatch, "get_supplier", only_locked=True)
    headers = committed_company["admin"]

    def save(primary_id):
        rows = [
            {"id": str(vendor.id), "name": vendor.name, "phone": vendor.phone, "is_primary": vendor.id == primary_id}
            for vendor in (ana, bruno)
        ]

        async def call(client):
            return await client.patch(
                f"{BASE}/{supplier.id}", json={"expected_updated_at": token, "vendors": rows}, headers=headers
            )

        return call

    responses = await _race(save(bruno.id), save(ana.id))

    assert sorted(response.status_code for response in responses) == [200, 409]
    assert error(next(r for r in responses if r.status_code == 409))["code"] == "SUPPLIER_CHANGED"
    async with committed_company["factory"]() as session:
        primaries = await session.scalar(
            select(func.count()).select_from(SupplierVendor).where(
                SupplierVendor.supplier_id == supplier.id, SupplierVendor.is_primary
            )
        )
    assert primaries == 1
