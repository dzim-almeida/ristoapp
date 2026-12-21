"""Supplier routes of the inventory module (Inventory 52 §4 and §10, cases 01 to 17 and 33 to 37)."""

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.supplier_model import Supplier
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/suppliers"


async def _get(client, headers, supplier_id) -> dict:
    response = await client.get(f"{BASE}/{supplier_id}", headers=headers)
    assert response.status_code == 200
    return response.json()["data"]


async def _patch(client, headers, supplier_id, **body):
    """PATCH carrying the expected_updated_at of the last GET, unless the test passes its own."""
    if "expected_updated_at" not in body:
        body["expected_updated_at"] = (await _get(client, headers, supplier_id))["updated_at"]
    return await client.patch(f"{BASE}/{supplier_id}", json=body, headers=headers)


async def _supplier_count(db_session, company) -> int:
    return await db_session.scalar(select(func.count()).select_from(Supplier).where(Supplier.company_id == company.id))


# --- create ------------------------------------------------------------------------------------


async def test_admin_creates_a_supplier_with_only_the_name(client, as_admin):
    """Inventory 52 · case 01."""
    response = await client.post(BASE, json={"name": "Distribuidora Alvorada"}, headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["name"] == "Distribuidora Alvorada"
    assert data["is_active"] is True
    assert data["vendors"] == []
    assert data["item_count"] == 0
    assert data["description"] is None


async def test_stockist_creates_with_two_vendors_and_the_first_becomes_primary(client, as_stockist):
    """Inventory 52 · case 02."""
    body = {
        "name": "Frigorífico Boi Bom",
        "vendors": [
            {"name": "Mariana Souza", "phone": "11912345678"},
            {"name": "Renata Faria", "phone": "(11) 97456-0011"},
        ],
    }

    response = await client.post(BASE, json=body, headers=as_stockist)

    assert response.status_code == 201
    vendors = response.json()["data"]["vendors"]
    assert [(v["name"], v["is_primary"]) for v in vendors] == [("Mariana Souza", True), ("Renata Faria", False)]
    assert vendors[1]["phone"] == "11974560011"


async def test_create_with_the_second_vendor_marked_primary(client, as_admin):
    """Inventory 52 · case 03."""
    body = {
        "name": "Hortifruti Sol",
        "vendors": [
            {"name": "Ana Lima", "phone": "11912345678"},
            {"name": "Bruno Dias", "phone": "11974560011", "is_primary": True},
        ],
    }

    response = await client.post(BASE, json=body, headers=as_admin)

    vendors = response.json()["data"]["vendors"]
    assert [(v["name"], v["is_primary"]) for v in vendors] == [("Bruno Dias", True), ("Ana Lima", False)]


async def test_create_refuses_a_duplicate_name_ignoring_accents_and_case(client, as_admin, make_supplier):
    """Inventory 52 · case 04."""
    await make_supplier(name="Açougue  Bom")

    response = await client.post(BASE, json={"name": "acougue bom"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "SUPPLIER_ALREADY_EXISTS"
    assert error(response)["field"] == "name"
    assert error(response)["message"] == "Já existe um fornecedor com este nome."


async def test_create_refuses_the_name_of_an_inactive_supplier(client, as_admin, make_supplier):
    """Inventory 52 · case 05."""
    await make_supplier(name="Laticínios Vale", is_active=False)

    response = await client.post(BASE, json={"name": "Laticinios Vale"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["message"] == (
        "Já existe um fornecedor inativo com este nome. Reative-o em vez de cadastrar outro."
    )


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"name": "A"}, "name"),
        ({"name": "A" * 121}, "name"),
        ({"name": "Fornecedor", "vendors": [{"name": "Ana Lima", "phone": "123"}]}, "vendors.0.phone"),
        (
            {
                "name": "Fornecedor",
                "vendors": [
                    {"name": "Ana Lima", "phone": "11912345678", "is_primary": True},
                    {"name": "Bruno Dias", "phone": "11974560011", "is_primary": True},
                ],
            },
            "vendors",
        ),
        (
            {"name": "Fornecedor", "vendors": [{"name": f"Vendedor {i}", "phone": "11912345678"} for i in range(11)]},
            "vendors",
        ),
        ({"name": "Fornecedor", "is_active": False}, "is_active"),
        ({"name": "Fornecedor", "company_id": "1b0e0f5e-6f0e-4d0a-9c7e-0a1b2c3d4e5f"}, "company_id"),
    ],
)
async def test_create_with_an_invalid_body_returns_422(client, as_admin, body, field):
    """Inventory 52 · case 06."""
    response = await client.post(BASE, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert field in [detail["field"] for detail in error(response)["details"]]


# --- read ----------------------------------------------------------------------------------------


async def test_get_returns_vendors_primary_first_then_by_name_with_digits_only_phone(
    client, as_admin, make_supplier, make_vendor
):
    """Inventory 52 · case 07."""
    supplier = await make_supplier(name="Distribuidora Alvorada", description="Secos")
    await make_vendor(supplier, name="Zélia Prado")
    await make_vendor(supplier, name="Mariana Souza", is_primary=True)
    await make_vendor(supplier, name="Ana Lima")

    data = await _get(client, as_admin, supplier.id)

    assert [v["name"] for v in data["vendors"]] == ["Mariana Souza", "Ana Lima", "Zélia Prado"]
    assert data["description"] == "Secos"

    created = await client.post(
        BASE,
        json={"name": "Outro", "vendors": [{"name": "Ana Lima", "phone": "+55 (11) 98765-4321"}]},
        headers=as_admin,
    )
    assert created.json()["data"]["vendors"][0]["phone"] == "11987654321"


# --- single save ---------------------------------------------------------------------------------


async def test_patch_with_null_description_clears_it_and_keeps_the_name(client, as_admin, make_supplier):
    """Inventory 52 · case 08."""
    supplier = await make_supplier(name="Distribuidora Alvorada", description="Secos")

    response = await _patch(client, as_admin, supplier.id, description=None)

    assert response.status_code == 200
    assert response.json()["data"]["description"] is None
    assert response.json()["data"]["name"] == "Distribuidora Alvorada"


async def test_patch_with_a_null_name_returns_422(client, as_admin, make_supplier):
    """Inventory 52 · case 09."""
    supplier = await make_supplier(name="Distribuidora Alvorada")

    response = await _patch(client, as_admin, supplier.id, name=None)

    assert response.status_code == 422
    assert "name" in [detail["field"] for detail in error(response)["details"]]


async def test_patch_deactivates_and_reactivates_and_the_same_value_changes_nothing(client, as_admin, make_supplier):
    """Inventory 52 · case 10."""
    supplier = await make_supplier(name="Distribuidora Alvorada")

    off = await _patch(client, as_admin, supplier.id, is_active=False)
    assert off.status_code == 200
    assert off.json()["data"]["is_active"] is False
    again = await _patch(client, as_admin, supplier.id, is_active=False)
    assert again.status_code == 200
    assert again.json()["data"]["updated_at"] == off.json()["data"]["updated_at"]

    on = await _patch(client, as_admin, supplier.id, is_active=True)
    assert on.status_code == 200
    assert on.json()["data"]["is_active"] is True


async def test_an_inactive_supplier_is_still_editable(client, as_admin, make_supplier):
    """Inventory 52 · case 11."""
    supplier = await make_supplier(name="Laticínios Vale", is_active=False)

    response = await _patch(
        client,
        as_admin,
        supplier.id,
        name="Laticínios do Vale",
        vendors=[{"name": "Ana Lima", "phone": "11912345678"}],
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["name"] == "Laticínios do Vale"
    assert data["is_active"] is False
    assert [v["name"] for v in data["vendors"]] == ["Ana Lima"]


async def test_the_cook_is_refused_on_every_route(client, as_cook, make_supplier):
    """Inventory 52 · case 12."""
    supplier = await make_supplier(name="Distribuidora Alvorada")
    moment = "2026-12-15T14:03:11.204Z"

    responses = [
        await client.get(BASE, headers=as_cook),
        await client.post(BASE, json={"name": "Novo"}, headers=as_cook),
        await client.get(f"{BASE}/{supplier.id}", headers=as_cook),
        await client.patch(f"{BASE}/{supplier.id}", json={"expected_updated_at": moment}, headers=as_cook),
    ]

    for response in responses:
        assert response.status_code == 403
        assert error(response)["code"] == "FORBIDDEN_ROLE"


# --- list ----------------------------------------------------------------------------------------


async def test_list_returns_everyone_by_name_with_the_primary_vendor_and_counts(
    client, as_admin, make_supplier, make_vendor
):
    """Inventory 52 · case 13."""
    second = await make_supplier(name="Zeta Bebidas")
    first = await make_supplier(name="Alvorada")
    await make_vendor(first, name="Ana Lima", is_primary=True)
    await make_vendor(first, name="Bruno Dias")
    await make_supplier(name="Mercado Central", is_active=False)

    response = await client.get(BASE, headers=as_admin)

    assert response.status_code == 200
    body = response.json()
    assert [row["name"] for row in body["data"]] == ["Alvorada", "Mercado Central", "Zeta Bebidas"]
    assert body["meta"]["total_items"] == 3
    row = body["data"][0]
    assert row["primary_vendor"]["name"] == "Ana Lima"
    assert (row["vendor_count"], row["item_count"]) == (2, 0)
    assert body["data"][2]["id"] == str(second.id)
    assert body["data"][2]["primary_vendor"] is None
    assert body["data"][2]["vendor_count"] == 0


async def test_list_search_finds_by_supplier_or_vendor_name_without_accents(
    client, as_admin, make_supplier, make_vendor
):
    """Inventory 52 · case 14."""
    alvorada = await make_supplier(name="Distribuidora Alvorada")
    await make_vendor(alvorada, name="Zélia Prado", is_primary=True)
    await make_supplier(name="Açougue Bom")

    by_supplier = await client.get(BASE, params={"search": "acougue"}, headers=as_admin)
    by_vendor = await client.get(BASE, params={"search": "zelia"}, headers=as_admin)
    blank = await client.get(BASE, params={"search": "   "}, headers=as_admin)
    by_phone = await client.get(BASE, params={"search": "11987654321"}, headers=as_admin)

    assert [row["name"] for row in by_supplier.json()["data"]] == ["Açougue Bom"]
    assert [row["name"] for row in by_vendor.json()["data"]] == ["Distribuidora Alvorada"]
    assert blank.json()["meta"]["total_items"] == 2
    assert by_phone.json()["data"] == []


async def test_list_filters_by_status(client, as_admin, make_supplier):
    """Inventory 52 · case 15."""
    await make_supplier(name="Ativo")
    await make_supplier(name="Inativo", is_active=False)

    active = await client.get(BASE, params={"status": "active"}, headers=as_admin)
    inactive = await client.get(BASE, params={"status": "inactive"}, headers=as_admin)
    other = await client.get(BASE, params={"status": "outro"}, headers=as_admin)

    assert [row["name"] for row in active.json()["data"]] == ["Ativo"]
    assert [row["name"] for row in inactive.json()["data"]] == ["Inativo"]
    assert other.status_code == 422


async def test_list_paginates(client, as_admin, make_supplier):
    """Inventory 52 · case 16."""
    await make_supplier(name="Alfa")
    await make_supplier(name="Beta")

    response = await client.get(BASE, params={"page": 2, "page_size": 1}, headers=as_admin)

    body = response.json()
    assert [row["name"] for row in body["data"]] == ["Beta"]
    assert body["meta"]["total_items"] == 2


async def test_another_company_supplier_is_invisible(
    client, as_admin, company_b, make_supplier
):
    """Inventory 52 · case 17."""
    foreign = await make_supplier(company_b, name="Fornecedor da B")
    moment = "2026-12-15T14:03:11.204Z"

    read = await client.get(f"{BASE}/{foreign.id}", headers=as_admin)
    patch = await client.patch(f"{BASE}/{foreign.id}", json={"expected_updated_at": moment}, headers=as_admin)
    listing = await client.get(BASE, headers=as_admin)

    assert read.status_code == patch.status_code == 404
    assert error(read)["code"] == error(patch)["code"] == "SUPPLIER_NOT_FOUND"
    assert listing.json()["data"] == []


# --- optimistic concurrency and all-or-nothing -------------------------------------------------------


async def test_patch_with_a_stale_expected_updated_at_returns_409_and_writes_nothing(
    client, as_admin, make_supplier
):
    """Inventory 52 · case 33."""
    supplier = await make_supplier(name="Distribuidora Alvorada")

    response = await _patch(client, as_admin, supplier.id, name="Outro Nome", expected_updated_at="2020-01-01T00:00:00Z")

    assert response.status_code == 409
    assert error(response)["code"] == "SUPPLIER_CHANGED"
    assert (await _get(client, as_admin, supplier.id))["name"] == "Distribuidora Alvorada"


async def test_patch_requires_expected_updated_at_and_refuses_null_flags_and_lists(client, as_admin, make_supplier):
    """Inventory 52 · case 34."""
    supplier = await make_supplier(name="Distribuidora Alvorada")
    moment = (await _get(client, as_admin, supplier.id))["updated_at"]

    missing = await client.patch(f"{BASE}/{supplier.id}", json={"name": "Novo Nome"}, headers=as_admin)
    null_flag = await _patch(client, as_admin, supplier.id, is_active=None, expected_updated_at=moment)
    null_vendors = await _patch(client, as_admin, supplier.id, vendors=None, expected_updated_at=moment)

    for response in (missing, null_flag, null_vendors):
        assert response.status_code == 422
        assert error(response)["code"] == "VALIDATION_ERROR"


async def test_patch_without_effective_change_writes_nothing(client, as_admin, make_supplier, make_vendor):
    """Inventory 52 · case 35."""
    supplier = await make_supplier(name="Distribuidora Alvorada", description="Secos")
    await make_vendor(supplier, name="Ana Lima", is_primary=True)
    before = await _get(client, as_admin, supplier.id)

    only_token = await _patch(client, as_admin, supplier.id)
    same_everything = await _patch(
        client,
        as_admin,
        supplier.id,
        name="Distribuidora Alvorada",
        description="Secos",
        is_active=True,
        vendors=[{"id": before["vendors"][0]["id"], "name": "Ana Lima", "phone": "11987654321", "is_primary": True}],
    )

    assert only_token.status_code == same_everything.status_code == 200
    assert only_token.json()["data"]["updated_at"] == before["updated_at"]
    assert same_everything.json()["data"]["updated_at"] == before["updated_at"]


async def test_patch_that_changes_only_vendors_moves_updated_at(client, as_admin, make_supplier):
    """Inventory 52 · case 36."""
    supplier = await make_supplier(name="Distribuidora Alvorada")
    before = await _get(client, as_admin, supplier.id)

    response = await _patch(
        client, as_admin, supplier.id, vendors=[{"name": "Ana Lima", "phone": "11912345678"}]
    )

    assert response.status_code == 200
    assert response.json()["data"]["updated_at"] != before["updated_at"]
    assert (await _get(client, as_admin, supplier.id))["updated_at"] == response.json()["data"]["updated_at"]


async def test_patch_is_all_or_nothing(client, as_admin, make_supplier, make_vendor):
    """Inventory 52 · case 37."""
    supplier = await make_supplier(name="Distribuidora Alvorada")
    other = await make_supplier(name="Outro Fornecedor")
    foreign_vendor = await make_vendor(other, name="Bruno Dias", is_primary=True)

    response = await _patch(
        client,
        as_admin,
        supplier.id,
        name="Nome Novo",
        vendors=[{"id": str(foreign_vendor.id), "name": "Bruno Dias", "phone": "11912345678"}],
    )

    assert response.status_code == 404
    assert error(response)["code"] == "VENDOR_NOT_FOUND"
    assert (await _get(client, as_admin, supplier.id))["name"] == "Distribuidora Alvorada"
