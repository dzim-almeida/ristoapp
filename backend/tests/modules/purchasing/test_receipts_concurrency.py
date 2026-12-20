"""Deliveries, corrections and closing under real concurrency (Purchasing 04 §10, cases 42 to 51).

Real sessions and commits (`committed_company`). The first request keeps the purchase locked for 0.3 s
after reading it, so the second one always arrives while the first transaction is still open. The
password check is replaced by a yes: Argon2 is not what these cases are about."""

import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import InventoryItem, StockMovement
from src.modules.inventory.database.supplier_model import SupplierItem
from src.modules.inventory.normalization import normalize_name
from src.modules.purchasing.database.model import Purchase, PurchaseReceipt
from src.modules.purchasing.services import receipts as receipts_service
from tests.modules.inventory.conftest import error, insert_supplier
from tests.modules.purchasing.purchase_helpers import BASE, came, line, line_of
from tests.modules.purchasing.test_purchases_concurrency import _race, slow_first_call

pytestmark = pytest.mark.anyio

INVENTORY = "/api/v1/inventory"


@pytest.fixture(autouse=True)
def password_is_right(monkeypatch):
    async def yes(*args, **kwargs):
        return True

    monkeypatch.setattr(receipts_service, "verify_user_password", yes)


async def _seed(data):
    """Two items, two suppliers (Alvorada sells both, Beta sells the sugar), linked with a price; committed."""
    company, admin_id = data["company"], data["admin_id"]
    async with data["factory"]() as session:
        alvorada = await insert_supplier(session, company, admin_id, name="Alvorada")
        beta = await insert_supplier(session, company, admin_id, name="Beta")
        items = {}
        for name in ("Farinha", "Açúcar"):
            item = InventoryItem(
                company_id=company.id, created_by=admin_id, category_id=data["category"].id, group_id=data["group"].id,
                name=name, normalized_name=normalize_name(name), base_unit="g", unit="kg",
                min_stock=Decimal(0), max_stock=Decimal(1000000),
            )  # fmt: skip
            session.add(item)
            items[name] = item
        await session.flush()
        for supplier, item in ((alvorada, items["Farinha"]), (alvorada, items["Açúcar"]), (beta, items["Açúcar"])):
            session.add(
                SupplierItem(company_id=company.id, supplier_id=supplier.id, item_id=item.id, created_by=admin_id, price=Decimal("0.03"))
            )
        await session.commit()
    return alvorada, beta, items["Farinha"], items["Açúcar"]


async def _api(data, method: str, url: str, **kwargs):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return await getattr(client, method)(url, headers=data["admin"], **kwargs)


async def _placed(data, *lines):
    created = (await _api(data, "post", BASE, json={"name": "Compra", "items": list(lines)})).json()["data"]
    placed = await _api(data, "post", f"{BASE}/{created['id']}/confirm", json={"expected_updated_at": created["updated_at"]})
    assert placed.status_code == 200, placed.text
    return placed.json()["data"]


def _delivery(data, purchase, supplier, rows, missed=()):
    async def call(client):
        body = {"supplier_id": str(supplier.id) if supplier else None, "received": rows, "missed": list(missed)}
        return await client.post(f"{BASE}/{purchase['id']}/deliveries", json=body, headers=data["admin"])

    return call


async def _entries(data) -> list[StockMovement]:
    async with data["factory"]() as session:
        rows = await session.scalars(select(StockMovement).where(StockMovement.origin == "purchasing").order_by(StockMovement.entry_number))
        return list(rows)


def _lines_of(supplier_a, flour, sugar):
    return [line(flour, "2", "kg", supplier_id=str(supplier_a.id)), line(sugar, "1", "kg", supplier_id=str(supplier_a.id))]


