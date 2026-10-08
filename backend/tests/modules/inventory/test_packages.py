"""Package routes of an item (Inventory 04 §4.7 and §6.6)."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.inventory.database import repository
from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import error, package_id

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"


def _packages_url(item_id) -> str:
    return f"{URL}/{item_id}/packages"


def _package(data: dict, name: str) -> dict:
    return next(package for package in data["packages"] if package["name"] == name)


async def test_create_package(client, as_stockist, created_item, company_a, audit_rows):
    """Inventory 04 · case 42."""
    body = {"name": "Fardo", "factor": {"quantity": "6", "unit": "kg"}}

    response = await client.post(_packages_url(created_item["id"]), json=body, headers=as_stockist)

    assert response.status_code == 201
    package = _package(response.json()["data"], "Fardo")
    assert (package["factor"], package["factor_display"], package["in_use"]) == ("6000.0000", "6.000", False)
    [row] = [row for row in await audit_rows(company_a) if row.entity_name == "Fardo"]
    assert (row.entity_type, row.action, str(row.item_id)) == ("package", "create", created_item["id"])


async def test_create_package_validations(client, as_admin, created_item, db_session):
    """Inventory 04 · case 43 (the existing name is inactive)."""
    url = _packages_url(created_item["id"])
    await client.patch(f"{url}/{package_id(created_item, 'Lata')}/status", json={"is_active": False}, headers=as_admin)

    wrong_unit = await client.post(url, json={"name": "Saco", "factor": {"quantity": "1", "unit": "un"}}, headers=as_admin)
    duplicated = await client.post(url, json={"name": "LATA", "factor": {"quantity": "1", "unit": "kg"}}, headers=as_admin)

    assert (wrong_unit.status_code, error(wrong_unit)["code"], error(wrong_unit)["field"]) == (
        422,
        "UNIT_NOT_ALLOWED",
        "factor.unit",
    )
    assert (duplicated.status_code, error(duplicated)["code"], error(duplicated)["field"]) == (
        409,
        "PACKAGE_ALREADY_EXISTS",
        "name",
    )


async def test_package_limit(client, as_admin, created_item):
    """Inventory 04 · case 44: the item already has 2 packages."""
    url = _packages_url(created_item["id"])
    for index in range(18):
        response = await client.post(
            url, json={"name": f"Pacote {index}", "factor": {"quantity": "1", "unit": "kg"}}, headers=as_admin
        )
        assert response.status_code == 201

    response = await client.post(url, json={"name": "Excedente", "factor": {"quantity": "1", "unit": "kg"}}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "PACKAGE_LIMIT_REACHED")
    assert error(response)["message"] == "Limite de 20 embalagens por insumo atingido."


async def test_update_factor_applies_to_future_entries_only(client, as_admin, created_item, db_session):
    """Inventory 04 · case 45."""
    lata = package_id(created_item, "Lata")

    response = await client.patch(
        f"{_packages_url(created_item['id'])}/{lata}", json={"factor": {"quantity": "1.25", "unit": "kg"}}, headers=as_admin
    )

    data = response.json()["data"]
    assert _package(data, "Lata")["factor"] == "1250.0000"
    assert data["stock"] == "12.000"
    movement = await db_session.scalar(select(StockMovement).where(StockMovement.package_id == uuid.UUID(lata)))
    assert str(movement.applied_factor) == "1200.0000"


async def test_update_package_without_fields_or_without_change(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 46."""
    url = f"{_packages_url(created_item['id'])}/{package_id(created_item, 'Lata')}"
    before = len(await audit_rows(company_a))

    empty = await client.patch(url, json={}, headers=as_admin)
    same = await client.patch(url, json={"name": "Lata", "factor": {"quantity": "1.2", "unit": "kg"}}, headers=as_admin)

    assert empty.status_code == 422
    assert same.status_code == 200
    assert len(await audit_rows(company_a)) == before


