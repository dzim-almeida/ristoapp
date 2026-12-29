"""The `items` block of the single supplier save (Inventory 53 §4.1 and §6.2.8, cases 31 to 40)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/suppliers"


async def _save(client, headers, supplier_id, **body):
    """PATCH with the expected_updated_at of the last GET."""
    token = (await client.get(f"{BASE}/{supplier_id}", headers=headers)).json()["data"]["updated_at"]
    return await client.patch(f"{BASE}/{supplier_id}", json={"expected_updated_at": token, **body}, headers=headers)


async def _history(db_session, supplier, item) -> list[SupplierPriceHistory]:
    rows = await db_session.scalars(
        select(SupplierPriceHistory)
        .where(SupplierPriceHistory.supplier_id == supplier.id, SupplierPriceHistory.item_id == item.id)
        .order_by(SupplierPriceHistory.created_at)
    )
    return list(rows)


async def _link_count(db_session, supplier) -> int:
    return await db_session.scalar(
        select(func.count()).select_from(SupplierItem).where(SupplierItem.supplier_id == supplier.id)
    )


@pytest.fixture
async def supplier(make_supplier):
    return await make_supplier(name="Alvorada")


async def test_link_without_and_with_price_writes_one_history_row(client, as_admin, db_session, make_item, supplier):
    """Inventory 53 · case 31."""
    plain = await make_item(name="Arroz")
    priced = await make_item(name="Feijão")

    response = await _save(
        client,
        as_admin,
        supplier.id,
        items={"link": [{"item_id": str(plain.id)}, {"item_id": str(priced.id), "price": "38.9000"}]},
    )

    assert response.status_code == 200
    assert await _link_count(db_session, supplier) == 2
    assert await _history(db_session, supplier, plain) == []
    [row] = await _history(db_session, supplier, priced)
    assert row.price == Decimal("0.03890000")


async def test_set_price_writes_history_only_for_a_new_value_or_null(
    client, as_admin, db_session, make_item, link_supplier, supplier
):
    """Inventory 53 · case 32."""
    first = await make_item(name="Arroz")
    second = await make_item(name="Feijão")
    third = await make_item(name="Milho")
    await link_supplier(supplier, first, Decimal("0.0100"))
    await link_supplier(supplier, second, Decimal("0.0200"))
    await link_supplier(supplier, third, Decimal("0.0300"))

    response = await _save(
        client,
        as_admin,
        supplier.id,
        items={
            "set_price": [
                {"item_id": str(first.id), "price": "24.5000"},
                {"item_id": str(second.id), "price": "20.0000"},  # the same value
                {"item_id": str(third.id), "price": None},
            ]
        },
    )

    assert response.status_code == 200
    assert len(await _history(db_session, supplier, first)) == 1
    assert await _history(db_session, supplier, second) == []
    [row] = await _history(db_session, supplier, third)
    assert row.price is None


async def test_unlink_removes_the_link_and_keeps_the_history(
    client, as_admin, db_session, make_item, link_supplier, supplier
):
    """Inventory 53 · case 33."""
    item = await make_item(name="Arroz")
    await _save(client, as_admin, supplier.id, items={"link": [{"item_id": str(item.id), "price": "10.0000"}]})

    response = await _save(client, as_admin, supplier.id, items={"unlink": [str(item.id)]})

    assert response.status_code == 200
    assert await _link_count(db_session, supplier) == 0
    assert len(await _history(db_session, supplier, item)) == 1


async def test_invalid_blocks_return_422_on_items(client, as_admin, make_item, supplier):
    """Inventory 53 · case 34."""
    item = await make_item(name="Arroz")
    twice = {"link": [{"item_id": str(item.id)}], "unlink": [str(item.id)]}
    many = {"unlink": [str(uuid.uuid4()) for _ in range(101)]}

    for items in (twice, many, None):
        response = await _save(client, as_admin, supplier.id, items=items)

        assert response.status_code == 422
        assert "items" in [detail["field"] for detail in error(response)["details"]]


async def test_each_refusal_carries_the_path_of_its_row(
    client, as_admin, make_supplier, make_item, link_supplier, supplier
):
    """Inventory 53 · case 35."""
    missing = str(uuid.uuid4())
    inactive = await make_item(name="Inativo", is_active=False)
    produced = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    linked = await make_item(name="Ja vinculado")
    full = await make_item(name="Cheio")
    unlinked = await make_item(name="Sem vinculo")
    await link_supplier(supplier, linked)
    for index in range(20):
        await link_supplier(await make_supplier(name=f"Outro {index:02d}"), full)
    cases = [
        ({"link": [{"item_id": missing}]}, 404, "ITEM_NOT_FOUND", "items.link.0.item_id"),
        ({"link": [{"item_id": str(inactive.id)}]}, 409, "ITEM_INACTIVE", "items.link.0.item_id"),
        ({"link": [{"item_id": str(produced.id)}]}, 409, "SEMI_PREPARED_SUPPLIER_NOT_ALLOWED", "items.link.0.item_id"),
        ({"link": [{"item_id": str(linked.id)}]}, 409, "SUPPLIER_ITEM_ALREADY_LINKED", "items.link.0.item_id"),
        ({"link": [{"item_id": str(full.id)}]}, 409, "ITEM_SUPPLIER_LIMIT_REACHED", "items.link.0.item_id"),
        (
            {"set_price": [{"item_id": str(unlinked.id), "price": "1.0000"}]},
            404, "SUPPLIER_ITEM_NOT_FOUND", "items.set_price.0.item_id",
        ),
        ({"unlink": [str(unlinked.id)]}, 404, "SUPPLIER_ITEM_NOT_FOUND", "items.unlink.0.item_id"),
    ]  # fmt: skip

    for items, status_code, code, field in cases:
        response = await _save(client, as_admin, supplier.id, items=items)

        assert (response.status_code, error(response)["code"], error(response)["field"]) == (status_code, code, field)


async def test_link_is_checked_against_the_final_situation_of_the_supplier(
    client, as_admin, make_supplier, make_item, supplier
):
    """Inventory 53 · case 36."""
    item = await make_item(name="Arroz")
    inactive = await make_supplier(name="Inativo", is_active=False)

    deactivating = await _save(
        client, as_admin, supplier.id, is_active=False, items={"link": [{"item_id": str(item.id)}]}
    )
    reactivating = await _save(
        client, as_admin, inactive.id, is_active=True, items={"link": [{"item_id": str(item.id)}]}
    )
    still_inactive = await make_supplier(name="Continua inativo", is_active=False)
    already_inactive = await _save(client, as_admin, still_inactive.id, items={"link": [{"item_id": str(item.id)}]})

    assert (deactivating.status_code, error(deactivating)["code"], error(deactivating)["field"]) == (
        409, "SUPPLIER_INACTIVE", "is_active",
    )  # fmt: skip
    assert reactivating.status_code == 200
    assert reactivating.json()["data"]["is_active"] is True
    assert (already_inactive.status_code, error(already_inactive)["code"], error(already_inactive)["field"]) == (
        409, "SUPPLIER_INACTIVE", None,
    )  # fmt: skip


async def test_the_save_is_all_or_nothing(client, as_admin, db_session, make_item, supplier):
    """Inventory 53 · case 37."""
    one, two = await make_item(name="Arroz"), await make_item(name="Feijão")
    inactive = await make_item(name="Inativo", is_active=False)
    supplier_id = supplier.id  # the failed save expires the fixture objects

    response = await _save(
        client,
        as_admin,
        supplier_id,
        name="Nome Novo",
        items={"link": [{"item_id": str(one.id)}, {"item_id": str(two.id)}, {"item_id": str(inactive.id)}]},
    )

    assert (response.status_code, error(response)["field"]) == (409, "items.link.2.item_id")
    assert await db_session.scalar(
        select(func.count()).select_from(SupplierItem).where(SupplierItem.supplier_id == supplier_id)
    ) == 0
    assert (await client.get(f"{BASE}/{supplier_id}", headers=as_admin)).json()["data"]["name"] == "Alvorada"


async def test_an_item_of_another_company_is_a_404_on_its_row(client, as_admin, company_b, make_item, supplier):
    """Inventory 53 · case 38."""
    foreign = await make_item(company_b, name="Da B")

    response = await _save(client, as_admin, supplier.id, items={"link": [{"item_id": str(foreign.id)}]})

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        404, "ITEM_NOT_FOUND", "items.link.0.item_id",
    )  # fmt: skip


async def test_a_save_with_only_items_moves_updated_at_and_counts_the_links(client, as_admin, make_item, supplier):
    """Inventory 53 · case 39."""
    item = await make_item(name="Arroz")
    before = (await client.get(f"{BASE}/{supplier.id}", headers=as_admin)).json()["data"]

    response = await _save(client, as_admin, supplier.id, items={"link": [{"item_id": str(item.id)}]})

    data = response.json()["data"]
    assert data["updated_at"] != before["updated_at"]
    assert data["item_count"] == 1


async def test_set_price_accepts_an_inactive_supplier_and_item(
    client, as_admin, make_supplier, make_item, link_supplier
):
    """Inventory 53 · case 40."""
    inactive_supplier = await make_supplier(name="Inativo", is_active=False)
    inactive_item = await make_item(name="Inativo", is_active=False)
    await link_supplier(inactive_supplier, inactive_item)

    response = await _save(
        client, as_admin, inactive_supplier.id, items={"set_price": [{"item_id": str(inactive_item.id), "price": "5.0000"}]}
    )

    assert response.status_code == 200
