"""Resale items in the item routes (Inventory 24 §10, cases 01 to 13 and 20)."""

import uuid
from decimal import Decimal

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import SemiPreparedRequest, Unit, create_semi_prepared
from tests.modules.inventory.conftest import ITEMS_URL, error
from tests.modules.operational.conftest import API as DEVICE_API
from tests.modules.operational.conftest import device_cookie, make_device  # noqa: F401

pytestmark = pytest.mark.anyio


def _item_audits(rows, item_id, action: str) -> list:
    return [row for row in rows if row.entity_type == "item" and row.entity_id == item_id and row.action == action]


async def _patch(client, item_id, body: dict, headers):
    return await client.patch(f"{ITEMS_URL}/{item_id}", json=body, headers=headers)


async def test_create_without_the_flag_is_not_resale(created_item):
    """Case 01."""
    assert created_item["is_resale"] is False


async def test_create_with_the_flag_marks_and_audits_it(client, as_admin, item_payload, company_a, audit_rows):
    """Case 02."""
    response = await client.post(ITEMS_URL, json=item_payload(is_resale=True), headers=as_admin)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["is_resale"] is True
    [row] = _item_audits(await audit_rows(company_a), uuid.UUID(data["id"]), "create")
    assert row.changes["is_resale"] == {"from": None, "to": True}


async def test_update_marks_and_unmarks_with_history(client, as_admin, created_item, company_a, audit_rows):
    """Case 03."""
    marked = await _patch(client, created_item["id"], {"is_resale": True}, as_admin)
    unmarked = await _patch(client, created_item["id"], {"is_resale": False}, as_admin)

    assert (marked.status_code, marked.json()["data"]["is_resale"]) == (200, True)
    assert (unmarked.status_code, unmarked.json()["data"]["is_resale"]) == (200, False)
    rows = _item_audits(await audit_rows(company_a), uuid.UUID(created_item["id"]), "update")
    assert sorted((row.changes["is_resale"]["from"], row.changes["is_resale"]["to"]) for row in rows) == [
        (False, True),
        (True, False),
    ]


async def test_update_with_the_same_value_writes_no_history(client, as_admin, created_item, company_a, audit_rows):
    """Case 04."""
    response = await _patch(client, created_item["id"], {"is_resale": False}, as_admin)

    assert response.status_code == 200
    assert _item_audits(await audit_rows(company_a), uuid.UUID(created_item["id"]), "update") == []


async def test_update_refuses_a_null_flag(client, as_admin, created_item):
    """Case 05."""
    response = await _patch(client, created_item["id"], {"is_resale": None}, as_admin)

    assert response.status_code == 422
    [detail] = error(response)["details"]
    assert (detail["field"], detail["message"]) == ("is_resale", "Este campo não pode ficar vazio.")


async def test_a_semi_prepared_item_is_never_resale(client, as_admin, make_item):
    """Case 06."""
    molho = await make_item(name="Molho", kind="semi_prepared")

    refused = await _patch(client, molho.id, {"is_resale": True}, as_admin)
    same = await _patch(client, molho.id, {"is_resale": False}, as_admin)

    assert refused.status_code == 422
    body = error(refused)
    assert (body["code"], body["field"], body["message"]) == (
        "RESALE_NOT_ALLOWED",
        "is_resale",
        "Só insumos comprados podem ser itens de revenda.",
    )
    assert (same.status_code, same.json()["data"]["is_resale"]) == (200, False)


async def test_the_stockist_edits_the_flag_and_the_cook_cannot(client, as_stockist, as_cook, created_item):
    """Case 07."""
    stockist = await _patch(client, created_item["id"], {"is_resale": True}, as_stockist)
    cook = await _patch(client, created_item["id"], {"is_resale": False}, as_cook)

    assert stockist.status_code == 200
    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")


@pytest.fixture
async def drinks(make_item):
    marked = await make_item(name="Refrigerante lata", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(60), is_resale=True)
    plain = await make_item(name="Farinha")
    return {"marked": marked, "plain": plain}


async def _names(client, headers, **params) -> list[str]:
    response = await client.get(ITEMS_URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return sorted(row["name"] for row in response.json()["data"])


async def test_the_list_filters_by_the_flag(client, as_admin, drinks):
    """Case 08."""
    assert await _names(client, as_admin, is_resale="true") == ["Refrigerante lata"]
    assert await _names(client, as_admin, is_resale="false") == ["Farinha"]
    assert await _names(client, as_admin) == ["Farinha", "Refrigerante lata"]


async def test_list_and_detail_show_the_flag(client, as_admin, drinks):
    """Case 09."""
    rows = (await client.get(ITEMS_URL, headers=as_admin)).json()["data"]
    detail = (await client.get(f"{ITEMS_URL}/{drinks['marked'].id}", headers=as_admin)).json()["data"]

    assert {row["name"]: row["is_resale"] for row in rows} == {"Farinha": False, "Refrigerante lata": True}
    assert detail["is_resale"] is True


async def test_another_company_is_isolated(client, as_admin, make_item, company_b, drinks):
    """Case 10."""
    other = await make_item(company_b, name="Cerveja B", is_resale=True)

    response = await _patch(client, other.id, {"is_resale": False}, as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")
    assert "Cerveja B" not in await _names(client, as_admin, is_resale="true")


async def test_the_delete_snapshot_keeps_the_flag(client, as_admin, item_payload, company_a, audit_rows):
    """Case 11."""
    created = (await client.post(ITEMS_URL, json=item_payload(is_resale=True), headers=as_admin)).json()["data"]

    response = await client.delete(f"{ITEMS_URL}/{created['id']}", headers=as_admin)

    assert response.status_code in (200, 204), response.text
    [row] = _item_audits(await audit_rows(company_a), uuid.UUID(created["id"]), "delete")
    assert row.changes["is_resale"] == {"from": True, "to": None}


async def test_the_device_reads_the_flag_and_filters_by_it(client, make_device, drinks):
    """Case 12 (D5): the operational route reuses the query and the output."""
    _, token = await make_device()

    response = await client.get(f"{DEVICE_API}/inventory/items", params={"is_resale": "true"}, headers=device_cookie(token))

    assert response.status_code == 200, response.text
    assert [(row["name"], row["is_resale"]) for row in response.json()["data"]] == [("Refrigerante lata", True)]


async def test_a_semi_prepared_item_from_a_recipe_is_not_resale(db_session, admin_a, company_a, category_a):
    """Case 13."""
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")

    info = await create_semi_prepared(
        db_session,
        ctx,
        SemiPreparedRequest(
            name="Molho base", unit=Unit.KG, min_stock=Decimal(1), max_stock=Decimal(5), initial_quantity=Decimal(0), unit_cost=None,
            category_name="Bases",
        ),
    )

    assert info.is_resale is False


async def test_the_list_filters_by_base_unit(client, as_admin, make_item):
    """Case 20 (revision 2)."""
    await make_item(name="Farinha")
    await make_item(name="Leite", base_unit="ml", unit="l")
    await make_item(name="Refrigerante lata", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(60))

    assert await _names(client, as_admin, base_unit="un") == ["Refrigerante lata"]
    refused = await client.get(ITEMS_URL, params={"base_unit": "kg"}, headers=as_admin)
    assert refused.status_code == 422