async def test_two_deliveries_of_the_same_pedido_make_one_201_and_one_409(committed_purchasing_company, monkeypatch):
    """Case 42 (proved: without the lock both would write)."""
    data = committed_purchasing_company
    alvorada, beta, flour, sugar = await _seed(data)
    purchase = await _placed(data, line(flour, "2", "kg", supplier_id=str(alvorada.id)), line(sugar, "1", "kg", supplier_id=str(beta.id)))
    rows = [came(line_of(purchase, "Farinha")["id"])]  # the other Pedido keeps the purchase placed
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    responses = await _race(_delivery(data, purchase, alvorada, rows), _delivery(data, purchase, alvorada, rows))

    assert sorted(response.status_code for response in responses) == [201, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert error(loser)["code"] == "DELIVERY_ITEMS_MISMATCH"
    assert len(await _entries(data)) == 1  # one per line


async def test_deliveries_of_two_pedidos_together_complete_the_purchase_once(committed_purchasing_company, monkeypatch):
    """Case 43."""
    data = committed_purchasing_company
    alvorada, beta, flour, sugar = await _seed(data)
    purchase = await _placed(data, line(flour, "2", "kg", supplier_id=str(alvorada.id)), line(sugar, "1", "kg", supplier_id=str(beta.id)))
    flour_line, sugar_line = line_of(purchase, "Farinha"), line_of(purchase, "Açúcar")
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    responses = await _race(
        _delivery(data, purchase, alvorada, [came(flour_line["id"])]), _delivery(data, purchase, beta, [came(sugar_line["id"], "1", "kg", "30.00")])
    )

    assert [response.status_code for response in responses] == [201, 201]
    shown = (await _api(data, "get", f"{BASE}/{purchase['id']}")).json()["data"]
    assert (shown["status"], shown["active_receipts"]) == ("completed", 2)


@pytest.mark.parametrize("delivery_first", [True, False])
async def test_delivery_and_cancel_of_the_purchase(committed_purchasing_company, monkeypatch, delivery_first):
    """Case 44."""
    data = committed_purchasing_company
    alvorada, _, flour, sugar = await _seed(data)
    purchase = await _placed(data, *_lines_of(alvorada, flour, sugar))
    rows = [came(each["id"]) for each in purchase["items"]]
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def cancel(client):
        return await client.post(f"{BASE}/{purchase['id']}/cancel", json={"reason": "Compra feita por engano"}, headers=data["admin"])

    delivery = _delivery(data, purchase, alvorada, rows)
    first, second = (delivery, cancel) if delivery_first else (cancel, delivery)
    one, two = await _race(first, second)
    delivered, cancelled = (one, two) if delivery_first else (two, one)

    if delivery_first:
        assert (delivered.status_code, cancelled.status_code, error(cancelled)["code"]) == (201, 409, "PURCHASE_HAS_RECEIPTS")
    else:
        assert (cancelled.status_code, delivered.status_code, error(delivered)["code"]) == (200, 409, "PURCHASE_NOT_PLACED")


async def test_delivery_and_a_manual_entrada_of_the_same_item_never_deadlock(committed_purchasing_company, monkeypatch):
    """Case 45."""
    data = committed_purchasing_company
    alvorada, _, flour, sugar = await _seed(data)
    purchase = await _placed(data, *_lines_of(alvorada, flour, sugar))
    rows = [came(each["id"]) for each in purchase["items"]]
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def manual(client):
        body = {
            "movement_type": "purchase", "item_id": str(flour.id), "quantity": "1", "unit": "kg",
            "cost": {"total_value": "40.00"}, "supplier_id": str(alvorada.id),
        }  # fmt: skip
        return await client.post(f"{INVENTORY}/movements", json=body, headers=data["admin"])

    responses = await _race(_delivery(data, purchase, alvorada, rows), manual)

    assert [response.status_code for response in responses] == [201, 201]
    async with data["factory"]() as session:
        ledger = list(await session.scalars(select(StockMovement).where(StockMovement.item_id == flour.id, StockMovement.supplier_id.is_not(None)).order_by(StockMovement.entry_number)))
        link = await session.scalar(select(SupplierItem).where(SupplierItem.item_id == flour.id, SupplierItem.supplier_id == alvorada.id))
    assert len(ledger) == 2 and link.price == ledger[-1].unit_cost


async def test_delivery_and_the_inactivation_of_the_supplier_never_cross(committed_purchasing_company, monkeypatch):
    """Case 46."""
    data = committed_purchasing_company
    alvorada, _, flour, sugar = await _seed(data)
    purchase = await _placed(data, *_lines_of(alvorada, flour, sugar))
    rows = [came(each["id"]) for each in purchase["items"]]
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def inactivate(client):
        token = (await client.get(f"{INVENTORY}/suppliers/{alvorada.id}", headers=data["admin"])).json()["data"]["updated_at"]
        return await client.patch(f"{INVENTORY}/suppliers/{alvorada.id}", json={"expected_updated_at": token, "is_active": False}, headers=data["admin"])

    responses = await _race(_delivery(data, purchase, alvorada, rows), inactivate)

    assert responses[0].status_code in {201, 409} and responses[1].status_code in {200, 409}
    assert all(response.status_code < 500 for response in responses)


async def test_delivery_of_two_items_and_a_supplier_save_on_the_second_do_not_deadlock(committed_purchasing_company, monkeypatch):
    """Case 47."""
    data = committed_purchasing_company
    alvorada, beta, flour, sugar = await _seed(data)
    purchase = await _placed(data, *_lines_of(alvorada, flour, sugar))
    rows = [came(each["id"]) for each in purchase["items"]]
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def save(client):
        token = (await client.get(f"{INVENTORY}/suppliers/{beta.id}", headers=data["admin"])).json()["data"]["updated_at"]
        body = {"expected_updated_at": token, "items": {"set_price": [{"item_id": str(sugar.id), "price": "31.0000"}]}}
        return await client.patch(f"{INVENTORY}/suppliers/{beta.id}", json=body, headers=data["admin"])

    responses = await _race(_delivery(data, purchase, alvorada, rows), save)

    assert all(response.status_code < 500 for response in responses), [response.text for response in responses]
    assert responses[0].status_code == 201


async def test_two_corrections_of_the_same_item_are_serialized(committed_purchasing_company, monkeypatch):
    """Case 48."""
    data = committed_purchasing_company
    alvorada, _, flour, sugar = await _seed(data)
    purchase = await _placed(data, line(flour, "2", "kg", supplier_id=str(alvorada.id)))
    flour_line = purchase["items"][0]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await _delivery(data, purchase, alvorada, [came(flour_line["id"])])(client)).status_code == 201
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def correct(client):
        body = {"quantity": "2", "unit": "kg", "total_value": "64.00", "reason": "Valor da nota diferente", "password": "x"}
        return await client.post(f"{BASE}/{purchase['id']}/items/{flour_line['id']}/correct", json=body, headers=data["admin"])

    responses = await _race(correct, correct)

    assert [response.status_code for response in responses] == [201, 201]
    async with data["factory"]() as session:
        receipts = list(await session.scalars(select(PurchaseReceipt).order_by(PurchaseReceipt.created_at, PurchaseReceipt.id)))
        net = await session.scalar(select(func.sum(StockMovement.quantity)).where(StockMovement.item_id == flour.id))
    assert [receipt.status for receipt in receipts].count("active") == 1
    assert sum(1 for receipt in receipts if receipt.replaces_receipt_id is not None) == 2 and net == Decimal(2000)