async def test_deactivate_package(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 47."""
    url = f"{_packages_url(created_item['id'])}/{package_id(created_item, 'Lata')}/status"

    response = await client.patch(url, json={"is_active": False}, headers=as_admin)

    assert _package(response.json()["data"], "Lata")["is_active"] is False
    [row] = [row for row in await audit_rows(company_a) if row.action == "deactivate"]
    assert (row.entity_type, row.entity_name, row.changes) == (
        "package",
        "Lata",
        {"is_active": {"from": True, "to": False}},
    )


async def test_delete_unused_package(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 48."""
    caixa = package_id(created_item, "Caixa")

    response = await client.delete(f"{_packages_url(created_item['id'])}/{caixa}", headers=as_admin)

    assert response.status_code == 204
    [row] = [row for row in await audit_rows(company_a) if row.action == "delete"]
    assert (str(row.entity_id), row.entity_name, str(row.item_id)) == (caixa, "Caixa", created_item["id"])
    assert row.changes == {
        "factor": {"from": "14400.0000", "to": None},
        "is_active": {"from": True, "to": None},
        "item_id": {"from": created_item["id"], "to": None},
        "name": {"from": "Caixa", "to": None},
    }
    read = (await client.get(f"{URL}/{created_item['id']}", headers=as_admin)).json()["data"]
    assert [package["name"] for package in read["packages"]] == ["Lata"]


async def test_delete_used_package_is_refused(client, as_admin, created_item):
    """Inventory 04 · case 49."""
    response = await client.delete(
        f"{_packages_url(created_item['id'])}/{package_id(created_item, 'Lata')}", headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (409, "PACKAGE_IN_USE")
    assert error(response)["message"] == "Esta embalagem já foi usada em lançamentos. Inative-a."


async def test_delete_used_package_race_falls_on_the_foreign_key(
    client, as_admin, created_item, company_a, audit_rows, monkeypatch
):
    """Inventory 04 · case 50."""
    before = len(await audit_rows(company_a))

    async def never_used(*_args, **_kwargs):
        return set()

    monkeypatch.setattr(repository, "packages_in_use", never_used)

    response = await client.delete(
        f"{_packages_url(created_item['id'])}/{package_id(created_item, 'Lata')}", headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (409, "PACKAGE_IN_USE")
    assert len(await audit_rows(company_a)) == before


async def test_package_of_another_item_or_company(
    client, as_admin, created_item, make_item, make_package, make_category, company_b
):
    """Inventory 04 · case 51."""
    other_item = await make_item(name="Ervilha")
    other_package = await make_package(other_item, name="Saco")
    category_b = await make_category(company_b, name="Secos")
    package_b = await make_package(await make_item(company_b, category_b), name="Saco")

    for target in (other_package.id, package_b.id):
        url = f"{_packages_url(created_item['id'])}/{target}"
        for call in (
            client.patch(url, json={"name": "X"}, headers=as_admin),
            client.patch(f"{url}/status", json={"is_active": False}, headers=as_admin),
            client.delete(url, headers=as_admin),
        ):
            response = await call
            assert (response.status_code, error(response)["code"]) == (404, "PACKAGE_NOT_FOUND")


async def test_cook_cannot_touch_packages(client, as_cook, created_item):
    """Inventory 04 · case 52."""
    url = _packages_url(created_item["id"])
    lata = f"{url}/{package_id(created_item, 'Lata')}"
    calls = (
        client.post(url, json={"name": "Fardo", "factor": {"quantity": "6", "unit": "kg"}}, headers=as_cook),
        client.patch(lata, json={"name": "X"}, headers=as_cook),
        client.patch(f"{lata}/status", json={"is_active": False}, headers=as_cook),
        client.delete(lata, headers=as_cook),
    )

    for call in calls:
        assert (await call).status_code == 403


async def test_packages_of_an_inactive_item(client, as_admin, make_item):
    """Inventory 04 · case 53."""
    item = await make_item(is_active=False)

    response = await client.post(
        _packages_url(item.id), json={"name": "Fardo", "factor": {"quantity": "6", "unit": "kg"}}, headers=as_admin
    )

    assert response.status_code == 201
