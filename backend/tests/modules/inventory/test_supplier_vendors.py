"""The `vendors` block of the single supplier save (Inventory 52 §6.2, cases 18 to 27)."""

import pytest

from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/suppliers"


async def _get(client, headers, supplier_id) -> dict:
    return (await client.get(f"{BASE}/{supplier_id}", headers=headers)).json()["data"]


async def _save(client, headers, supplier_id, vendors, **extra):
    moment = (await _get(client, headers, supplier_id))["updated_at"]
    body = {"expected_updated_at": moment, "vendors": vendors, **extra}
    return await client.patch(f"{BASE}/{supplier_id}", json=body, headers=headers)


def _row(vendor, **changes) -> dict:
    """The row of an existing vendor as the screen sends it back."""
    row = {"id": vendor["id"], "name": vendor["name"], "phone": vendor["phone"], "is_primary": vendor["is_primary"]}
    return row | changes


async def test_first_new_vendor_of_a_supplier_without_vendors_becomes_primary(client, as_admin, make_supplier):
    """Inventory 52 · case 18."""
    supplier = await make_supplier(name="Alvorada")

    response = await _save(client, as_admin, supplier.id, [{"name": "Ana Lima", "phone": "11912345678", "is_primary": False}])

    assert response.status_code == 200
    [vendor] = response.json()["data"]["vendors"]
    assert vendor["is_primary"] is True


async def test_a_new_primary_replaces_the_current_one(client, as_admin, make_supplier, make_vendor):
    """Inventory 52 · case 19."""
    supplier = await make_supplier(name="Alvorada")
    current = await make_vendor(supplier, name="Ana Lima", is_primary=True)
    rows = [
        {"id": str(current.id), "name": "Ana Lima", "phone": "11987654321", "is_primary": False},
        {"name": "Bruno Dias", "phone": "11974560011", "is_primary": True},
    ]

    response = await _save(client, as_admin, supplier.id, rows)

    assert response.status_code == 200
    assert [(v["name"], v["is_primary"]) for v in response.json()["data"]["vendors"]] == [
        ("Bruno Dias", True),
        ("Ana Lima", False),
    ]


async def test_invalid_vendor_lists_return_422_on_the_vendors_field(client, as_admin, make_supplier, make_vendor):
    """Inventory 52 · case 20."""
    supplier = await make_supplier(name="Alvorada")
    vendor = await make_vendor(supplier, name="Ana Lima", is_primary=True)
    eleven = [{"name": f"Vendedor {i}", "phone": "11912345678"} for i in range(11)]
    two_primaries = [
        {"name": "Ana Lima", "phone": "11912345678", "is_primary": True},
        {"name": "Bruno Dias", "phone": "11974560011", "is_primary": True},
    ]
    repeated = [
        {"id": str(vendor.id), "name": "Ana Lima", "phone": "11912345678"},
        {"id": str(vendor.id), "name": "Ana Lima", "phone": "11912345678"},
    ]

    for rows in (eleven, two_primaries, repeated):
        response = await _save(client, as_admin, supplier.id, rows)

        assert response.status_code == 422
        assert "vendors" in [detail["field"] for detail in error(response)["details"]]


async def test_a_row_with_id_updates_the_vendor_and_a_bad_phone_points_at_the_row(
    client, as_admin, make_supplier, make_vendor
):
    """Inventory 52 · case 21."""
    supplier = await make_supplier(name="Alvorada")
    vendor = await make_vendor(supplier, name="Ana Lima", is_primary=True)
    row = {"id": str(vendor.id), "name": "Ana Souza", "phone": "(21) 91234-5678", "is_primary": True}

    ok = await _save(client, as_admin, supplier.id, [row])
    bad = await _save(client, as_admin, supplier.id, [row | {"phone": "123"}])

    assert ok.status_code == 200
    [updated] = ok.json()["data"]["vendors"]
    assert (updated["id"], updated["name"], updated["phone"]) == (str(vendor.id), "Ana Souza", "21912345678")
    assert bad.status_code == 422
    assert "vendors.0.phone" in [detail["field"] for detail in error(bad)["details"]]


