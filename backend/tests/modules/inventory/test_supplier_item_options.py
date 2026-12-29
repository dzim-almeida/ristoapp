"""GET /api/v1/inventory/suppliers/{supplier_id}/item-options (Inventory 53 §4 and §6.2.9, cases 41 and 42)."""

import pytest

from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/suppliers"


async def test_search_by_name_and_sku_returns_raw_active_items_with_the_flags(
    client, as_admin, make_supplier, make_item, link_supplier
):
    """Inventory 53 · case 41."""
    supplier = await make_supplier(name="Alvorada")
    mine = await make_item(name="Farinha de trigo", sku="FAR-01")
    full = await make_item(name="Farinha de milho")
    await make_item(name="Farinha velha", is_active=False)
    await make_item(name="Farinha produzida", kind="semi_prepared", base_unit="ml", unit="l")
    await link_supplier(supplier, mine)
    for index in range(20):
        await link_supplier(await make_supplier(name=f"Outro {index:02d}"), full)

    by_name = await client.get(f"{BASE}/{supplier.id}/item-options", params={"search": "FARINHA"}, headers=as_admin)
    by_sku = await client.get(f"{BASE}/{supplier.id}/item-options", params={"search": "far-0"}, headers=as_admin)

    rows = by_name.json()["data"]
    assert [row["item"]["name"] for row in rows] == ["Farinha de milho", "Farinha de trigo"]
    assert [(row["is_linked"], row["at_supplier_limit"]) for row in rows] == [(False, True), (True, False)]
    assert [row["item"]["name"] for row in by_sku.json()["data"]] == ["Farinha de trigo"]


async def test_options_return_at_most_twenty(client, as_admin, make_supplier, make_item):
    """Inventory 53 · case 41 (25 possible results)."""
    supplier = await make_supplier(name="Alvorada")
    for index in range(25):
        await make_item(name=f"Insumo {index:02d}")

    response = await client.get(f"{BASE}/{supplier.id}/item-options", params={"search": "insumo"}, headers=as_admin)

    names = [row["item"]["name"] for row in response.json()["data"]]
    assert len(names) == 20 and names == sorted(names)


async def test_options_refuse_another_company_the_cook_and_a_missing_search(
    client, as_admin, as_cook, company_b, make_supplier
):
    """Inventory 53 · case 42."""
    foreign = await make_supplier(company_b, name="Da B")
    mine = await make_supplier(name="Alvorada")

    other = await client.get(f"{BASE}/{foreign.id}/item-options", params={"search": "x"}, headers=as_admin)
    cook = await client.get(f"{BASE}/{mine.id}/item-options", params={"search": "x"}, headers=as_cook)
    missing = await client.get(f"{BASE}/{mine.id}/item-options", headers=as_admin)

    assert (other.status_code, error(other)["code"]) == (404, "SUPPLIER_NOT_FOUND")
    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert missing.status_code == 422
