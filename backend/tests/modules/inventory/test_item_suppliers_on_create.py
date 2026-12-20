"""POST /api/v1/inventory/items with suppliers (Inventory 57 §4 and §10, cases 01 to 14)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import (
    InventoryAuditLog,
    InventoryItem,
    InventoryItemPackage,
    StockMovement,
)
from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from src.modules.inventory.schemas.items import ImportItemRequest
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"


async def _count(db_session, model, company) -> int:
    return await db_session.scalar(select(func.count()).select_from(model).where(model.company_id == company.id))


async def _nothing_saved(db_session, company) -> bool:
    models = (InventoryItem, InventoryItemPackage, StockMovement, InventoryAuditLog, SupplierItem, SupplierPriceHistory)
    return all([await _count(db_session, model, company) == 0 for model in models])


@pytest.fixture
async def alvorada(make_supplier):
    return await make_supplier(name="Distribuidora Alvorada")


@pytest.fixture
async def boa_vista(make_supplier):
    return await make_supplier(name="Laticínios Boa Vista")


def _row(supplier, price=None) -> dict:
    return {"supplier_id": str(supplier.id), "price": price}


async def _item_suppliers(client, headers, item_id: str) -> list[dict]:
    response = await client.get(f"{URL}/{item_id}/suppliers", headers=headers)
    return response.json()["data"]


async def test_create_with_two_suppliers_links_both(client, as_admin, item_payload, alvorada, boa_vista):
    """Inventory 57 · case 01."""
    body = item_payload(suppliers=[_row(alvorada, "24.5000"), _row(boa_vista)])

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 201
    linked = await _item_suppliers(client, as_admin, response.json()["data"]["id"])
    assert {row["supplier"]["name"]: row["price"] for row in linked} == {
        "Distribuidora Alvorada": "24.5000",
        "Laticínios Boa Vista": None,
    }


@pytest.mark.parametrize("suppliers", [None, []])
async def test_create_without_suppliers_is_the_body_of_today(
    client, as_admin, db_session, company_a, item_payload, suppliers
):
    """Inventory 57 · case 02."""
    body = item_payload() if suppliers is None else item_payload(suppliers=suppliers)

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 201
    assert await _count(db_session, SupplierItem, company_a) == 0


async def test_price_is_kept_per_base_unit_and_read_back_per_display_unit(
    client, as_admin, db_session, item_payload, alvorada
):
    """Inventory 57 · case 03."""
    body = item_payload(unit="g", min_stock="500", max_stock="3000", packages=[], initial_stock={"quantity": "0", "unit": "g"}, initial_cost=None)
    body["initial_stock"] = {"quantity": "0", "unit": "g"}
    body["suppliers"] = [_row(alvorada, "0.0100")]

    response = await client.post(URL, json=body, headers=as_admin)

    assert response.status_code == 201, response.text
    item_id = response.json()["data"]["id"]
    link = await db_session.scalar(select(SupplierItem).where(SupplierItem.item_id == uuid.UUID(item_id)))
    assert link.price == Decimal("0.01000000")
    assert (await _item_suppliers(client, as_admin, item_id))[0]["price"] == "0.0100"


async def test_history_has_a_manual_row_only_for_the_supplier_with_a_price(
    client, as_admin, db_session, item_payload, alvorada, boa_vista
):
    """Inventory 57 · case 04."""
    response = await client.post(URL, json=item_payload(suppliers=[_row(alvorada, "24.5000"), _row(boa_vista)]), headers=as_admin)

    rows = list(await db_session.scalars(select(SupplierPriceHistory)))
    assert response.status_code == 201
    assert [(row.supplier_id, row.source) for row in rows] == [(alvorada.id, "manual")]


async def test_a_repeated_supplier_is_refused_and_nothing_is_saved(
    client, as_admin, db_session, company_a, item_payload, alvorada
):
    """Inventory 57 · case 05."""
    response = await client.post(URL, json=item_payload(suppliers=[_row(alvorada), _row(alvorada, "1")]), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert "suppliers" in {detail["field"] for detail in error(response)["details"]}
    assert await _nothing_saved(db_session, company_a)


async def test_more_than_twenty_suppliers_is_refused(client, as_admin, db_session, company_a, item_payload):
    """Inventory 57 · case 06."""
    rows = [{"supplier_id": str(uuid.uuid4()), "price": None} for _ in range(21)]

    response = await client.post(URL, json=item_payload(suppliers=rows), headers=as_admin)

    assert response.status_code == 422
    assert await _nothing_saved(db_session, company_a)


async def test_an_unknown_supplier_answers_404_at_its_row(
    client, as_admin, db_session, company_a, item_payload, alvorada
):
    """Inventory 57 · case 07."""
    unknown = {"supplier_id": str(uuid.uuid4()), "price": None}

    response = await client.post(URL, json=item_payload(suppliers=[_row(alvorada), unknown]), headers=as_admin)

    assert response.status_code == 404
    assert error(response)["code"] == "SUPPLIER_NOT_FOUND"
    assert error(response)["field"] == "suppliers.1.supplier_id"
    assert await _nothing_saved(db_session, company_a)


async def test_a_supplier_of_another_company_answers_404(
    client, as_admin, db_session, company_a, company_b, item_payload, make_supplier
):
    """Inventory 57 · case 08."""
    stranger = await make_supplier(company_b, name="Fornecedor de outra empresa")

    response = await client.post(URL, json=item_payload(suppliers=[_row(stranger)]), headers=as_admin)

    assert response.status_code == 404
    assert error(response)["code"] == "SUPPLIER_NOT_FOUND"
    assert await _nothing_saved(db_session, company_a)


async def test_an_inactive_supplier_answers_409_and_nothing_is_saved(
    client, as_admin, db_session, company_a, item_payload, make_supplier
):
    """Inventory 57 · cases 09 and 11: the item, the packages and the initial balance go too."""
    inactive = await make_supplier(name="Distribuidora Antiga", is_active=False)

    response = await client.post(URL, json=item_payload(suppliers=[_row(inactive)]), headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "SUPPLIER_INACTIVE"
    assert error(response)["field"] == "suppliers.0.supplier_id"
    assert await _nothing_saved(db_session, company_a)


@pytest.mark.parametrize("price", ["0", "-1", "1.23456", "100000", 24.5])
async def test_a_refused_price_names_its_row(client, as_admin, db_session, company_a, item_payload, alvorada, price):
    """Inventory 57 · case 10."""
    response = await client.post(URL, json=item_payload(suppliers=[_row(alvorada, price)]), headers=as_admin)

    assert response.status_code == 422
    assert "suppliers.0.price" in {detail["field"] for detail in error(response)["details"]}
    assert await _nothing_saved(db_session, company_a)


async def test_a_cook_cannot_create(client, as_cook, item_payload, alvorada):
    """Inventory 57 · case 12."""
    response = await client.post(URL, json=item_payload(suppliers=[_row(alvorada)]), headers=as_cook)

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"


async def test_an_import_row_carries_no_suppliers(item_payload):
    """Inventory 57 · case 13: the import inherits the field, empty."""
    body = item_payload(min_stock="5", max_stock="30")

    assert ImportItemRequest.model_validate(body).suppliers == []


async def test_the_rules_of_today_answer_before_the_suppliers(
    client, as_admin, db_session, company_a, item_payload, make_item, make_supplier
):
    """Inventory 57 · case 14."""
    await make_item(name="Milho em conserva")
    inactive = await make_supplier(name="Distribuidora Antiga", is_active=False)

    response = await client.post(URL, json=item_payload(suppliers=[_row(inactive)]), headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] != "SUPPLIER_INACTIVE"
