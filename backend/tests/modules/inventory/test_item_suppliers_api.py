"""GET /api/v1/inventory/items/{item_id}/suppliers (Inventory 53 §4, cases 21 to 25)."""

from decimal import Decimal

import pytest

from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

ITEMS = "/api/v1/inventory/items"


async def test_lists_active_suppliers_first_then_by_name_with_price_unit_and_vendor(
    client, as_admin, make_supplier, make_vendor, make_item, link_supplier
):
    """Inventory 53 · case 21."""
    item = await make_item(name="Farinha")
    zeta = await make_supplier(name="Zeta")
    alfa = await make_supplier(name="Alfa", is_active=False)
    beta = await make_supplier(name="Beta")
    await make_vendor(beta, name="Ana Lima", is_primary=True)
    await link_supplier(zeta, item, Decimal("0.0329"))
    await link_supplier(alfa, item)
    await link_supplier(beta, item, Decimal("0.0100"))

    response = await client.get(f"{ITEMS}/{item.id}/suppliers", headers=as_admin)

    rows = response.json()["data"]
    assert [row["supplier"]["name"] for row in rows] == ["Beta", "Zeta", "Alfa"]
    assert [row["price"] for row in rows] == ["10.0000", "32.9000", None]
    assert rows[0]["unit"] == "kg" and rows[0]["primary_vendor_name"] == "Ana Lima"
    assert rows[1]["primary_vendor_name"] is None


async def test_item_without_suppliers_and_semi_prepared_return_an_empty_list(client, as_admin, make_item):
    """Inventory 53 · case 22."""
    plain = await make_item(name="Sal")
    produced = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")

    for item in (plain, produced):
        response = await client.get(f"{ITEMS}/{item.id}/suppliers", headers=as_admin)
        assert (response.status_code, response.json()["data"]) == (200, [])


async def test_item_of_another_company_returns_404(client, as_admin, company_b, make_item):
    """Inventory 53 · case 23."""
    foreign = await make_item(company_b, name="Da B")

    response = await client.get(f"{ITEMS}/{foreign.id}/suppliers", headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_the_cook_is_refused(client, as_cook, make_item):
    """Inventory 53 · case 24."""
    item = await make_item(name="Sal")

    response = await client.get(f"{ITEMS}/{item.id}/suppliers", headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_links_of_company_b_stay_out_of_the_list_of_company_a(
    client, as_admin, company_b, make_supplier, make_item, link_supplier
):
    """Inventory 53 · case 25."""
    mine = await make_item(name="Farinha")
    theirs = await make_item(company_b, name="Farinha")
    await link_supplier(await make_supplier(company_b, name="Da B"), theirs, Decimal("0.01"))

    response = await client.get(f"{ITEMS}/{mine.id}/suppliers", headers=as_admin)

    assert response.json()["data"] == []
