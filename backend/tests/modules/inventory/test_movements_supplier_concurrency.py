"""The Entrada with a supplier under real concurrency (Inventory 54 §10, cases 31 to 34).

Real sessions and commits; the first request keeps its critical read open for 0.3 s, so the
second one always arrives while the first transaction is still open.
"""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.core.errors import AppError
from src.main import app
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, StockMovement, StockOrigin
from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.public import PurchaseRequest, StockReference, post_purchase_entry, reverse_purchase_entry
from src.modules.inventory.services import supplier_bridge
from src.modules.inventory.database import supplier_repository
from tests.modules.inventory.conftest import error, insert_supplier

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory"


def slow_first_call(monkeypatch, module, name: str) -> None:
    """The first call of module.<name> sleeps 0.3 s after running."""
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


async def _seed(data):
    """A supplier linked to an item, committed."""
    company, admin_id = data["company"], data["admin_id"]
    async with data["factory"]() as session:
        supplier = await insert_supplier(session, company, admin_id, name="Alvorada")
        item = InventoryItem(
            company_id=company.id, created_by=admin_id, category_id=data["category"].id, group_id=data["group"].id,
            name="Farinha", normalized_name=normalize_name("Farinha"), base_unit="g", unit="kg",
            min_stock=Decimal(0), max_stock=Decimal(100000),
        )  # fmt: skip
        session.add(item)
        await session.flush()
        session.add(SupplierItem(company_id=company.id, supplier_id=supplier.id, item_id=item.id, created_by=admin_id))
        await session.commit()
        return supplier, item


def _entry_call(data, item, supplier):
    async def call(client):
        body = {
            "movement_type": "purchase", "item_id": str(item.id), "quantity": "2", "unit": "kg",
            "cost": {"total_value": "70.00"}, "supplier_id": str(supplier.id),
        }  # fmt: skip
        return await client.post(f"{BASE}/movements", json=body, headers=data["admin"])

    return call


def _price_call(data, item, supplier, price):
    async def call(client):
        return await client.patch(
            f"{BASE}/suppliers/{supplier.id}/items/{item.id}", json={"price": price}, headers=data["admin"]
        )

    return call


async def _link_and_history(data, supplier, item):
    async with data["factory"]() as session:
        link = await session.scalar(select(SupplierItem).where(SupplierItem.item_id == item.id))
        count = await session.scalar(
            select(func.count()).select_from(SupplierPriceHistory).where(SupplierPriceHistory.item_id == item.id)
        )
    return link, count


@pytest.mark.parametrize("entry_first", [True, False])
async def test_entry_and_manual_price_correction_never_deadlock(committed_company, monkeypatch, entry_first):
    """Inventory 54 · case 31."""
    supplier, item = await _seed(committed_company)
    if entry_first:
        slow_first_call(monkeypatch, supplier_bridge, "check_entry_supplier")
    else:
        slow_first_call(monkeypatch, supplier_repository, "get_link")  # the manual correction holds the link
    entry = _entry_call(committed_company, item, supplier)
    manual = _price_call(committed_company, item, supplier, "10.0000")

    first, second = (entry, manual) if entry_first else (manual, entry)
    responses = await _race(first, second)

    assert sorted(response.status_code for response in responses) == [200, 201]
    link, history = await _link_and_history(committed_company, supplier, item)
    assert history == 2
    # The last to write wins: the second request of the race
    assert link.price == (Decimal("0.01000000") if entry_first else Decimal("0.03500000"))


async def test_entry_and_unlink_are_ordered_by_the_item_lock(committed_company, monkeypatch):
    """Inventory 54 · case 32."""
    supplier, item = await _seed(committed_company)
    slow_first_call(monkeypatch, supplier_bridge, "check_entry_supplier")

    async def unlink(client):
        return await client.delete(f"{BASE}/suppliers/{supplier.id}/items/{item.id}", headers=committed_company["admin"])

    entry_then_unlink = await _race(_entry_call(committed_company, item, supplier), unlink)
    assert [response.status_code for response in entry_then_unlink] == [201, 204]

    # Re-link, then the unlink goes first and the Entrada finds the pair gone
    async with committed_company["factory"]() as session:
        session.add(
            SupplierItem(
                company_id=supplier.company_id, supplier_id=supplier.id, item_id=item.id,
                created_by=committed_company["admin_id"],
            )  # fmt: skip
        )
        await session.commit()
    monkeypatch.undo()
    slow_first_call(monkeypatch, supplier_repository, "get_link")
    unlink_then_entry = await _race(unlink, _entry_call(committed_company, item, supplier))
    assert [response.status_code for response in unlink_then_entry] == [204, 422]
    assert error(unlink_then_entry[1])["code"] == "SUPPLIER_NOT_LINKED"


async def test_entry_and_inactivation_never_cross(committed_company, monkeypatch):
    """Inventory 54 · case 33."""
    supplier, item = await _seed(committed_company)
    headers = committed_company["admin"]

    async def inactivate(client):
        token = (await client.get(f"{BASE}/suppliers/{supplier.id}", headers=headers)).json()["data"]["updated_at"]
        return await client.patch(
            f"{BASE}/suppliers/{supplier.id}", json={"expected_updated_at": token, "is_active": False}, headers=headers
        )

    slow_first_call(monkeypatch, supplier_bridge, "check_entry_supplier")
    entry_first = await _race(_entry_call(committed_company, item, supplier), inactivate)
    assert [response.status_code for response in entry_first] == [201, 200]

    # The supplier is inactive now: the Entrada is refused with the business error, never a 500
    refused = await _race(_entry_call(committed_company, item, supplier), _entry_call(committed_company, item, supplier))
    assert [response.status_code for response in refused] == [409, 409]
    assert error(refused[0])["code"] == "SUPPLIER_INACTIVE"


async def test_two_reversals_of_the_same_purchase_line_make_one_reversal(committed_company, monkeypatch):
    """Inventory 54 · case 34."""
    supplier, item = await _seed(committed_company)
    ctx = SecurityContext(
        user_id=committed_company["admin_id"], company_id=committed_company["company"].id,
        role=CompanyRole.ADMIN, name="Admin C",
    )  # fmt: skip
    order = StockReference(origin=StockOrigin.PURCHASING, id=uuid.uuid4(), code="PD-0001")
    async with committed_company["factory"]() as session:
        request = PurchaseRequest.model_validate(
            {"movement_type": "purchase", "item_id": str(item.id), "quantity": "2", "unit": "kg", "cost": {"total_value": "70.00"}}
        )
        posted = await post_purchase_entry(session, ctx, request, reference=order)
        await session.commit()
    slow_first_call(monkeypatch, repository, "is_reversed")

    async def reverse():
        async with committed_company["factory"]() as session:
            try:
                await reverse_purchase_entry(
                    session, ctx, posted.movement_id, reference=order, reason="Pedido recebido com erro"
                )
                await session.commit()
                return "ok"
            except AppError as exc:
                await session.rollback()
                return exc.code

    first = asyncio.create_task(reverse())
    await asyncio.sleep(0.1)
    second = asyncio.create_task(reverse())
    results = await asyncio.wait_for(asyncio.gather(first, second), timeout=30)

    assert sorted(results) == ["MOVEMENT_ALREADY_REVERSED", "ok"]
    async with committed_company["factory"]() as session:
        count = await session.scalar(
            select(func.count()).select_from(StockMovement).where(StockMovement.reversal_of_id == posted.movement_id)
        )
    assert count == 1
