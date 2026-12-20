"""Supplier item links and prices by pair (Inventory 53 §4 and §10, cases 01 to 20)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/suppliers"
ITEMS = "/api/v1/inventory/items"


async def _link(client, headers, supplier, item, **body):
    return await client.post(f"{BASE}/{supplier.id}/items", json={"item_id": str(item.id), **body}, headers=headers)


async def _history(db_session, supplier, item) -> list[SupplierPriceHistory]:
    rows = await db_session.scalars(
        select(SupplierPriceHistory)
        .where(SupplierPriceHistory.supplier_id == supplier.id, SupplierPriceHistory.item_id == uuid.UUID(str(item.id)))
        .order_by(SupplierPriceHistory.created_at)
    )
    return list(rows)


async def _stored(db_session, supplier, item) -> SupplierItem | None:
    return await db_session.scalar(
        select(SupplierItem).where(SupplierItem.supplier_id == supplier.id, SupplierItem.item_id == item.id)
    )


@pytest.fixture
async def supplier(make_supplier):
    return await make_supplier(name="Distribuidora Alvorada")


@pytest.fixture
async def item(make_item):
    return await make_item(name="Farinha de trigo")  # base g, shown in kg


async def test_link_without_a_price(client, as_admin, supplier, item):
    """Inventory 53 · case 01."""
    response = await _link(client, as_admin, supplier, item)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["price"], data["price_source"], data["price_updated_at"]) == (None, None, None)
    assert data["item"]["id"] == str(item.id) and data["item"]["unit"] == "kg"
    assert (await client.get(f"{BASE}/{supplier.id}", headers=as_admin)).json()["data"]["item_count"] == 1


async def test_link_with_a_price_keeps_it_per_base_unit_and_writes_history(
    client, as_admin, db_session, supplier, item, admin_a
):
    """Inventory 53 · case 02."""
    response = await _link(client, as_admin, supplier, item, price="32.9000")

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["price"], data["price_source"]) == ("32.9000", "manual")
    assert (await _stored(db_session, supplier, item)).price == Decimal("0.03290000")
    [row] = await _history(db_session, supplier, item)
    assert (row.price, row.source, row.actor_name) == (Decimal("0.03290000"), "manual", admin_a[0].name)


async def test_link_twice_returns_409(client, as_admin, supplier, item):
    """Inventory 53 · case 03."""
    await _link(client, as_admin, supplier, item)

    response = await _link(client, as_admin, supplier, item)

    assert response.status_code == 409
    assert error(response)["code"] == "SUPPLIER_ITEM_ALREADY_LINKED"
    assert error(response)["field"] == "item_id"


async def test_link_refuses_inactive_supplier_inactive_item_and_semi_prepared(
    client, as_admin, make_supplier, make_item, item, supplier
):
    """Inventory 53 · case 04."""
    inactive_supplier = await make_supplier(name="Inativo", is_active=False)
    inactive_item = await make_item(name="Item inativo", is_active=False)
    produced = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")

    by_supplier = await _link(client, as_admin, inactive_supplier, item)
    by_item = await _link(client, as_admin, supplier, inactive_item)
    by_kind = await _link(client, as_admin, supplier, produced)

    assert (by_supplier.status_code, error(by_supplier)["code"]) == (409, "SUPPLIER_INACTIVE")
    assert (by_item.status_code, error(by_item)["code"]) == (409, "ITEM_INACTIVE")
    assert (by_kind.status_code, error(by_kind)["code"]) == (409, "SEMI_PREPARED_SUPPLIER_NOT_ALLOWED")


async def test_new_price_updates_the_link_and_adds_history(client, as_admin, db_session, supplier, item):
    """Inventory 53 · case 05."""
    first = await _link(client, as_admin, supplier, item, price="32.9000")

    response = await client.patch(f"{BASE}/{supplier.id}/items/{item.id}", json={"price": "35.0000"}, headers=as_admin)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["price"] == "35.0000"
    assert data["price_updated_at"] != first.json()["data"]["price_updated_at"]
    assert len(await _history(db_session, supplier, item)) == 2


async def test_same_price_writes_nothing(client, as_admin, db_session, supplier, item):
    """Inventory 53 · case 06."""
    first = await _link(client, as_admin, supplier, item, price="32.9000")

    response = await client.patch(f"{BASE}/{supplier.id}/items/{item.id}", json={"price": "32.9"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["price_updated_at"] == first.json()["data"]["price_updated_at"]
    assert len(await _history(db_session, supplier, item)) == 1


async def test_null_price_clears_it_with_history(client, as_admin, db_session, supplier, item):
    """Inventory 53 · case 07."""
    await _link(client, as_admin, supplier, item, price="32.9000")

    response = await client.patch(f"{BASE}/{supplier.id}/items/{item.id}", json={"price": None}, headers=as_admin)

    data = response.json()["data"]
    assert (response.status_code, data["price"], data["price_source"]) == (200, None, "manual")
    assert [row.price for row in await _history(db_session, supplier, item)] == [Decimal("0.03290000"), None]


@pytest.mark.parametrize(
    "body",
    [{}, {"price": 10}, {"price": "0"}, {"price": "-1"}, {"price": "1.12345"}, {"price": "100000"}],
)
async def test_invalid_price_returns_422(client, as_admin, supplier, item, body):
    """Inventory 53 · case 08."""
    await _link(client, as_admin, supplier, item)

    response = await client.patch(f"{BASE}/{supplier.id}/items/{item.id}", json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_price_per_gram_item(client, as_admin, db_session, make_item, supplier):
    """Inventory 53 · case 09."""
    grams = await make_item(name="Sal grosso", unit="g")

    response = await _link(client, as_admin, supplier, grams, price="0.0329")

    assert response.json()["data"]["price"] == "0.0329"
    assert (await _stored(db_session, supplier, grams)).price == Decimal("0.03290000")


async def test_display_unit_change_moves_the_displayed_price(client, as_admin, db_session, supplier, item):
    """Inventory 53 · case 10."""
    await _link(client, as_admin, supplier, item, price="32.9000")
    item.unit = "g"
    await db_session.flush()

    rows = (await client.get(f"{BASE}/{supplier.id}/items", headers=as_admin)).json()["data"]

    assert (rows[0]["price"], rows[0]["item"]["unit"]) == ("0.0329", "g")


async def test_price_correction_accepts_inactive_supplier_and_item(
    client, as_admin, db_session, make_supplier, make_item, link_supplier
):
    """Inventory 53 · case 11."""
    supplier = await make_supplier(name="Inativo", is_active=False)
    item = await make_item(name="Item inativo", is_active=False)
    await link_supplier(supplier, item)

    response = await client.patch(f"{BASE}/{supplier.id}/items/{item.id}", json={"price": "10.0000"}, headers=as_admin)

    assert response.status_code == 200


async def test_unlink_removes_the_link_and_keeps_the_history(client, as_admin, db_session, supplier, item):
    """Inventory 53 · case 12."""
    await _link(client, as_admin, supplier, item, price="32.9000")

    response = await client.delete(f"{BASE}/{supplier.id}/items/{item.id}", headers=as_admin)

    assert response.status_code == 204
    assert (await client.get(f"{BASE}/{supplier.id}/items", headers=as_admin)).json()["data"] == []
    assert (await client.get(f"{BASE}/{supplier.id}", headers=as_admin)).json()["data"]["item_count"] == 0
    assert len(await _history(db_session, supplier, item)) == 1


async def test_relink_starts_without_a_price(client, as_admin, db_session, supplier, item):
    """Inventory 53 · case 13."""
    await _link(client, as_admin, supplier, item, price="32.9000")
    await client.delete(f"{BASE}/{supplier.id}/items/{item.id}", headers=as_admin)

    response = await _link(client, as_admin, supplier, item)

    assert response.json()["data"]["price"] is None
    assert len(await _history(db_session, supplier, item)) == 1


async def test_patch_and_delete_of_an_unlinked_pair_return_404(client, as_admin, supplier, item):
    """Inventory 53 · case 14."""
    patch = await client.patch(f"{BASE}/{supplier.id}/items/{item.id}", json={"price": None}, headers=as_admin)
    delete = await client.delete(f"{BASE}/{supplier.id}/items/{item.id}", headers=as_admin)

    for response in (patch, delete):
        assert (response.status_code, error(response)["code"]) == (404, "SUPPLIER_ITEM_NOT_FOUND")


async def test_item_supplier_limit(client, as_admin, make_supplier, link_supplier, item):
    """Inventory 53 · case 15."""
    for index in range(20):
        await link_supplier(await make_supplier(name=f"Fornecedor {index:02d}"), item)
    extra = await make_supplier(name="Fornecedor 21")

    response = await _link(client, as_admin, extra, item)

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_SUPPLIER_LIMIT_REACHED")


async def test_list_of_links_paginates_by_item_name_and_refuses_search(
    client, as_admin, make_supplier, make_item, link_supplier, supplier
):
    """Inventory 53 · case 16."""
    other = await make_supplier(name="Outro")
    banana = await make_item(name="Banana")
    arroz = await make_item(name="Arroz")
    await link_supplier(supplier, banana)
    await link_supplier(supplier, arroz)
    await link_supplier(other, await make_item(name="Cebola"))

    page = await client.get(f"{BASE}/{supplier.id}/items", params={"page": 1, "page_size": 1}, headers=as_admin)
    search = await client.get(f"{BASE}/{supplier.id}/items", params={"search": "ar"}, headers=as_admin)

    assert [row["item"]["name"] for row in page.json()["data"]] == ["Arroz"]
    assert page.json()["meta"]["total_items"] == 2
    assert search.status_code == 422


async def test_base_unit_change_clears_prices_with_history(
    client, as_admin, db_session, make_supplier, link_supplier, created_item
):
    """Inventory 53 · case 17."""
    from tests.modules.inventory.conftest import TO_UNITS

    item_ref = uuid.UUID(str(created_item["id"]))
    priced_one = await make_supplier(name="Com preco um")
    priced_two = await make_supplier(name="Com preco dois")
    unpriced = await make_supplier(name="Sem preco")
    await link_supplier(priced_one, item_ref, Decimal("0.0100"))
    await link_supplier(priced_two, item_ref, Decimal("0.0200"))
    await link_supplier(unpriced, item_ref)

    response = await client.post(f"{ITEMS}/{item_ref}/base-unit-change", json=TO_UNITS, headers=as_admin)

    assert response.status_code == 200
    links = list(await db_session.scalars(select(SupplierItem).where(SupplierItem.item_id == item_ref)))
    by_supplier = {link.supplier_id: link for link in links}
    for supplier in (priced_one, priced_two):
        await db_session.refresh(by_supplier[supplier.id])
        assert (by_supplier[supplier.id].price, by_supplier[supplier.id].price_source) == (None, "base_unit_change")
        [row] = await _history(db_session, supplier, type("Ref", (), {"id": item_ref}))
        assert (row.price, row.source) == (None, "base_unit_change")
    assert by_supplier[unpriced.id].price_source is None
    assert await _history(db_session, unpriced, type("Ref", (), {"id": item_ref})) == []


async def test_deleting_a_newly_created_item_takes_links_and_history(
    client, as_admin, db_session, make_supplier, link_supplier, created_item
):
    """Inventory 53 · case 18."""
    item_ref = uuid.UUID(str(created_item["id"]))
    supplier = await make_supplier(name="Alvorada")
    await link_supplier(supplier, item_ref, Decimal("0.0100"))
    await client.patch(f"{BASE}/{supplier.id}/items/{item_ref}", json={"price": "12.0000"}, headers=as_admin)

    response = await client.delete(f"{ITEMS}/{item_ref}", headers=as_admin)

    assert response.status_code == 204
    for model in (SupplierItem, SupplierPriceHistory):
        count = await db_session.scalar(select(func.count()).select_from(model).where(model.item_id == item_ref))
        assert count == 0


async def test_another_company_is_invisible(client, as_admin, company_b, make_supplier, make_item, supplier):
    """Inventory 53 · case 19."""
    foreign_item = await make_item(company_b, name="Insumo da B")
    foreign_supplier = await make_supplier(company_b, name="Fornecedor da B")

    by_item = await _link(client, as_admin, supplier, foreign_item)
    by_supplier = await client.get(f"{BASE}/{foreign_supplier.id}/items", headers=as_admin)

    assert (by_item.status_code, error(by_item)["code"], error(by_item)["field"]) == (404, "ITEM_NOT_FOUND", "item_id")
    assert (by_supplier.status_code, error(by_supplier)["code"]) == (404, "SUPPLIER_NOT_FOUND")


async def test_the_database_refuses_a_link_across_companies(
    db_session, company_a, admin_a, make_supplier, make_item, company_b
):
    """Inventory 53 · case 20."""
    supplier = await make_supplier(name="Da A")
    foreign_item = await make_item(company_b, name="Insumo da B")

    with pytest.raises(IntegrityError) as raised:
        async with db_session.begin_nested():
            db_session.add(
                SupplierItem(
                    company_id=company_a.id, supplier_id=supplier.id, item_id=foreign_item.id, created_by=admin_a[0].id
                )
            )
            await db_session.flush()

    assert "fk_supplier_items_item_inventory_items" in str(raised.value)
