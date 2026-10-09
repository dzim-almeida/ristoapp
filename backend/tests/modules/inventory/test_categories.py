"""Category routes of the inventory module (Inventory 01 §4)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryCategory
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/categories"
SUGGESTED = ["Laticínios", "Carnes", "Hortifrúti", "Secos", "Bebidas", "Descartáveis"]


async def _count_categories(db_session, company) -> int:
    return await db_session.scalar(
        select(func.count()).select_from(InventoryCategory).where(InventoryCategory.company_id == company.id)
    )


# --- access ----------------------------------------------------------------------------------


async def test_list_without_token_returns_401(client):
    """Inventory 01 · case 14."""
    response = await client.get(BASE)

    assert response.status_code == 401
    assert error(response)["code"] == "ACCESS_TOKEN_INVALID"


@pytest.mark.parametrize("role", ["admin", "stockist", "cook"])
async def test_reads_are_allowed_for_every_role(client, headers_of, role):
    """Inventory 01 · case 15."""
    headers = headers_of[role]

    assert (await client.get(BASE, headers=headers)).status_code == 200
    assert (await client.get(f"{BASE}/options", headers=headers)).status_code == 200


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_writes_are_refused_for_stockist_and_cook(
    client, headers_of, db_session, company_a, make_category, audit_rows, role
):
    """Inventory 01 · case 16."""
    headers = headers_of[role]
    category = await make_category(name="Carnes")
    calls = [
        client.post(BASE, json={"name": "Congelados"}, headers=headers),
        client.post(f"{BASE}/suggested", headers=headers),
        client.patch(f"{BASE}/{category.id}", json={"name": "Outra"}, headers=headers),
        client.patch(f"{BASE}/{category.id}/status", json={"is_active": False}, headers=headers),
        client.delete(f"{BASE}/{category.id}", headers=headers),
    ]

    for call in calls:
        response = await call
        assert response.status_code == 403
        assert error(response)["code"] == "FORBIDDEN_ROLE"
    assert await _count_categories(db_session, company_a) == 1
    await db_session.refresh(category)
    assert (category.name, category.is_active) == ("Carnes", True)
    assert await audit_rows(company_a) == []


# --- GET /categories -------------------------------------------------------------------------


async def test_list_returns_only_the_company_categories(client, as_admin, company_b, make_category):
    """Inventory 01 · case 17."""
    await make_category(name="Carnes")
    await make_category(company_b, name="Bebidas")

    response = await client.get(BASE, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == ["Carnes"]


async def test_list_item_exposes_only_the_public_fields(client, as_admin, make_category):
    """Inventory 01 · case 18 (revised by Inventory 02: item_count)."""
    await make_category(name="Carnes")

    item = (await client.get(BASE, headers=as_admin)).json()["data"][0]

    assert set(item) == {"id", "name", "is_active", "item_count", "created_at", "updated_at"}


async def test_list_orders_active_first_then_by_name(client, as_admin, make_category):
    """Inventory 01 · case 19."""
    await make_category(name="Secos", is_active=False)
    await make_category(name="Carnes")
    await make_category(name="Bebidas")

    response = await client.get(BASE, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == ["Bebidas", "Carnes", "Secos"]


async def test_search_ignores_accents(client, as_admin, make_category):
    """Inventory 01 · case 20."""
    await make_category(name="Laticínios")
    await make_category(name="Carnes")

    response = await client.get(BASE, params={"search": "laticinios"}, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == ["Laticínios"]


@pytest.mark.parametrize("term", ["%", "_"])
async def test_search_treats_like_wildcards_as_literals(client, as_admin, make_category, term):
    """Inventory 01 · case 21."""
    await make_category(name="Secos")
    await make_category(name="100%_Natural")

    response = await client.get(BASE, params={"search": term}, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == ["100%_Natural"]


async def test_blank_search_is_the_same_as_no_search(client, as_admin, make_category):
    """Inventory 01 · case 22."""
    await make_category(name="Secos")
    await make_category(name="Carnes")

    blank = await client.get(BASE, params={"search": "   "}, headers=as_admin)
    none = await client.get(BASE, headers=as_admin)

    assert blank.status_code == 200
    assert blank.json() == none.json()


async def test_status_filter_returns_only_inactive(client, as_admin, make_category):
    """Inventory 01 · case 23."""
    await make_category(name="Secos", is_active=False)
    await make_category(name="Carnes")

    response = await client.get(BASE, params={"status": "inactive"}, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == ["Secos"]


async def test_list_is_paginated(client, as_admin, make_category):
    """Inventory 01 · case 24."""
    for name in ["A1", "A2", "A3", "A4", "A5"]:
        await make_category(name=name)

    response = await client.get(BASE, params={"page_size": 2}, headers=as_admin)

    body = response.json()
    assert len(body["data"]) == 2
    assert body["meta"]["total_items"] == 5
    assert body["meta"]["total_pages"] == 3


@pytest.mark.parametrize("params", [{"status": "deleted"}, {"company_id": str(uuid.uuid4())}])
async def test_list_refuses_invalid_or_unknown_params(client, as_admin, params):
    """Inventory 01 · case 25."""
    response = await client.get(BASE, params=params, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


# --- GET /categories/options -----------------------------------------------------------------


async def test_options_return_only_active_categories_of_the_company(
    client, as_admin, company_b, make_category
):
    """Inventory 01 · case 26."""
    await make_category(name="Secos")
    await make_category(name="Bebidas")
    await make_category(name="Carnes", is_active=False)
    await make_category(company_b, name="Doces")

    response = await client.get(f"{BASE}/options", headers=as_admin)

    data = response.json()["data"]
    assert [item["name"] for item in data] == ["Bebidas", "Secos"]
    assert all(set(item) == {"id", "name"} for item in data)


# --- POST /categories ------------------------------------------------------------------------


async def test_create_cleans_the_name_and_stores_company_and_author(
    client, as_admin, db_session, company_a, admin_a
):
    """Inventory 01 · case 27."""
    response = await client.post(BASE, json={"name": "  Congelados  "}, headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["name"], data["is_active"]) == ("Congelados", True)
    row = await db_session.get(InventoryCategory, uuid.UUID(data["id"]))
    assert row.normalized_name == "congelados"
    assert (row.company_id, row.created_by) == (company_a.id, admin_a[0].id)


@pytest.mark.parametrize(
    "body",
    [{"name": ""}, {"name": "   "}, {"name": "x" * 81}, {"name": "Congelados", "company_id": str(uuid.uuid4())}],
)
async def test_create_refuses_invalid_bodies(client, as_admin, body):
    """Inventory 01 · case 28."""
    response = await client.post(BASE, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_create_duplicate_of_active_category_returns_409(client, as_admin, make_category):
    """Inventory 01 · case 29."""
    await make_category(name="Laticínios")

    response = await client.post(BASE, json={"name": "LATICINIOS"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response) | {"details": []} == {
        "code": "CATEGORY_ALREADY_EXISTS",
        "message": "Já existe uma categoria com este nome.",
        "field": "name",
        "details": [],
    }


async def test_create_duplicate_of_inactive_category_says_to_reactivate(client, as_admin, make_category):
    """Inventory 01 · case 30."""
    await make_category(name="laticinios", is_active=False)

    response = await client.post(BASE, json={"name": "Laticínios"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_ALREADY_EXISTS"
    assert error(response)["message"] == (
        "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias."
    )


async def test_create_same_name_of_another_company_is_allowed(client, as_admin, company_b, make_category):
    """Inventory 01 · case 31."""
    await make_category(company_b, name="Laticínios")

    response = await client.post(BASE, json={"name": "Laticínios"}, headers=as_admin)

    assert response.status_code == 201


async def test_create_refuses_beyond_the_limit(client, as_admin, make_category):
    """Inventory 01 · case 32."""
    for index in range(200):
        await make_category(name=f"Categoria {index}")

    response = await client.post(BASE, json={"name": "Congelados"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_LIMIT_REACHED"


async def test_create_race_falls_on_the_constraint(
    client, as_admin, company_a, make_category, audit_rows, monkeypatch
):
    """Inventory 01 · case 33."""
    await make_category(name="Carnes")

    async def not_found(*_args, **_kwargs):
        return None

    monkeypatch.setattr(repository, "find_category_by_normalized_name", not_found)

    response = await client.post(BASE, json={"name": "carnes"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_ALREADY_EXISTS"
    assert await audit_rows(company_a) == []


# --- POST /categories/suggested --------------------------------------------------------------


async def test_suggested_creates_the_six_in_order(client, as_admin, company_a, admin_a, audit_rows):
    """Inventory 01 · case 34."""
    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["name"] for item in data["created"]] == SUGGESTED
    assert data["skipped"] == []
    rows = await audit_rows(company_a)
    assert len(rows) == 6
    assert {row.action for row in rows} == {"create"}
    assert {row.entity_name for row in rows} == set(SUGGESTED)
    assert {row.item_id for row in rows} == {None}
    assert {row.created_by for row in rows} == {admin_a[0].id}


async def test_suggested_skips_the_existing_ones(client, as_admin, make_category):
    """Inventory 01 · case 35."""
    await make_category(name="laticinios", is_active=False)
    await make_category(name="Carnes")

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    data = response.json()["data"]
    assert [item["name"] for item in data["created"]] == ["Hortifrúti", "Secos", "Bebidas", "Descartáveis"]
    assert data["skipped"] == ["Laticínios", "Carnes"]


async def test_suggested_is_idempotent(client, as_admin, company_a, audit_rows):
    """Inventory 01 · case 36."""
    await client.post(f"{BASE}/suggested", headers=as_admin)

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    data = response.json()["data"]
    assert data == {"created": [], "skipped": SUGGESTED}
    assert len(await audit_rows(company_a)) == 6


async def test_suggested_refuses_beyond_the_limit_without_creating(
    client, as_admin, db_session, company_a, make_category
):
    """Inventory 01 · case 37."""
    for index in range(197):
        await make_category(name=f"Categoria {index}")

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_LIMIT_REACHED"
    assert await _count_categories(db_session, company_a) == 197


# --- PATCH /categories/{category_id} ---------------------------------------------------------


async def test_rename_updates_and_audits_the_diff(client, as_admin, company_a, admin_a, make_category, audit_rows):
    """Inventory 01 · case 38."""
    category = await make_category(name="Carnes")

    response = await client.patch(f"{BASE}/{category.id}", json={"name": "Carnes Bovinas"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Carnes Bovinas"
    [row] = await audit_rows(company_a)
    assert (row.action, row.entity_type, row.entity_id) == ("update", "category", category.id)
    assert row.changes == {"name": {"from": "Carnes", "to": "Carnes Bovinas"}}
    assert (row.actor_name, row.created_by) == ("Admin A", admin_a[0].id)
    assert (row.entity_name, row.item_id) == ("Carnes Bovinas", None)


async def test_rename_may_change_only_case_and_accents(client, as_admin, make_category):
    """Inventory 01 · case 39."""
    category = await make_category(name="laticinios")

    response = await client.patch(f"{BASE}/{category.id}", json={"name": "Laticínios"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Laticínios"


async def test_rename_to_another_category_name_returns_409(client, as_admin, make_category):
    """Inventory 01 · case 40."""
    await make_category(name="Laticínios")
    category = await make_category(name="Carnes")

    response = await client.patch(f"{BASE}/{category.id}", json={"name": "laticinios"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_ALREADY_EXISTS"


async def test_rename_to_the_same_name_does_not_audit(client, as_admin, company_a, make_category, audit_rows):
    """Inventory 01 · case 41."""
    category = await make_category(name="Carnes")

    response = await client.patch(f"{BASE}/{category.id}", json={"name": "Carnes"}, headers=as_admin)

    assert response.status_code == 200
    assert await audit_rows(company_a) == []


async def test_writes_on_another_company_category_return_404(
    client, as_admin, db_session, company_b, make_category, audit_rows
):
    """Inventory 01 · case 42."""
    category = await make_category(company_b, name="Carnes")
    calls = [
        client.patch(f"{BASE}/{category.id}", json={"name": "Outra"}, headers=as_admin),
        client.patch(f"{BASE}/{category.id}/status", json={"is_active": False}, headers=as_admin),
        client.delete(f"{BASE}/{category.id}", headers=as_admin),
    ]

    for call in calls:
        response = await call
        assert response.status_code == 404
        assert error(response)["code"] == "CATEGORY_NOT_FOUND"
    await db_session.refresh(category)
    assert (category.name, category.is_active) == ("Carnes", True)
    assert await audit_rows(company_b) == []


async def test_writes_on_unknown_category_return_404(client, as_admin):
    """Inventory 01 · case 43."""
    unknown = uuid.uuid4()
    calls = [
        client.patch(f"{BASE}/{unknown}", json={"name": "Outra"}, headers=as_admin),
        client.patch(f"{BASE}/{unknown}/status", json={"is_active": False}, headers=as_admin),
        client.delete(f"{BASE}/{unknown}", headers=as_admin),
    ]

    for call in calls:
        response = await call
        assert response.status_code == 404
        assert error(response)["code"] == "CATEGORY_NOT_FOUND"


async def test_rename_with_invalid_id_returns_422(client, as_admin):
    """Inventory 01 · case 44."""
    response = await client.patch(f"{BASE}/not-a-uuid", json={"name": "Outra"}, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


# --- PATCH /categories/{category_id}/status --------------------------------------------------


async def test_status_deactivate_then_reactivate_audits_both(client, as_admin, company_a, make_category, audit_rows):
    """Inventory 01 · case 45."""
    category = await make_category(name="Carnes")

    off = await client.patch(f"{BASE}/{category.id}/status", json={"is_active": False}, headers=as_admin)
    on = await client.patch(f"{BASE}/{category.id}/status", json={"is_active": True}, headers=as_admin)

    assert (off.status_code, on.status_code) == (200, 200)
    assert off.json()["data"]["is_active"] is False
    assert on.json()["data"]["is_active"] is True
    assert on.json()["data"]["updated_at"]
    rows = await audit_rows(company_a)
    changes = {row.action: row.changes for row in rows}
    assert changes == {
        "deactivate": {"is_active": {"from": True, "to": False}},
        "reactivate": {"is_active": {"from": False, "to": True}},
    }
    assert {(row.entity_name, row.item_id) for row in rows} == {("Carnes", None)}


async def test_status_with_current_state_does_not_audit(client, as_admin, company_a, make_category, audit_rows):
    """Inventory 01 · case 46."""
    category = await make_category(name="Carnes")

    response = await client.patch(f"{BASE}/{category.id}/status", json={"is_active": True}, headers=as_admin)

    assert response.status_code == 200
    assert await audit_rows(company_a) == []


async def test_status_refuses_non_boolean(client, as_admin, make_category):
    """Inventory 01 · case 47."""
    category = await make_category(name="Carnes")

    response = await client.patch(f"{BASE}/{category.id}/status", json={"is_active": "false"}, headers=as_admin)

    assert response.status_code == 422


# --- DELETE /categories/{category_id} --------------------------------------------------------


async def test_delete_removes_and_audits_the_snapshot(client, as_admin, company_a, make_category, audit_rows):
    """Inventory 01 · case 48."""
    category = await make_category(name="Carnes")
    category_id = category.id

    response = await client.delete(f"{BASE}/{category_id}", headers=as_admin)

    assert response.status_code == 204
    assert response.content == b""
    listed = (await client.get(BASE, headers=as_admin)).json()["data"]
    assert listed == []
    [row] = await audit_rows(company_a)
    assert (row.action, row.entity_id, row.entity_name, row.item_id) == ("delete", category_id, "Carnes", None)
    assert row.changes == {"is_active": {"from": True, "to": None}, "name": {"from": "Carnes", "to": None}}


async def test_inventory_responses_are_never_cached(client, as_admin, as_cook):
    """Inventory 01 · case 49."""
    ok = await client.get(BASE, headers=as_admin)
    forbidden = await client.post(BASE, json={"name": "X"}, headers=as_cook)
    not_found = await client.delete(f"{BASE}/{uuid.uuid4()}", headers=as_admin)

    for response in (ok, forbidden, not_found):
        assert response.headers["cache-control"] == "no-store"


# --- item_count and CATEGORY_IN_USE (Inventory 02 §4.6) -------------------------------------


async def test_item_count_in_every_category_response(client, as_admin, make_category, make_item):
    """Inventory 02 · case 63."""
    meats = await make_category(name="Carnes")
    await make_category(name="Bebidas")
    await make_item(category=meats, name="Picanha")
    await make_item(category=meats, name="Alcatra", is_active=False)

    listed = (await client.get(BASE, params={"search": "a"}, headers=as_admin)).json()["data"]
    created = await client.post(BASE, json={"name": "Congelados"}, headers=as_admin)
    suggested = await client.post(f"{BASE}/suggested", headers=as_admin)

    counts = {item["name"]: item["item_count"] for item in listed}
    assert (counts["Carnes"], counts["Bebidas"]) == (2, 0)
    assert created.json()["data"]["item_count"] == 0
    assert {item["item_count"] for item in suggested.json()["data"]["created"]} == {0}


async def test_delete_category_with_items_returns_409(
    client, as_admin, db_session, company_a, make_category, make_item, audit_rows
):
    """Inventory 02 · case 64."""
    category = await make_category(name="Carnes")
    await make_item(category=category, name="Picanha")

    response = await client.delete(f"{BASE}/{category.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_IN_USE"
    assert error(response)["message"] == (
        "Esta categoria tem insumos vinculados e não pode ser excluída. Inative-a."
    )
    assert await _count_categories(db_session, company_a) == 2  # category_a of the fixture + this one
    assert await audit_rows(company_a) == []


async def test_delete_category_in_use_race_falls_on_the_foreign_key(
    client, as_admin, make_category, make_item, audit_rows, company_a, monkeypatch
):
    """Inventory 02 · case 65."""
    category = await make_category(name="Carnes")
    await make_item(category=category, name="Picanha")

    async def no_items(*_args, **_kwargs):
        return {}

    monkeypatch.setattr(repository, "count_items_by_category", no_items)

    response = await client.delete(f"{BASE}/{category.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_IN_USE"
    assert await audit_rows(company_a) == []
