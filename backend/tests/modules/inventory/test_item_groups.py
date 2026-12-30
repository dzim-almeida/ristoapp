"""Item group routes (Inventory 46 §4; §10.2, cases 10 to 56)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryCategory,
    InventoryGroup,
    InventoryGroupCategory,
)
from tests.modules.inventory.conftest import error, insert_category

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/groups"
CATEGORIES = "/api/v1/inventory/categories"
RESERVED = "Os nomes Preparos e Produção são reservados pelo sistema. Escolha outro."
DUPLICATE = "Já existe um grupo com este nome."


async def _count(db_session, model, **where) -> int:
    return await db_session.scalar(select(func.count()).select_from(model).filter_by(**where))


async def _group_audits(audit_rows, company) -> list:
    return [row for row in await audit_rows(company) if row.entity_type == "group"]


# --- access ----------------------------------------------------------------------------------


async def test_list_without_token_returns_401(client):
    """Inventory 46 · case 10."""
    response = await client.get(BASE)

    assert response.status_code == 401
    assert error(response)["code"] == "ACCESS_TOKEN_INVALID"


@pytest.mark.parametrize("role", ["admin", "stockist", "cook"])
async def test_reads_are_allowed_for_every_role(client, headers_of, make_item_group, role):
    """Inventory 46 · case 11."""
    group = await make_item_group(name="Secos")
    headers = headers_of[role]

    assert (await client.get(BASE, headers=headers)).status_code == 200
    assert (await client.get(f"{BASE}/options", headers=headers)).status_code == 200
    assert (await client.get(f"{BASE}/{group.id}", headers=headers)).status_code == 200


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_writes_are_refused_for_stockist_and_cook(
    client, headers_of, db_session, company_a, make_item_group, make_category, link_group_category, audit_rows, role
):
    """Inventory 46 · case 12."""
    headers = headers_of[role]
    group = await make_item_group(name="Secos")
    linked, free = await make_category(name="Grãos"), await make_category(name="Farinhas")
    await link_group_category(group, linked)
    calls = [
        client.post(BASE, json={"name": "Bebidas"}, headers=headers),
        client.patch(f"{BASE}/{group.id}", json={"name": "Outro"}, headers=headers),
        client.delete(f"{BASE}/{group.id}", headers=headers),
        client.post(f"{BASE}/{group.id}/categories", json={"category_id": str(free.id)}, headers=headers),
        client.post(f"{BASE}/{group.id}/categories", json={"name": "Nova"}, headers=headers),
        client.delete(f"{BASE}/{group.id}/categories/{linked.id}", headers=headers),
    ]

    for call in calls:
        response = await call
        assert response.status_code == 403
        assert error(response)["code"] == "FORBIDDEN_ROLE"
    assert await _count(db_session, InventoryGroup, company_id=company_a.id) == 1
    assert await _count(db_session, InventoryGroupCategory, group_id=group.id) == 1
    assert await audit_rows(company_a) == []


# --- list and options ------------------------------------------------------------------------


async def test_list_shows_only_the_groups_of_the_company(client, as_admin, make_item_group, company_b):
    """Inventory 46 · case 13."""
    await make_item_group(name="Secos")
    await make_item_group(company_b, name="Bebidas")

    body = (await client.get(BASE, headers=as_admin)).json()

    assert [row["name"] for row in body["data"]] == ["Secos"]


async def test_list_item_has_exactly_the_contract_fields(client, as_admin, make_item_group):
    """Inventory 46 · case 14."""
    await make_item_group(name="Secos")

    (row,) = (await client.get(BASE, headers=as_admin)).json()["data"]

    assert set(row) == {
        "id", "name", "is_system", "counts_in_cmv", "category_count", "item_count", "created_at", "updated_at",
    }  # counts_in_cmv: Inventory 50


async def test_list_is_ordered_by_normalized_name(client, as_admin, make_item_group):
    """Inventory 46 · case 15."""
    for name in ("Secos", "bebidas", "Carnes"):
        await make_item_group(name=name)

    body = (await client.get(BASE, headers=as_admin)).json()

    assert [row["name"] for row in body["data"]] == ["bebidas", "Carnes", "Secos"]


async def test_search_ignores_accents_and_takes_wildcards_literally(client, as_admin, make_item_group):
    """Inventory 46 · case 16."""
    for name in ("Hortifrúti", "Secos", "100%_Natural"):
        await make_item_group(name=name)

    async def names(search: str) -> list[str]:
        body = (await client.get(BASE, params={"search": search}, headers=as_admin)).json()
        return [row["name"] for row in body["data"]]

    assert await names("hortifruti") == ["Hortifrúti"]
    assert await names("%") == ["100%_Natural"]
    assert await names("   ") == ["100%_Natural", "Hortifrúti", "Secos"]


async def test_list_is_paginated_and_refuses_unknown_parameters(client, as_admin, make_item_group, company_a):
    """Inventory 46 · case 17."""
    for name in ("A1", "A2", "A3", "A4", "A5"):
        await make_item_group(name=name)

    body = (await client.get(BASE, params={"page_size": 2}, headers=as_admin)).json()
    refused = await client.get(BASE, params={"company_id": str(company_a.id)}, headers=as_admin)

    assert len(body["data"]) == 2
    assert body["meta"]["total_items"] == 5
    assert body["meta"]["total_pages"] == 3
    assert refused.status_code == 422


async def test_list_counts_linked_categories_and_items(
    client, as_admin, make_item_group, make_category, link_group_category, make_item
):
    """Inventory 46 · case 18."""
    first, second = await make_item_group(name="Bebidas"), await make_item_group(name="Secos")
    await link_group_category(first, await make_category(name="Sucos"))
    await link_group_category(first, await make_category(name="Águas"))
    for index in range(3):
        await make_item(group=first, name=f"Bebida {index}", is_active=index != 2)
    await make_item(group=second, name="Arroz")

    rows = {row["name"]: row for row in (await client.get(BASE, headers=as_admin)).json()["data"]}

    assert (rows["Bebidas"]["category_count"], rows["Bebidas"]["item_count"]) == (2, 3)
    assert (rows["Secos"]["category_count"], rows["Secos"]["item_count"]) == (0, 1)


async def test_options_list_the_groups_of_the_company_by_name(client, as_admin, make_item_group, company_b):
    """Inventory 46 · case 19."""
    system = await make_item_group(name="Produção", is_system=True)
    other = await make_item_group(name="Bebidas")
    await make_item_group(company_b, name="Carnes")

    body = (await client.get(f"{BASE}/options", headers=as_admin)).json()

    assert body["data"] == [
        {"id": str(other.id), "name": "Bebidas", "is_system": False},
        {"id": str(system.id), "name": "Produção", "is_system": True},
    ]


# --- detail ----------------------------------------------------------------------------------


async def test_detail_lists_linked_categories_with_items_of_this_group(
    client, as_admin, make_item_group, make_category, link_group_category, make_item
):
    """Inventory 46 · case 20."""
    first, second = await make_item_group(name="G1"), await make_item_group(name="G2")
    molhos = await make_category(name="Molhos")
    caldos = await make_category(name="Caldos", is_active=False)
    await link_group_category(first, molhos)
    await link_group_category(second, molhos)
    await link_group_category(first, caldos)
    await make_item(group=first, category=molhos, name="Molho 1")
    await make_item(group=first, category=molhos, name="Molho 2")
    await make_item(group=second, category=molhos, name="Molho 3")

    body = (await client.get(f"{BASE}/{first.id}", headers=as_admin)).json()["data"]

    assert body["categories"] == [
        {"id": str(molhos.id), "name": "Molhos", "is_active": True, "item_count": 2},
        {"id": str(caldos.id), "name": "Caldos", "is_active": False, "item_count": 0},
    ]
    assert (body["category_count"], body["item_count"]) == (2, 2)


async def test_detail_of_another_company_or_missing_or_invalid_id(client, as_admin, make_item_group, company_b):
    """Inventory 46 · case 21."""
    other = await make_item_group(company_b, name="Carnes")

    for group_id in (other.id, uuid.uuid4()):
        response = await client.get(f"{BASE}/{group_id}", headers=as_admin)
        assert response.status_code == 404
        assert error(response)["code"] == "GROUP_NOT_FOUND"
    assert (await client.get(f"{BASE}/abc", headers=as_admin)).status_code == 422


# --- create ----------------------------------------------------------------------------------


async def test_create_group(client, as_admin, db_session, company_a, admin_a, audit_rows):
    """Inventory 46 · case 22."""
    response = await client.post(BASE, json={"name": "  Hortifrúti  "}, headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["name"], data["is_system"], data["category_count"], data["item_count"]) == (
        "Hortifrúti", False, 0, 0,
    )  # fmt: skip
    group = await db_session.scalar(select(InventoryGroup).where(InventoryGroup.id == uuid.UUID(data["id"])))
    assert (group.normalized_name, group.company_id, group.created_by) == ("hortifruti", company_a.id, admin_a[0].id)
    (entry,) = await audit_rows(company_a)
    assert (entry.entity_type, entry.action, entry.item_id, entry.entity_name) == ("group", "create", None, "Hortifrúti")
    assert entry.changes == {"name": {"from": None, "to": "Hortifrúti"}}


@pytest.mark.parametrize("body", [{"name": ""}, {"name": "   "}, {"name": "x" * 81}, {"name": "Ok", "is_system": True}])
async def test_create_refuses_invalid_bodies(client, as_admin, body):
    """Inventory 46 · case 23."""
    response = await client.post(BASE, json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_create_refuses_a_duplicate_name(client, as_admin, make_item_group):
    """Inventory 46 · case 24."""
    await make_item_group(name="Hortifrúti")

    response = await client.post(BASE, json={"name": "HORTIFRUTI"}, headers=as_admin)

    assert response.status_code == 409
    body = error(response)
    assert (body["code"], body["message"], body["field"]) == ("GROUP_NAME_ALREADY_EXISTS", DUPLICATE, "name")


@pytest.mark.parametrize("with_system", [False, True])
@pytest.mark.parametrize("name", ["producao", "Produção", "preparos", "PRODUCAO"])
async def test_production_is_a_reserved_name(client, as_admin, make_item_group, with_system, name):
    """Inventory 46 · case 25; Inventory 70 · case 08."""
    if with_system:
        await make_item_group(name="Preparos", is_system=True)

    response = await client.post(BASE, json={"name": name}, headers=as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["message"]) == ("GROUP_NAME_ALREADY_EXISTS", RESERVED)


async def test_the_singular_is_a_free_name(client, as_admin):
    """Inventory 70 · case 08."""
    assert (await client.post(BASE, json={"name": "Preparo"}, headers=as_admin)).status_code == 201


async def test_same_name_in_another_company_is_accepted(client, as_admin, make_item_group, company_b):
    """Inventory 46 · case 26."""
    await make_item_group(company_b, name="Hortifrúti")

    assert (await client.post(BASE, json={"name": "Hortifrúti"}, headers=as_admin)).status_code == 201


@pytest.mark.parametrize("existing", [9, 11])
async def test_create_refuses_past_the_limit(client, as_admin, make_item_group, db_session, company_a, existing):
    """Inventory 46 · case 27: 9 groups and the system one, or 11 (as the migration may leave)."""
    await make_item_group(name="Produção", is_system=True)
    for index in range(existing - (1 if existing == 11 else 0)):
        await make_item_group(name=f"Grupo {index}")
    before = await _count(db_session, InventoryGroup, company_id=company_a.id)

    response = await client.post(BASE, json={"name": "Novo"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "GROUP_LIMIT_REACHED"
    assert await _count(db_session, InventoryGroup, company_id=company_a.id) == before


async def test_lost_name_race_becomes_409(client, as_admin, make_item_group, company_a, audit_rows, monkeypatch):
    """Inventory 46 · case 28."""
    await make_item_group(name="Hortifrúti")

    async def not_found(*args, **kwargs):
        return None

    monkeypatch.setattr(repository, "find_group_by_normalized_name", not_found)
    response = await client.post(BASE, json={"name": "Hortifrúti"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "GROUP_NAME_ALREADY_EXISTS"
    assert await audit_rows(company_a) == []


# --- rename ----------------------------------------------------------------------------------


async def test_rename_group(client, as_admin, make_item_group, company_a, audit_rows):
    """Inventory 46 · case 29."""
    group = await make_item_group(name="Hortifrúti")

    response = await client.patch(f"{BASE}/{group.id}", json={"name": "Hortifrúti e Ovos"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Hortifrúti e Ovos"
    (entry,) = await audit_rows(company_a)
    assert (entry.action, entry.changes) == ("update", {"name": {"from": "Hortifrúti", "to": "Hortifrúti e Ovos"}})


async def test_rename_own_case_and_same_name(client, as_admin, make_item_group, company_a, audit_rows):
    """Inventory 46 · case 30."""
    group = await make_item_group(name="hortifruti")

    first = await client.patch(f"{BASE}/{group.id}", json={"name": "Hortifrúti"}, headers=as_admin)
    second = await client.patch(f"{BASE}/{group.id}", json={"name": "Hortifrúti"}, headers=as_admin)

    assert (first.status_code, first.json()["data"]["name"]) == (200, "Hortifrúti")
    assert second.status_code == 200
    assert len(await audit_rows(company_a)) == 1  # the same name leaves no entry


async def test_rename_refuses_another_groups_name_and_the_reserved_one(client, as_admin, make_item_group):
    """Inventory 46 · case 31."""
    await make_item_group(name="Laticínios")
    group = await make_item_group(name="Secos")

    duplicate = await client.patch(f"{BASE}/{group.id}", json={"name": "laticinios"}, headers=as_admin)
    reserved = await client.patch(f"{BASE}/{group.id}", json={"name": "Produção"}, headers=as_admin)

    assert (duplicate.status_code, error(duplicate)["message"]) == (409, DUPLICATE)
    assert (reserved.status_code, error(reserved)["message"]) == (409, RESERVED)
    assert error(reserved)["code"] == "GROUP_NAME_ALREADY_EXISTS"


async def test_system_group_cannot_be_renamed_or_deleted(client, as_admin, make_item_group, company_a, audit_rows):
    """Inventory 46 · case 32; Inventory 70 · case 09."""
    system = await make_item_group(name="Preparos", is_system=True)

    renamed = await client.patch(f"{BASE}/{system.id}", json={"name": "Outro"}, headers=as_admin)
    deleted = await client.delete(f"{BASE}/{system.id}", headers=as_admin)

    for response in (renamed, deleted):
        assert response.status_code == 409
        assert error(response)["code"] == "GROUP_SYSTEM_LOCKED"
        assert error(response)["message"] == "O grupo Preparos é mantido pelo sistema e não pode ser alterado."
    assert (await client.get(f"{BASE}/{system.id}", headers=as_admin)).json()["data"]["name"] == "Preparos"
    assert await audit_rows(company_a) == []


async def test_rename_and_delete_of_another_company_or_missing(client, as_admin, make_item_group, company_b, db_session):
    """Inventory 46 · case 33."""
    other = await make_item_group(company_b, name="Carnes")

    for group_id in (other.id, uuid.uuid4()):
        renamed = await client.patch(f"{BASE}/{group_id}", json={"name": "Outro"}, headers=as_admin)
        deleted = await client.delete(f"{BASE}/{group_id}", headers=as_admin)
        assert (renamed.status_code, error(renamed)["code"]) == (404, "GROUP_NOT_FOUND")
        assert (deleted.status_code, error(deleted)["code"]) == (404, "GROUP_NOT_FOUND")
    await db_session.refresh(other)
    assert other.name == "Carnes"


# --- delete ----------------------------------------------------------------------------------


async def test_delete_group_without_items(
    client, as_admin, db_session, make_item_group, make_category, link_group_category, company_a, audit_rows
):
    """Inventory 46 · case 34."""
    group = await make_item_group(name="Hortifrúti")
    folhas, frutas = await make_category(name="Folhas"), await make_category(name="Frutas")
    await link_group_category(group, frutas)
    await link_group_category(group, folhas)
    group_id = group.id

    response = await client.delete(f"{BASE}/{group_id}", headers=as_admin)

    assert response.status_code == 204
    db_session.expunge_all()
    assert await _count(db_session, InventoryGroup, id=group_id) == 0
    assert await _count(db_session, InventoryGroupCategory, group_id=group_id) == 0
    assert await _count(db_session, InventoryCategory, company_id=company_a.id) == 2
    (entry,) = await audit_rows(company_a)
    assert (entry.action, entry.entity_id) == ("delete", group_id)
    assert entry.changes == {
        "categories": {"from": ["Folhas", "Frutas"], "to": None},
        "name": {"from": "Hortifrúti", "to": None},
    }


async def test_delete_group_with_items_is_refused(client, as_admin, make_item_group, make_item, db_session):
    """Inventory 46 · case 35."""
    one = await make_item_group(name="Um")
    await make_item(group=one, name="Inativo", is_active=False)
    three = await make_item_group(name="Três")
    for index in range(3):
        await make_item(group=three, name=f"Insumo {index}")

    single = await client.delete(f"{BASE}/{one.id}", headers=as_admin)
    plural = await client.delete(f"{BASE}/{three.id}", headers=as_admin)

    assert (single.status_code, error(single)["code"]) == (409, "GROUP_IN_USE")
    assert "1 insumo " in error(single)["message"] and "Mova o insumo" in error(single)["message"]
    assert "3 insumos" in error(plural)["message"] and "Mova os insumos" in error(plural)["message"]
    assert await _count(db_session, InventoryGroup, id=one.id) == 1


async def test_lost_delete_race_becomes_group_in_use(
    client, as_admin, make_item_group, make_item, db_session, company_a, audit_rows, monkeypatch
):
    """Inventory 46 · case 40: the count misses the item, the foreign key catches it."""
    group = await make_item_group(name="Secos 2")
    await make_item(group=group)
    real_count = repository.count_items_by_group
    calls = []

    async def misses_first(*args, **kwargs):
        calls.append(1)
        return {} if len(calls) == 1 else await real_count(*args, **kwargs)

    monkeypatch.setattr(repository, "count_items_by_group", misses_first)
    response = await client.delete(f"{BASE}/{group.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "GROUP_IN_USE"
    assert "1 insumo " in error(response)["message"]
    assert await _count(db_session, InventoryGroup, id=group.id) == 1
    assert await audit_rows(company_a) == []


# --- link a category -------------------------------------------------------------------------


async def test_create_and_link_a_category(client, as_admin, make_item_group, company_a, audit_rows):
    """Inventory 46 · case 36."""
    group = await make_item_group(name="Hortifrúti")

    response = await client.post(f"{BASE}/{group.id}/categories", json={"name": " Folhas "}, headers=as_admin)

    assert response.status_code == 201
    (category,) = response.json()["data"]["categories"]
    assert (category["name"], category["is_active"], category["item_count"]) == ("Folhas", True, 0)
    listed = (await client.get(CATEGORIES, headers=as_admin)).json()["data"]
    assert "Folhas" in [row["name"] for row in listed]
    entries = {row.entity_type: row for row in await audit_rows(company_a)}  # now() ties: no order
    assert (entries["category"].action, entries["group"].action) == ("create", "update")
    assert entries["group"].changes == {"category": {"from": None, "to": "Folhas"}}


async def test_link_an_existing_category_to_two_groups(client, as_admin, make_item_group, make_category, company_a, audit_rows):
    """Inventory 46 · case 37."""
    first, second = await make_item_group(name="G1"), await make_item_group(name="G2")
    molhos = await make_category(name="Molhos")

    for group in (first, second):
        response = await client.post(f"{BASE}/{group.id}/categories", json={"category_id": str(molhos.id)}, headers=as_admin)
        assert response.status_code == 201
    entries = await audit_rows(company_a)
    # One transaction: now() ties, so the order of the entries is not checked
    assert sorted((row.entity_type, row.action, str(row.entity_id)) for row in entries) == sorted(
        [("group", "update", str(first.id)), ("group", "update", str(second.id))]
    )


@pytest.mark.parametrize(
    "body",
    [
        {"name": "Folhas", "category_id": str(uuid.uuid4())},
        {},
        {"name": "Folhas", "extra": 1},
        {"name": "x" * 81},
        {"category_id": "abc"},
    ],
)
async def test_link_refuses_invalid_bodies(client, as_admin, make_item_group, body):
    """Inventory 46 · case 38."""
    group = await make_item_group(name="Hortifrúti")

    response = await client.post(f"{BASE}/{group.id}/categories", json=body, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_link_category_of_another_company_or_missing(client, as_admin, make_item_group, make_category, company_b):
    """Inventory 46 · case 39."""
    group = await make_item_group(name="Hortifrúti")
    other = await make_category(company_b, name="Carnes")

    for category_id in (other.id, uuid.uuid4()):
        response = await client.post(
            f"{BASE}/{group.id}/categories", json={"category_id": str(category_id)}, headers=as_admin
        )
        assert response.status_code == 404
        assert (error(response)["code"], error(response)["field"]) == ("CATEGORY_NOT_FOUND", "category_id")


async def test_link_an_inactive_category(client, as_admin, make_item_group, make_category, company_a, audit_rows):
    """Inventory 46 · case 41 (Revision 1)."""
    group = await make_item_group(name="Hortifrúti")
    caldos = await make_category(name="Caldos", is_active=False)

    response = await client.post(f"{BASE}/{group.id}/categories", json={"category_id": str(caldos.id)}, headers=as_admin)

    assert response.status_code == 201
    (category,) = response.json()["data"]["categories"]
    assert (category["name"], category["is_active"]) == ("Caldos", False)
    assert len(await audit_rows(company_a)) == 1


async def test_link_a_category_already_in_the_group(client, as_admin, make_item_group, make_category, link_group_category):
    """Inventory 46 · case 42."""
    group = await make_item_group(name="Hortifrúti")
    folhas = await make_category(name="Folhas")
    await link_group_category(group, folhas)

    response = await client.post(f"{BASE}/{group.id}/categories", json={"category_id": str(folhas.id)}, headers=as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["field"]) == ("CATEGORY_ALREADY_IN_GROUP", "category_id")


async def test_create_and_link_refuses_an_existing_category_name(
    client, as_admin, make_item_group, make_category, db_session
):
    """Inventory 46 · case 43 (D5)."""
    group = await make_item_group(name="Hortifrúti")
    await make_category(name="Molhos")
    await make_category(name="caldos", is_active=False)

    active = await client.post(f"{BASE}/{group.id}/categories", json={"name": "MOLHOS"}, headers=as_admin)
    inactive = await client.post(f"{BASE}/{group.id}/categories", json={"name": "Caldos"}, headers=as_admin)

    assert (active.status_code, error(active)["code"], error(active)["field"]) == (409, "CATEGORY_ALREADY_EXISTS", "name")
    assert error(active)["message"] == "Já existe uma categoria com este nome."
    assert "inativa" in error(inactive)["message"]
    assert await _count(db_session, InventoryGroupCategory, group_id=group.id) == 0


async def test_link_refuses_past_fifteen_categories(
    client, as_admin, make_item_group, make_category, link_group_category, db_session, company_a
):
    """Inventory 46 · case 44."""
    group = await make_item_group(name="Hortifrúti")
    for index in range(15):
        await link_group_category(group, await make_category(name=f"Categoria {index}"))
    free = await make_category(name="Livre")
    before = await _count(db_session, InventoryCategory, company_id=company_a.id)

    by_id = await client.post(f"{BASE}/{group.id}/categories", json={"category_id": str(free.id)}, headers=as_admin)
    by_name = await client.post(f"{BASE}/{group.id}/categories", json={"name": "Nova"}, headers=as_admin)

    for response in (by_id, by_name):
        assert response.status_code == 409
        assert error(response)["code"] == "GROUP_CATEGORY_LIMIT_REACHED"
    assert await _count(db_session, InventoryCategory, company_id=company_a.id) == before


async def test_create_and_link_with_the_company_at_200_categories(
    client, as_admin, make_item_group, db_session, company_a, admin_a
):
    """Inventory 46 · case 45."""
    group = await make_item_group(name="Hortifrúti")
    for index in range(200):
        await insert_category(db_session, company_a, admin_a[0].id, name=f"Categoria {index}")

    response = await client.post(f"{BASE}/{group.id}/categories", json={"name": "Nova"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_LIMIT_REACHED"
    assert await _count(db_session, InventoryGroupCategory, group_id=group.id) == 0


async def test_system_group_refuses_link_and_unlink(
    client, as_admin, make_item_group, make_category, link_group_category, db_session
):
    """Inventory 46 · case 46 (D7)."""
    system = await make_item_group(name="Produção", is_system=True)
    molhos, bases = await make_category(name="Molhos"), await make_category(name="Bases")
    await link_group_category(system, molhos)
    calls = [
        client.post(f"{BASE}/{system.id}/categories", json={"category_id": str(bases.id)}, headers=as_admin),
        client.post(f"{BASE}/{system.id}/categories", json={"name": "Nova"}, headers=as_admin),
        client.delete(f"{BASE}/{system.id}/categories/{molhos.id}", headers=as_admin),
    ]

    for call in calls:
        response = await call
        assert response.status_code == 409
        assert error(response)["code"] == "GROUP_SYSTEM_LOCKED"
    assert await _count(db_session, InventoryGroupCategory, group_id=system.id) == 1


async def test_link_and_unlink_in_a_group_of_another_company_or_missing(
    client, as_admin, make_item_group, make_category, company_b
):
    """Inventory 46 · case 47."""
    other = await make_item_group(company_b, name="Carnes")
    category = await make_category(name="Molhos")

    for group_id in (other.id, uuid.uuid4()):
        linked = await client.post(f"{BASE}/{group_id}/categories", json={"category_id": str(category.id)}, headers=as_admin)
        unlinked = await client.delete(f"{BASE}/{group_id}/categories/{category.id}", headers=as_admin)
        assert (linked.status_code, error(linked)["code"]) == (404, "GROUP_NOT_FOUND")
        assert (unlinked.status_code, error(unlinked)["code"]) == (404, "GROUP_NOT_FOUND")


# --- unlink a category -----------------------------------------------------------------------


async def test_unlink_a_category_without_items(
    client, as_admin, make_item_group, make_category, link_group_category, db_session, company_a, audit_rows
):
    """Inventory 46 · case 48."""
    group = await make_item_group(name="Hortifrúti")
    folhas = await make_category(name="Folhas")
    await link_group_category(group, folhas)

    response = await client.delete(f"{BASE}/{group.id}/categories/{folhas.id}", headers=as_admin)

    assert response.status_code == 204
    assert await _count(db_session, InventoryGroupCategory, group_id=group.id) == 0
    listed = (await client.get(CATEGORIES, headers=as_admin)).json()["data"]
    assert "Folhas" in [row["name"] for row in listed]
    (entry,) = await audit_rows(company_a)
    assert (entry.action, entry.changes) == ("update", {"category": {"from": "Folhas", "to": None}})


async def test_unlink_a_category_with_items_in_the_group(
    client, as_admin, make_item_group, make_category, link_group_category, make_item, db_session, company_a, audit_rows
):
    """Inventory 46 · case 49."""
    group = await make_item_group(name="G1")
    molhos = await make_category(name="Molhos")
    await link_group_category(group, molhos)
    await make_item(group=group, category=molhos)

    response = await client.delete(f"{BASE}/{group.id}/categories/{molhos.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_IN_USE_IN_GROUP"
    assert await _count(db_session, InventoryGroupCategory, group_id=group.id) == 1
    assert await audit_rows(company_a) == []


async def test_unlink_with_items_only_in_another_group(
    client, as_admin, make_item_group, make_category, link_group_category, make_item
):
    """Inventory 46 · case 50."""
    first, second = await make_item_group(name="G1"), await make_item_group(name="G2")
    molhos = await make_category(name="Molhos")
    await link_group_category(first, molhos)
    await link_group_category(second, molhos)
    await make_item(group=second, category=molhos)

    response = await client.delete(f"{BASE}/{first.id}/categories/{molhos.id}", headers=as_admin)

    assert response.status_code == 204


async def test_unlink_a_category_not_linked_of_another_company_or_missing(
    client, as_admin, make_item_group, make_category, company_b
):
    """Inventory 46 · case 51."""
    group = await make_item_group(name="Hortifrúti")
    free = await make_category(name="Folhas")
    other = await make_category(company_b, name="Carnes")

    for category_id in (free.id, other.id, uuid.uuid4()):
        response = await client.delete(f"{BASE}/{group.id}/categories/{category_id}", headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (404, "CATEGORY_NOT_FOUND")


async def test_deleting_a_linked_category_drops_the_link_without_group_audit(
    client, as_admin, make_item_group, make_category, link_group_category, company_a, audit_rows
):
    """Inventory 46 · case 52 (D8)."""
    group = await make_item_group(name="G1")
    folhas, frutas = await make_category(name="Folhas"), await make_category(name="Frutas")
    await link_group_category(group, folhas)
    await link_group_category(group, frutas)

    response = await client.delete(f"{CATEGORIES}/{folhas.id}", headers=as_admin)

    assert response.status_code == 204
    assert (await client.get(f"{BASE}/{group.id}", headers=as_admin)).json()["data"]["category_count"] == 1
    assert [row.entity_type for row in await audit_rows(company_a)] == ["category"]


async def test_category_routes_keep_their_behavior(client, as_admin, make_category):
    """Inventory 46 · case 54: create, rename, deactivate and delete still answer as before."""
    created = await client.post(CATEGORIES, json={"name": "Congelados"}, headers=as_admin)
    category_id = created.json()["data"]["id"]
    duplicate = await client.post(CATEGORIES, json={"name": "congelados"}, headers=as_admin)
    renamed = await client.patch(f"{CATEGORIES}/{category_id}", json={"name": "Frios"}, headers=as_admin)
    status = await client.patch(f"{CATEGORIES}/{category_id}/status", json={"is_active": False}, headers=as_admin)
    deleted = await client.delete(f"{CATEGORIES}/{category_id}", headers=as_admin)

    assert created.status_code == 201
    assert created.json()["data"]["item_count"] == 0
    assert (duplicate.status_code, error(duplicate)["code"]) == (409, "CATEGORY_ALREADY_EXISTS")
    assert renamed.json()["data"]["name"] == "Frios"
    assert status.json()["data"]["is_active"] is False
    assert deleted.status_code == 204


async def test_renamed_category_shows_its_new_name_in_every_group(
    client, as_admin, make_item_group, make_category, link_group_category
):
    """Inventory 46 · case 55."""
    first, second = await make_item_group(name="G1"), await make_item_group(name="G2")
    molhos = await make_category(name="Molhos")
    await link_group_category(first, molhos)
    await link_group_category(second, molhos)

    await client.patch(f"{CATEGORIES}/{molhos.id}", json={"name": "Molhos e Caldos"}, headers=as_admin)

    for group in (first, second):
        body = (await client.get(f"{BASE}/{group.id}", headers=as_admin)).json()["data"]
        assert [category["name"] for category in body["categories"]] == ["Molhos e Caldos"]


async def test_group_responses_are_never_cached(client, as_admin, as_cook):
    """Inventory 46 · case 56."""
    responses = [
        await client.get(BASE, headers=as_admin),
        await client.post(BASE, json={"name": "Bebidas"}, headers=as_cook),
        await client.get(f"{BASE}/{uuid.uuid4()}", headers=as_admin),
    ]

    assert [response.status_code for response in responses] == [200, 403, 404]
    for response in responses:
        assert response.headers["cache-control"] == "no-store"
