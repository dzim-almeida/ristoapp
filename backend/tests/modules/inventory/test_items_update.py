"""Edition, valuation method and status of an item (Inventory 04 §4.2 to §4.4)."""

import uuid
from decimal import Decimal

import pytest

from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"


def _item_rows(rows, action: str = "update"):
    return [row for row in rows if row.entity_type == "item" and row.action == action]


async def test_update_requires_a_writer_role_and_a_token(client, as_cook, created_item):
    """Inventory 04 · case 01."""
    url = f"{URL}/{created_item['id']}"

    cook = await client.patch(url, json={"name": "Outro"}, headers=as_cook)
    anonymous = await client.patch(url, json={"name": "Outro"})

    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert anonymous.status_code == 401


async def test_stockist_updates_registration_data(
    client, as_stockist, created_item, make_category, company_a, audit_rows, group_a, link_group_category
):
    """Inventory 04 · case 02."""
    meats = await make_category(name="Conservas")
    await link_group_category(group_a, meats)  # the category must be in the item's group (Inventory 47)
    body = {"name": "Milho verde", "sku": "MLH-1", "description": "Lata grande.", "category_id": str(meats.id)}

    response = await client.patch(f"{URL}/{created_item['id']}", json=body, headers=as_stockist)

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["name"], data["sku"], data["description"], data["category"]["id"]) == (
        "Milho verde",
        "MLH-1",
        "Lata grande.",
        str(meats.id),
    )
    [row] = _item_rows(await audit_rows(company_a))
    assert set(row.changes) == {"name", "sku", "description", "category_id"}
    assert row.changes["category_id"] == {"from": created_item["category"]["id"], "to": str(meats.id)}
    assert (row.actor_name, row.entity_name) == ("Estoquista A", "Milho verde")


