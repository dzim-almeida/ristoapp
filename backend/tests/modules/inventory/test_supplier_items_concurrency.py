"""Supplier links and prices under real concurrency (Inventory 53 §6.2.5, cases 26 to 28 and 43).

Real sessions and commits; the first request keeps its critical read open for 0.3 s, so the
second one always arrives while the first transaction is still open.
"""

import asyncio
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import repository, supplier_repository
from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from src.modules.inventory.normalization import normalize_name
from tests.modules.inventory.conftest import error, insert_supplier

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/suppliers"


def slow_first_call(monkeypatch, module, name: str) -> None:
    """The first call of module.<name> sleeps 0.3 s after reading."""
    original = getattr(module, name)
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        result = await original(*args, **kwargs)
        calls += 1
        if calls == 1:
            await asyncio.sleep(0.3)
        return result

    monkeypatch.setattr(module, name, slow)


async def _race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.wait_for(asyncio.gather(one, two), timeout=30)


async def _seed(company_data, *, suppliers: int, items: int):
    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        made_suppliers = [
            await insert_supplier(session, company, admin_id, name=f"Fornecedor {i:02d}") for i in range(suppliers)
        ]
        made_items = []
        for index in range(items):
            name = f"Insumo {index:02d}"
            item = InventoryItem(
                company_id=company.id, created_by=admin_id, category_id=company_data["category"].id,
                group_id=company_data["group"].id, name=name, normalized_name=normalize_name(name),
                base_unit="g", unit="kg", min_stock=Decimal(0), max_stock=Decimal(1000),
            )  # fmt: skip
            session.add(item)
            made_items.append(item)
        await session.commit()
        return made_suppliers, made_items


async def _count(company_data, model, *conditions) -> int:
    async with company_data["factory"]() as session:
        return await session.scalar(select(func.count()).select_from(model).where(*conditions))


async def test_two_links_of_the_same_pair_make_one_201_and_one_409(committed_company, monkeypatch):
    """Inventory 53 · case 26."""
    [supplier], [item] = await _seed(committed_company, suppliers=1, items=1)
    slow_first_call(monkeypatch, supplier_repository, "get_link")
    headers = committed_company["admin"]

    async def link(client):
        return await client.post(f"{BASE}/{supplier.id}/items", json={"item_id": str(item.id)}, headers=headers)

    responses = await _race(link, link)

    assert sorted(response.status_code for response in responses) == [201, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert error(loser)["code"] == "SUPPLIER_ITEM_ALREADY_LINKED"
    assert await _count(committed_company, SupplierItem, SupplierItem.item_id == item.id) == 1


async def test_the_twentieth_supplier_wins_and_the_twenty_first_loses(committed_company, monkeypatch):
    """Inventory 53 · case 27."""
    suppliers, [item] = await _seed(committed_company, suppliers=21, items=1)
    async with committed_company["factory"]() as session:
        for supplier in suppliers[:19]:
            session.add(
                SupplierItem(
                    company_id=supplier.company_id, supplier_id=supplier.id, item_id=item.id,
                    created_by=committed_company["admin_id"],
                )  # fmt: skip
            )
        await session.commit()
    slow_first_call(monkeypatch, supplier_repository, "count_item_links")
    headers = committed_company["admin"]

    def link(supplier):
        async def call(client):
            return await client.post(f"{BASE}/{supplier.id}/items", json={"item_id": str(item.id)}, headers=headers)

        return call

    responses = await _race(link(suppliers[19]), link(suppliers[20]))

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert error(next(r for r in responses if r.status_code == 409))["code"] == "ITEM_SUPPLIER_LIMIT_REACHED"
    assert await _count(committed_company, SupplierItem, SupplierItem.item_id == item.id) == 20


async def test_two_price_corrections_of_the_same_link_both_succeed_in_order(committed_company, monkeypatch):
    """Inventory 53 · case 28."""
    [supplier], [item] = await _seed(committed_company, suppliers=1, items=1)
    async with committed_company["factory"]() as session:
        session.add(
            SupplierItem(
                company_id=supplier.company_id, supplier_id=supplier.id, item_id=item.id,
                created_by=committed_company["admin_id"],
            )  # fmt: skip
        )
        await session.commit()
    slow_first_call(monkeypatch, supplier_repository, "get_link")
    headers = committed_company["admin"]

    def correct(price):
        async def call(client):
            return await client.patch(f"{BASE}/{supplier.id}/items/{item.id}", json={"price": price}, headers=headers)

        return call

    responses = await _race(correct("10.0000"), correct("20.0000"))

    assert [response.status_code for response in responses] == [200, 200]
    async with committed_company["factory"]() as session:
        link = await session.scalar(select(SupplierItem).where(SupplierItem.item_id == item.id))
    assert link.price == Decimal("0.02000000")
    assert await _count(committed_company, SupplierPriceHistory, SupplierPriceHistory.item_id == item.id) == 2


async def test_opposite_orders_and_a_pair_route_never_deadlock(committed_company, monkeypatch):
    """Inventory 53 · case 43."""
    (one, two), (first, second) = await _seed(committed_company, suppliers=2, items=2)
    slow_first_call(monkeypatch, repository, "lock_items_by_ids")
    headers = committed_company["admin"]

    def save(supplier, order):
        async def call(client):
            token = (await client.get(f"{BASE}/{supplier.id}", headers=headers)).json()["data"]["updated_at"]
            body = {"expected_updated_at": token, "items": {"link": [{"item_id": str(item.id)} for item in order]}}
            return await client.patch(f"{BASE}/{supplier.id}", json=body, headers=headers)

        return call

    responses = await _race(save(one, [first, second]), save(two, [second, first]))
    assert [response.status_code for response in responses] == [200, 200]

    # A save with set_price at the same time as the pair route of the same link
    async def save_price(client):
        token = (await client.get(f"{BASE}/{one.id}", headers=headers)).json()["data"]["updated_at"]
        body = {"expected_updated_at": token, "items": {"set_price": [{"item_id": str(first.id), "price": "1.0000"}]}}
        return await client.patch(f"{BASE}/{one.id}", json=body, headers=headers)

    async def pair_price(client):
        return await client.patch(f"{BASE}/{one.id}/items/{first.id}", json={"price": "2.0000"}, headers=headers)

    responses = await _race(save_price, pair_price)
    assert [response.status_code for response in responses] == [200, 200]