async def test_swapping_the_primary_works_and_resending_the_same_list_changes_nothing(
    client, as_admin, make_supplier, make_vendor
):
    """Inventory 52 · case 22."""
    supplier = await make_supplier(name="Alvorada")
    await make_vendor(supplier, name="Ana Lima", is_primary=True)
    await make_vendor(supplier, name="Bruno Dias")
    before = await _get(client, as_admin, supplier.id)
    ana, bruno = (_row(v) for v in sorted(before["vendors"], key=lambda v: v["name"]))

    swapped = await _save(client, as_admin, supplier.id, [ana | {"is_primary": False}, bruno | {"is_primary": True}])
    again = await _save(client, as_admin, supplier.id, [ana | {"is_primary": False}, bruno | {"is_primary": True}])

    assert swapped.status_code == 200
    assert [(v["name"], v["is_primary"]) for v in swapped.json()["data"]["vendors"]] == [
        ("Bruno Dias", True),
        ("Ana Lima", False),
    ]
    assert again.status_code == 200
    assert again.json()["data"]["updated_at"] == swapped.json()["data"]["updated_at"]


async def test_omitting_a_non_primary_vendor_removes_it(client, as_admin, make_supplier, make_vendor):
    """Inventory 52 · case 23."""
    supplier = await make_supplier(name="Alvorada")
    await make_vendor(supplier, name="Ana Lima", is_primary=True)
    await make_vendor(supplier, name="Bruno Dias")
    ana = next(v for v in (await _get(client, as_admin, supplier.id))["vendors"] if v["name"] == "Ana Lima")

    response = await _save(client, as_admin, supplier.id, [_row(ana)])

    assert [v["name"] for v in response.json()["data"]["vendors"]] == ["Ana Lima"]
    assert [v["name"] for v in (await _get(client, as_admin, supplier.id))["vendors"]] == ["Ana Lima"]


async def test_omitting_the_primary_and_marking_another_makes_the_other_primary(
    client, as_admin, make_supplier, make_vendor
):
    """Inventory 52 · case 24."""
    supplier = await make_supplier(name="Alvorada")
    await make_vendor(supplier, name="Ana Lima", is_primary=True)
    await make_vendor(supplier, name="Bruno Dias")
    bruno = next(v for v in (await _get(client, as_admin, supplier.id))["vendors"] if v["name"] == "Bruno Dias")

    response = await _save(client, as_admin, supplier.id, [_row(bruno, is_primary=True)])

    assert response.status_code == 200
    assert [(v["name"], v["is_primary"]) for v in response.json()["data"]["vendors"]] == [("Bruno Dias", True)]


async def test_an_empty_list_removes_every_vendor(client, as_admin, make_supplier, make_vendor):
    """Inventory 52 · case 25."""
    supplier = await make_supplier(name="Alvorada")
    await make_vendor(supplier, name="Ana Lima", is_primary=True)

    response = await _save(client, as_admin, supplier.id, [])

    assert response.json()["data"]["vendors"] == []
    listing = await client.get(BASE, headers=as_admin)
    assert listing.json()["data"][0]["primary_vendor"] is None


async def test_a_vendor_id_of_another_supplier_returns_404_on_the_row(client, as_admin, make_supplier, make_vendor):
    """Inventory 52 · case 26."""
    supplier = await make_supplier(name="Alvorada")
    other = await make_supplier(name="Outro")
    foreign = await make_vendor(other, name="Bruno Dias", is_primary=True)
    rows = [
        {"name": "Ana Lima", "phone": "11912345678"},
        {"id": str(foreign.id), "name": "Bruno Dias", "phone": "11987654321"},
    ]

    response = await _save(client, as_admin, supplier.id, rows)

    assert response.status_code == 404
    assert error(response)["code"] == "VENDOR_NOT_FOUND"
    assert error(response)["field"] == "vendors.1.id"
    assert (await _get(client, as_admin, supplier.id))["vendors"] == []


async def test_vendors_of_another_company_are_invisible(client, as_admin, company_b, make_supplier, make_vendor):
    """Inventory 52 · case 27."""
    supplier = await make_supplier(name="Alvorada")
    foreign_supplier = await make_supplier(company_b, name="Da B")
    foreign_vendor = await make_vendor(foreign_supplier, name="Bruno Dias", is_primary=True)
    row = {"id": str(foreign_vendor.id), "name": "Bruno Dias", "phone": "11987654321"}

    by_id = await _save(client, as_admin, supplier.id, [row])
    through_supplier = await client.patch(
        f"{BASE}/{foreign_supplier.id}",
        json={"expected_updated_at": "2026-12-15T14:03:11.204Z", "vendors": []},
        headers=as_admin,
    )

    assert by_id.status_code == 404
    assert error(by_id)["code"] == "VENDOR_NOT_FOUND"
    assert through_supplier.status_code == 404
    assert error(through_supplier)["code"] == "SUPPLIER_NOT_FOUND"