async def test_a_correction_and_a_manual_exit_of_the_same_item_never_deadlock(committed_purchasing_company, monkeypatch):
    """Case 49 (the count validation is replaced by another writer that locks the item: a manual Perda)."""
    data = committed_purchasing_company
    alvorada, _, flour, _ = await _seed(data)
    purchase = await _placed(data, line(flour, "2", "kg", supplier_id=str(alvorada.id)))
    flour_line = purchase["items"][0]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await _delivery(data, purchase, alvorada, [came(flour_line["id"])])(client)).status_code == 201
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def correct(client):
        body = {"quantity": "2", "unit": "kg", "total_value": "64.00", "reason": "Valor da nota diferente", "password": "x"}
        return await client.post(f"{BASE}/{purchase['id']}/items/{flour_line['id']}/correct", json=body, headers=data["admin"])

    async def waste(client):
        return await client.post(
            f"{INVENTORY}/movements", json={"movement_type": "waste", "item_id": str(flour.id), "quantity": "500", "unit": "g", "reason": "Perda do dia"},
            headers=data["admin"],
        )  # fmt: skip

    responses = await _race(correct, waste)

    assert responses[0].status_code == 201 and responses[1].status_code < 500, [response.text for response in responses]


@pytest.mark.parametrize("close_first", [True, False])
async def test_close_and_a_delivery_of_the_same_pedido(committed_purchasing_company, monkeypatch, close_first):
    """Case 50."""
    data = committed_purchasing_company
    alvorada, _, flour, sugar = await _seed(data)
    purchase = await _placed(data, *_lines_of(alvorada, flour, sugar))
    rows = [came(each["id"]) for each in purchase["items"][:1]]
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def close(client):
        return await client.post(f"{BASE}/{purchase['id']}/close", json={"reason": "O resto não vem nesta compra"}, headers=data["admin"])

    delivery = _delivery(data, purchase, alvorada, rows, missed=[purchase["items"][1]["id"]])
    first, second = (close, delivery) if close_first else (delivery, close)
    one, two = await _race(first, second)
    closed, delivered = (one, two) if close_first else (two, one)

    assert closed.status_code == 200
    if close_first:
        assert (delivered.status_code, error(delivered)["code"]) == (409, "PURCHASE_NOT_PLACED")
    else:
        assert delivered.status_code == 201
        assert [item["status"] for item in closed.json()["data"]["items"]] == ["received", "cancelled"]


async def test_close_and_the_cancel_of_a_receipt_are_serialized(committed_purchasing_company, monkeypatch):
    """Case 51."""
    data = committed_purchasing_company
    alvorada, _, flour, sugar = await _seed(data)
    purchase = await _placed(data, *_lines_of(alvorada, flour, sugar))
    first_line, second_line = purchase["items"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await _delivery(data, purchase, alvorada, [came(first_line["id"])], missed=[second_line["id"]])(client)).status_code == 201
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)

    async def close(client):
        return await client.post(f"{BASE}/{purchase['id']}/close", json={"reason": "O resto não vem nesta compra"}, headers=data["admin"])

    async def cancel_receipt(client):
        body = {"reason": "Entrada lançada por engano", "password": "x"}
        return await client.post(f"{BASE}/{purchase['id']}/items/{first_line['id']}/cancel-receipt", json=body, headers=data["admin"])

    responses = await _race(close, cancel_receipt)

    assert [response.status_code for response in responses] == [200, 200]
    async with data["factory"]() as session:
        status = await session.scalar(select(Purchase.status).where(Purchase.id == uuid.UUID(purchase["id"])))
    assert status == "completed"