async def test_update_display_unit_within_the_same_quantity(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 03."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"unit": "g"}, headers=as_admin)

    data = response.json()["data"]
    assert (data["unit"], data["base_unit"], data["min_stock"], data["stock"]) == ("g", "g", "5000.000", "12000.000")
    [row] = _item_rows(await audit_rows(company_a))
    assert row.changes == {"unit": {"from": "kg", "to": "g"}}


async def test_update_unit_of_another_quantity_is_refused(client, as_admin, created_item):
    """Inventory 04 · case 04."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"unit": "un"}, headers=as_admin)

    assert response.status_code == 422
    assert error(response) | {"details": []} == {
        "code": "UNIT_NOT_ALLOWED",
        "message": "Para mudar de grandeza, use a troca de unidade base.",
        "field": "unit",
        "details": [],
    }


@pytest.mark.parametrize("body", [{"min_stock": "2"}, {"min_stock": "2", "max_stock": "2"}, {}])
async def test_update_validates_the_body(client, as_admin, created_item, body):
    """Inventory 04 · cases 05, 06 and 08."""
    response = await client.patch(f"{URL}/{created_item['id']}", json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_update_range_is_read_in_the_unit_sent(client, as_admin, created_item, db_session):
    """Inventory 04 · case 07."""
    body = {"unit": "g", "min_stock": "2000", "max_stock": "20000"}

    response = await client.patch(f"{URL}/{created_item['id']}", json=body, headers=as_admin)

    data = response.json()["data"]
    assert (data["min_stock"], data["max_stock"]) == ("2000.000", "20000.000")


async def test_update_null_clears_sku_and_description(client, as_admin, created_item):
    """Inventory 04 · case 09."""
    response = await client.patch(
        f"{URL}/{created_item['id']}", json={"sku": None, "description": None}, headers=as_admin
    )

    data = response.json()["data"]
    assert (data["sku"], data["description"]) == (None, None)


@pytest.mark.parametrize("body", [{"name": None}, {"group_id": None}])
async def test_update_refuses_null_name_or_group(client, as_admin, created_item, body):
    """Inventory 04 · case 10; Inventory 47 · case 14 (a null category clears it, case 13)."""
    response = await client.patch(f"{URL}/{created_item['id']}", json=body, headers=as_admin)

    assert response.status_code == 422


async def test_update_to_the_name_or_sku_of_another_item(client, as_admin, created_item, make_item):
    """Inventory 04 · case 11."""
    await make_item(name="Ervilha", sku="ERV-1")
    url = f"{URL}/{created_item['id']}"

    by_name = await client.patch(url, json={"name": "ervilha"}, headers=as_admin)
    by_sku = await client.patch(url, json={"sku": "erv-1"}, headers=as_admin)

    assert (by_name.status_code, error(by_name)["code"]) == (409, "ITEM_ALREADY_EXISTS")
    assert (by_sku.status_code, error(by_sku)["code"]) == (409, "SKU_ALREADY_EXISTS")


async def test_update_to_another_spelling_of_the_own_name(client, as_admin, created_item):
    """Inventory 04 · case 12."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"name": "milho EM conserva"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "milho EM conserva"


async def test_update_category_rules_for_inactive_categories(client, as_admin, created_item, make_category, db_session, category_a):
    """Inventory 04 · case 13."""
    inactive = await make_category(name="Antiga", is_active=False)
    url = f"{URL}/{created_item['id']}"

    to_inactive = await client.patch(url, json={"category_id": str(inactive.id)}, headers=as_admin)
    category_a.is_active = False
    await db_session.flush()
    keep_current = await client.patch(
        url, json={"category_id": str(category_a.id), "name": "Milho"}, headers=as_admin
    )

    assert (to_inactive.status_code, error(to_inactive)["code"]) == (422, "CATEGORY_INACTIVE")
    assert keep_current.status_code == 200


async def test_update_category_of_another_company(client, as_admin, created_item, make_category, company_b):
    """Inventory 04 · case 14."""
    category_b = await make_category(company_b, name="Secos")

    response = await client.patch(
        f"{URL}/{created_item['id']}", json={"category_id": str(category_b.id)}, headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (404, "CATEGORY_NOT_FOUND")


async def test_update_with_the_current_values_does_not_audit(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 15."""
    before = len(await audit_rows(company_a))
    body = {"name": "Milho em conserva", "unit": "kg", "min_stock": "5", "max_stock": "30", "sku": "PRD-00124"}

    response = await client.patch(f"{URL}/{created_item['id']}", json=body, headers=as_admin)

    assert response.status_code == 200
    assert len(await audit_rows(company_a)) == before


async def test_inactive_item_can_be_edited(client, as_admin, make_item):
    """Inventory 04 · case 16."""
    item = await make_item(is_active=False)

    response = await client.patch(f"{URL}/{item.id}", json={"name": "Outro nome"}, headers=as_admin)

    assert response.status_code == 200


async def test_update_item_of_another_company_or_unknown(client, as_admin, make_item, make_category, company_b):
    """Inventory 04 · case 17."""
    category_b = await make_category(company_b, name="Secos")
    item_b = await make_item(company_b, category_b)

    for item_id in (item_b.id, uuid.uuid4()):
        response = await client.patch(f"{URL}/{item_id}", json={"name": "Outro"}, headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")


# --- valuation method (removed, ADR-001) -----------------------------------------------------


async def test_the_valuation_method_route_is_gone(client, as_admin, created_item):
    """Inventory 09 · case 06."""
    response = await client.patch(
        f"{URL}/{created_item['id']}/valuation-method", json={"valuation_method": "last_purchase"}, headers=as_admin
    )

    assert response.status_code == 404


# --- status ----------------------------------------------------------------------------------


async def test_deactivate_and_reactivate(client, as_stockist, created_item, company_a, audit_rows):
    """Inventory 04 · case 20."""
    url = f"{URL}/{created_item['id']}/status"

    off = await client.patch(url, json={"is_active": False}, headers=as_stockist)
    on = await client.patch(url, json={"is_active": True}, headers=as_stockist)

    assert (off.json()["data"]["is_active"], on.json()["data"]["is_active"]) == (False, True)
    assert on.json()["data"]["stock"] == "12.000"
    actions = sorted(row.action for row in await audit_rows(company_a) if row.entity_type == "item")
    assert actions == ["create", "deactivate", "reactivate"]


async def test_status_without_change_or_with_text(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 04 · case 21."""
    url = f"{URL}/{created_item['id']}/status"
    before = len(await audit_rows(company_a))

    same = await client.patch(url, json={"is_active": True}, headers=as_admin)
    text = await client.patch(url, json={"is_active": "false"}, headers=as_admin)

    assert same.status_code == 200
    assert len(await audit_rows(company_a)) == before
    assert text.status_code == 422


async def test_is_newly_created(client, as_admin, created_item, make_item, add_movement):
    """Inventory 04 · case 22."""
    empty = await make_item(name="Sem saldo")
    bought = await make_item(name="Comprado")
    await add_movement(bought)
    await add_movement(bought, movement_type="purchase", total_value=Decimal("10.00"), unit_cost=Decimal("0.01"))

    flags = [
        (await client.get(f"{URL}/{item_id}", headers=as_admin)).json()["data"]["is_newly_created"]
        for item_id in (created_item["id"], empty.id, bought.id)
    ]

    assert flags == [True, True, False]


# --- default correction factor (Inventory 11) -------------------------------------------------


async def test_update_changes_and_audits_the_correction_factor(client, as_admin, created_item, company_a, audit_rows):
    """Inventory 11 · case 05."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"correction_factor": "1.20"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["correction_factor"] == "1.20"
    [row] = _item_rows(await audit_rows(company_a))
    assert row.changes == {"correction_factor": {"from": "1.00", "to": "1.20"}}


async def test_update_refuses_a_null_correction_factor(client, as_admin, created_item):
    """Inventory 11 · case 06."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"correction_factor": None}, headers=as_admin)

    assert response.status_code == 422
    [detail] = error(response)["details"]
    assert (detail["field"], detail["message"]) == ("correction_factor", "Este campo não pode ficar vazio.")


async def test_update_with_the_same_correction_factor_does_not_audit(
    client, as_admin, created_item, company_a, audit_rows
):
    """Inventory 11 · case 07."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"correction_factor": "1.00"}, headers=as_admin)

    assert response.status_code == 200
    assert _item_rows(await audit_rows(company_a)) == []
