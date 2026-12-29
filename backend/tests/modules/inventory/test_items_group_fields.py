"""Group required on the item and optional category (Inventory 47 §10.1 to §10.4 and §10.6)."""

import uuid
from decimal import Decimal

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.public import SemiPreparedRequest, create_semi_prepared, get_stock_items
from src.modules.inventory.schemas.items import Unit
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/items"


def _without(body: dict, key: str) -> dict:
    return {field: value for field, value in body.items() if field != key}


@pytest.fixture
async def groups(make_item_group, link_group_category, make_category, group_a, category_a):
    """G1 = group_a ("Mercearia", with Secos); G2 with Secos and Grãos; Folhas without a group."""
    g2 = await make_item_group(name="Hortifrúti")
    graos = await make_category(name="Grãos")
    await link_group_category(g2, category_a)
    await link_group_category(g2, graos)
    return {"g1": group_a, "g2": g2, "secos": category_a, "graos": graos, "folhas": await make_category(name="Folhas")}


# --- registration (§10.1) ----------------------------------------------------------------------


async def test_create_without_category(client, as_admin, item_payload, group_a, company_a, audit_rows):
    """Inventory 47 · case 01."""
    response = await client.post(URL, json=item_payload(category_id=None), headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["category"] is None
    assert data["group"] == {"id": str(group_a.id), "name": "Mercearia", "is_system": False}
    entry = next(row for row in await audit_rows(company_a) if row.entity_type == "item")
    assert entry.changes["group_id"] == {"from": None, "to": str(group_a.id)}
    assert "category_id" not in entry.changes  # null before and after: no diff


async def test_create_with_a_linked_category(client, as_admin, item_payload, category_a, group_a):
    """Inventory 47 · case 02."""
    data = (await client.post(URL, json=item_payload(), headers=as_admin)).json()["data"]

    assert (data["category"]["id"], data["group"]["id"]) == (str(category_a.id), str(group_a.id))


async def test_create_without_group(client, as_admin, item_payload):
    """Inventory 47 · case 03."""
    missing = await client.post(URL, json=_without(item_payload(), "group_id"), headers=as_admin)
    null = await client.post(URL, json=item_payload(group_id=None), headers=as_admin)

    assert (missing.status_code, null.status_code) == (422, 422)


async def test_create_with_a_group_of_another_company_or_missing(client, as_admin, item_payload, group_b):
    """Inventory 47 · case 04."""
    for group_id in (group_b.id, uuid.uuid4()):
        response = await client.post(URL, json=item_payload(group_id=str(group_id), category_id=None), headers=as_admin)
        assert response.status_code == 404
        assert (error(response)["code"], error(response)["field"]) == ("GROUP_NOT_FOUND", "group_id")


async def test_create_with_a_category_out_of_the_group(client, as_admin, item_payload, groups):
    """Inventory 47 · case 05."""
    response = await client.post(URL, json=item_payload(category_id=str(groups["folhas"].id)), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("CATEGORY_NOT_IN_GROUP", "category_id")


async def test_create_with_an_inactive_linked_category(
    client, as_admin, item_payload, group_a, make_category, link_group_category
):
    """Inventory 47 · case 06."""
    inactive = await make_category(name="Antiga", is_active=False)
    await link_group_category(group_a, inactive)

    response = await client.post(URL, json=item_payload(category_id=str(inactive.id)), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "CATEGORY_INACTIVE")


async def test_create_in_the_system_group(client, as_admin, item_payload, make_item_group):
    """Inventory 47 · case 07 (D3)."""
    system = await make_item_group(name="Produção", is_system=True)

    response = await client.post(URL, json=item_payload(group_id=str(system.id), category_id=None), headers=as_admin)

    assert response.status_code == 201
    assert response.json()["data"]["group"]["is_system"] is True


async def test_create_by_role(client, as_stockist, as_cook, item_payload):
    """Inventory 47 · case 08."""
    stockist = await client.post(URL, json=item_payload(), headers=as_stockist)
    cook = await client.post(URL, json=item_payload(name="Outro", sku=None), headers=as_cook)

    assert (stockist.status_code, cook.status_code) == (201, 403)


# --- edition (§10.1) ---------------------------------------------------------------------------


async def test_change_group_keeping_a_category_linked_to_both(client, as_admin, created_item, groups, company_a, audit_rows):
    """Inventory 47 · case 09."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"group_id": str(groups["g2"].id)}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["group"]["id"] == str(groups["g2"].id)
    update = [row for row in await audit_rows(company_a) if row.action == "update"]
    assert [row.changes for row in update] == [{"group_id": {"from": str(groups["g1"].id), "to": str(groups["g2"].id)}}]


async def test_change_group_with_the_category_out_of_the_new_group(
    client, as_admin, item_payload, groups, make_item_group, db_session
):
    """Inventory 47 · case 10."""
    other = await make_item_group(name="Bebidas")
    created = (await client.post(URL, json=item_payload(), headers=as_admin)).json()["data"]

    response = await client.patch(f"{URL}/{created['id']}", json={"group_id": str(other.id)}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "CATEGORY_NOT_IN_GROUP")
    item = await db_session.get(InventoryItem, uuid.UUID(created["id"]))
    await db_session.refresh(item)
    assert item.group_id == groups["g1"].id


async def test_change_group_and_clear_the_category(client, as_admin, created_item, make_item_group):
    """Inventory 47 · case 11."""
    other = await make_item_group(name="Bebidas")

    response = await client.patch(
        f"{URL}/{created_item['id']}", json={"group_id": str(other.id), "category_id": None}, headers=as_admin
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["group"]["id"], data["category"]) == (str(other.id), None)


async def test_change_to_a_category_out_of_the_current_group(client, as_admin, created_item, groups):
    """Inventory 47 · case 12."""
    response = await client.patch(
        f"{URL}/{created_item['id']}", json={"category_id": str(groups["graos"].id)}, headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (422, "CATEGORY_NOT_IN_GROUP")


async def test_clear_the_category(client, as_admin, created_item, category_a, company_a, audit_rows):
    """Inventory 47 · case 13 (D2)."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"category_id": None}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["category"] is None
    [update] = [row for row in await audit_rows(company_a) if row.action == "update"]
    assert update.changes == {"category_id": {"from": str(category_a.id), "to": None}}


async def test_change_to_a_group_of_another_company(client, as_admin, created_item, group_b):
    """Inventory 47 · case 15."""
    response = await client.patch(f"{URL}/{created_item['id']}", json={"group_id": str(group_b.id)}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "GROUP_NOT_FOUND")


@pytest.fixture
async def semi_item(make_item, make_category, make_item_group, link_group_category):
    system = await make_item_group(name="Produção", is_system=True)
    semi = await make_category(name="Semi-preparados")
    await link_group_category(system, semi)
    return await make_item(name="Molho", kind="semi_prepared", group=system, category=semi)


async def test_produced_item_group_and_category_are_locked(
    client, as_admin, semi_item, groups, company_a, audit_rows
):
    """Inventory 47 · case 16 (decision 10)."""
    url = f"{URL}/{semi_item.id}"

    group = await client.patch(url, json={"group_id": str(groups["g2"].id)}, headers=as_admin)
    category = await client.patch(url, json={"category_id": str(groups["graos"].id)}, headers=as_admin)
    same = await client.patch(
        url, json={"group_id": str(semi_item.group_id), "category_id": str(semi_item.category_id)}, headers=as_admin
    )

    assert (group.status_code, error(group)["code"], error(group)["field"]) == (
        409, "SEMI_PREPARED_MANAGED_BY_RECIPE", "group_id",
    )  # fmt: skip
    assert (category.status_code, error(category)["field"]) == (409, "category_id")
    assert same.status_code == 200
    assert await audit_rows(company_a) == []


async def test_lost_group_race_becomes_404(client, as_admin, item_payload, make_item_group, monkeypatch, db_session):
    """Inventory 47 · case 18: the group is gone between the check and the INSERT (the FK decides)."""
    from types import SimpleNamespace

    ghost = uuid.uuid4()

    async def found(*args, **kwargs):
        return SimpleNamespace(id=ghost)

    monkeypatch.setattr(repository, "get_group", found)
    response = await client.post(URL, json=item_payload(group_id=str(ghost), category_id=None), headers=as_admin)

    assert response.status_code == 404
    assert (error(response)["code"], error(response)["field"]) == ("GROUP_NOT_FOUND", "group_id")


# --- outputs (§10.2) ---------------------------------------------------------------------------


@pytest.fixture
async def no_category(make_item, add_balance, group_a):
    item = await make_item(name="Sem categoria", category_id=None)
    await add_balance(item, 1000)
    return item


@pytest.mark.parametrize("role", ["admin", "cook"])
async def test_item_without_category_in_detail_and_list(client, headers_of, no_category, group_a, role):
    """Inventory 47 · case 19."""
    headers = headers_of[role]
    detail = (await client.get(f"{URL}/{no_category.id}", headers=headers)).json()["data"]
    [listed] = (await client.get(URL, params={"search": "sem categoria"}, headers=headers)).json()["data"]

    for data in (detail, listed):
        assert data["category"] is None
        assert data["group"] == {"id": str(group_a.id), "name": "Mercearia", "is_system": False}


async def test_ledger_and_lots_of_an_item_without_category(
    client, as_admin, make_item, make_lot, make_item_group, add_movement, no_category
):
    """Inventory 47 · case 20: the item is still there, with the group's name as its category."""
    movements = (await client.get("/api/v1/inventory/movements", headers=as_admin)).json()["data"]
    assert [row["item"]["category_name"] for row in movements if row["item"]["id"] == str(no_category.id)] == ["Mercearia"]

    system = await make_item_group(name="Produção", is_system=True)
    semi = await make_item(name="Caldo", kind="semi_prepared", group=system, category_id=None)
    await make_lot(semi, code="L-0001", quantity="1000")
    lots = (await client.get("/api/v1/inventory/lots", headers=as_admin)).json()["data"]
    [lot] = [row for row in lots if row["item"]["id"] == str(semi.id)]
    assert lot["item"]["category_name"] == "Produção"


async def test_public_category_falls_back_to_the_group_name(db_session, admin_a, company_a, no_category):
    """Inventory 47 · case 21 (decision 8)."""
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")

    info = (await get_stock_items(db_session, ctx, [no_category.id]))[no_category.id]

    assert info.category == "Mercearia"


async def test_sales_options_use_the_group_name(client, as_admin, make_item):
    """Inventory 47 · case 22 (D9)."""
    await make_item(name="Refrigerante", category_id=None, is_resale=True, base_unit="un", unit="un")

    response = await client.get("/api/v1/sales/options/products", params={"search": "refri"}, headers=as_admin)

    assert response.status_code == 200
    [item] = response.json()["data"]["resale_items"]
    assert item["category"] == "Mercearia"


async def test_count_lists_keep_the_item_without_category(db_session, company_a, make_item, make_category, group_a):
    """Inventory 47 · case 23 (D7): ordered by the category name, or by the group's."""
    zebra = await make_category(name="Zebra")
    with_secos = await make_item(name="Arroz")  # Secos
    with_zebra = await make_item(name="Bacon", category=zebra)
    without = await make_item(name="Caju", category_id=None)  # sorts as "Mercearia"

    countable = await repository.list_countable_item_ids(db_session, company_id=company_a.id, limit=100)
    active = await repository.list_active_item_ids(db_session, company_id=company_a.id, category_ids=None, limit=100)
    by_category = await repository.list_active_item_ids(
        db_session, company_id=company_a.id, category_ids=[zebra.id], limit=100
    )

    assert countable == active == [without.id, with_secos.id, with_zebra.id]
    assert by_category == [with_zebra.id]


async def test_history_shows_the_group_change(client, as_admin, created_item, groups):
    """Inventory 47 · case 24 (decision 25)."""
    await client.patch(f"{URL}/{created_item['id']}", json={"group_id": str(groups["g2"].id)}, headers=as_admin)

    history = (await client.get(f"{URL}/{created_item['id']}/history", headers=as_admin)).json()["data"]

    updates = [entry["changes"] for entry in history if entry["action"] == "update"]
    assert updates == [{"group_id": {"from": str(groups["g1"].id), "to": str(groups["g2"].id)}}]


# --- filter and summary (§10.3) ----------------------------------------------------------------


@pytest.fixture
async def spread(make_item, groups, add_balance):
    """Arroz and Feijão in G1 (Feijão below the minimum), Alface and Inativo in G2."""
    g1, g2 = groups["g1"], groups["g2"]
    items = {
        "Arroz": await make_item(name="Arroz", group=g1),
        "Feijão": await make_item(name="Feijão", group=g1),
        "Alface": await make_item(name="Alface", group=g2, kind="semi_prepared"),
        "Inativo": await make_item(name="Inativo", group=g2, is_active=False),
    }
    await add_balance(items["Arroz"], 10000)
    await add_balance(items["Feijão"], 1000)
    await add_balance(items["Alface"], 10000)
    return items


def _names(response) -> list[str]:
    return [row["name"] for row in response.json()["data"]]


async def test_filter_by_one_and_by_two_groups(client, as_admin, spread, groups):
    """Inventory 47 · cases 25 and 26."""
    one = await client.get(URL, params={"group_id": str(groups["g1"].id)}, headers=as_admin)
    two = await client.get(URL, params=[("group_id", str(groups["g1"].id)), ("group_id", str(groups["g2"].id))], headers=as_admin)

    assert _names(one) == ["Arroz", "Feijão"]
    assert _names(two) == ["Alface", "Arroz", "Feijão"]


async def test_filter_by_a_group_of_another_company_or_missing(client, as_admin, spread, group_b):
    """Inventory 47 · case 27."""
    for group_id in (group_b.id, uuid.uuid4()):
        response = await client.get(URL, params={"group_id": str(group_id)}, headers=as_admin)
        assert (response.status_code, _names(response)) == (200, [])


async def test_filter_refuses_too_many_or_invalid_ids(client, as_admin):
    """Inventory 47 · case 28 (D8)."""
    many = await client.get(URL, params=[("group_id", str(uuid.uuid4())) for _ in range(101)], headers=as_admin)
    invalid = await client.get(URL, params={"group_id": "abc"}, headers=as_admin)
    summary = await client.get(f"{URL}/summary", params={"group_id": "abc"}, headers=as_admin)

    assert (many.status_code, invalid.status_code, summary.status_code) == (422, 422, 422)


async def test_group_filter_with_category_and_kind(client, as_admin, spread, groups):
    """Inventory 47 · case 29."""
    g2 = str(groups["g2"].id)

    kind = await client.get(URL, params={"group_id": g2, "kind": "semi_prepared"}, headers=as_admin)
    category = await client.get(URL, params={"group_id": g2, "category_id": str(groups["graos"].id)}, headers=as_admin)

    assert _names(kind) == ["Alface"]
    assert _names(category) == []  # the items of G2 are in Secos


@pytest.mark.parametrize("role", ["admin", "stockist"])
async def test_summary_follows_the_group(client, headers_of, spread, groups, make_item, role):
    """Inventory 47 · case 30. The cook does not read the summary (count decision 122): Revision 1."""
    await make_item(name="Pendente", group=groups["g1"], min_stock=None, max_stock=None)

    data = (await client.get(f"{URL}/summary", params={"group_id": str(groups["g1"].id)}, headers=headers_of[role])).json()["data"]

    assert (data["active_items"], data["below_minimum"], data["pending_limits"]) == (3, 1, 1)
    assert data["total_stock_value"] == "110.00"


async def test_active_categories_follow_the_groups(client, as_admin, groups, make_category, link_group_category):
    """Inventory 47 · case 31 (D6): distinct, active and linked."""
    await link_group_category(groups["g2"], await make_category(name="Velha", is_active=False))

    async def count(*group_ids) -> int:
        params = [("group_id", str(group_id)) for group_id in group_ids]
        return (await client.get(f"{URL}/summary", params=params, headers=as_admin)).json()["data"]["active_categories"]

    assert await count() == 2  # Secos and Grãos; Folhas has no group, Velha is inactive
    assert await count(groups["g1"].id) == 1
    assert await count(groups["g1"].id, groups["g2"].id) == 2  # Secos once


async def test_summary_with_group_and_kind(client, as_admin, spread, groups):
    """Inventory 47 · case 32."""
    params = {"group_id": str(groups["g2"].id), "kind": "semi_prepared"}

    data = (await client.get(f"{URL}/summary", params=params, headers=as_admin)).json()["data"]

    assert data["active_items"] == 1


# --- produced item (§10.4) ---------------------------------------------------------------------


def _request(name: str) -> SemiPreparedRequest:
    return SemiPreparedRequest(
        name=name, unit=Unit.KG, min_stock=Decimal(1), max_stock=Decimal(10), initial_quantity=Decimal(0), unit_cost=None,
        category_name="Semi-preparados",
    )


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


async def _group_audits(audit_rows, company) -> list:
    return [row for row in await audit_rows(company) if row.entity_type == "group"]


async def test_first_produced_item_creates_the_system_group(db_session, ctx, company_a, audit_rows):
    """Inventory 47 · cases 33 and 34."""
    first = await create_semi_prepared(db_session, ctx, _request("Molho"))
    second = await create_semi_prepared(db_session, ctx, _request("Caldo"))

    items = [await db_session.get(InventoryItem, info.id) for info in (first, second)]
    assert items[0].group_id == items[1].group_id
    group = await repository.get_system_group(db_session, company_id=company_a.id)
    assert (group.name, group.is_system) == ("Produção", True)
    assert await repository.is_category_linked(
        db_session, company_id=company_a.id, group_id=group.id, category_id=items[0].category_id
    )
    audits = await _group_audits(audit_rows, company_a)
    assert sorted((row.action, row.entity_id) for row in audits) == sorted(
        [("create", group.id), ("update", group.id)]
    )  # none for the second item
    assert next(row for row in audits if row.action == "update").changes == {
        "category": {"from": None, "to": "Semi-preparados"}
    }


async def test_system_group_goes_past_the_limit(db_session, ctx, company_a, make_item_group):
    """Inventory 47 · case 35."""
    for index in range(10):
        await make_item_group(name=f"Grupo {index}")

    await create_semi_prepared(db_session, ctx, _request("Molho"))

    assert await repository.count_groups(db_session, company_id=company_a.id) == 11


async def test_system_link_goes_past_fifteen_categories(
    db_session, ctx, company_a, make_item_group, make_category, link_group_category
):
    """Inventory 47 · case 37 (D4)."""
    system = await make_item_group(name="Produção", is_system=True)
    for index in range(15):
        await link_group_category(system, await make_category(name=f"Categoria {index}"))

    await create_semi_prepared(db_session, ctx, _request("Molho"))

    assert await repository.count_group_categories(db_session, company_id=company_a.id, group_id=system.id) == 16


# --- isolation and roles (§10.6) ---------------------------------------------------------------


async def test_category_of_another_company_with_a_group_of_ours(
    client, as_admin, item_payload, make_category, company_b, group_b, link_group_category
):
    """Inventory 47 · case 48."""
    category_b = await make_category(company_b, name="Carnes")
    await link_group_category(group_b, category_b)

    response = await client.post(URL, json=item_payload(category_id=str(category_b.id)), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "CATEGORY_NOT_FOUND")


async def test_edit_an_item_of_another_company(client, as_admin, make_item, company_b, group_a, make_category):
    """Inventory 47 · case 49."""
    other = await make_item(company_b, await make_category(company_b, name="Secos"), name="Outro")

    response = await client.patch(f"{URL}/{other.id}", json={"group_id": str(group_a.id)}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_filter_with_a_group_of_another_company(client, as_admin_b, spread, groups):
    """Inventory 47 · case 50."""
    response = await client.get(URL, params={"group_id": str(groups["g1"].id)}, headers=as_admin_b)

    assert (response.status_code, _names(response)) == (200, [])


async def test_cook_filters_by_group(client, as_cook, spread, groups):
    """Inventory 47 · case 51."""
    response = await client.get(URL, params={"group_id": str(groups["g1"].id)}, headers=as_cook)

    assert response.status_code == 200
    assert {row["group"]["id"] for row in response.json()["data"]} == {str(groups["g1"].id)}
    assert "stock" not in response.json()["data"][0]


async def test_links_are_read_by_company(db_session, company_a, company_b, groups):
    """Inventory 47 · §6.4: the FOR SHARE read of the link filters by company."""
    assert await repository.get_group_category_for_share(
        db_session, company_id=company_a.id, group_id=groups["g1"].id, category_id=groups["secos"].id
    )
    assert not await repository.get_group_category_for_share(
        db_session, company_id=company_b.id, group_id=groups["g1"].id, category_id=groups["secos"].id
    )
