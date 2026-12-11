"""List, search, detail and options of the groups (Stock-Count 02 §10)."""

import uuid

import pytest

from src.modules.stock_count.database.model import StockCountGroup
from tests.modules.stock_count.conftest import error
from tests.modules.stock_count.test_groups_api.helpers import GROUPS_URL, body, create, items  # noqa: F401


pytestmark = pytest.mark.anyio


async def test_default_list_shows_active_first(client, as_admin, make_group):
    """Case 18."""
    await make_group("Bebidas", items=[])
    await make_group("Açougue", items=[], is_active=False)
    await make_group("Carnes", items=[])
    await make_group("Adega", items=[], is_active=False)

    response = await client.get(GROUPS_URL, headers=as_admin)

    assert [group["name"] for group in response.json()["data"]] == ["Bebidas", "Carnes", "Açougue", "Adega"]
    assert response.json()["meta"]["total_items"] == 4


async def test_status_filter(client, as_admin, make_group):
    """Case 19."""
    await make_group("Bebidas", items=[])
    await make_group("Açougue", items=[], is_active=False)

    active = await client.get(GROUPS_URL, params={"status": "active"}, headers=as_admin)
    inactive = await client.get(GROUPS_URL, params={"status": "inactive"}, headers=as_admin)

    assert [group["name"] for group in active.json()["data"]] == ["Bebidas"]
    assert [group["name"] for group in inactive.json()["data"]] == ["Açougue"]


async def test_search_by_name_description_and_item(client, as_admin, make_group, make_item):
    """Case 20."""
    cheese = await make_item(name="Queijo Muçarela")
    await make_group("Pizzaria", items=[])
    await make_group("Freezer", items=[], description="Itens de sobremesa")
    await make_group("Laticínios", items=[cheese])
    await make_group("Outro", items=[])

    async def names(search: str) -> list[str]:
        response = await client.get(GROUPS_URL, params={"search": search}, headers=as_admin)
        return [group["name"] for group in response.json()["data"]]

    assert await names("piz") == ["Pizzaria"]
    assert await names("sobremesa") == ["Freezer"]
    assert await names("mucarela") == ["Laticínios"]


async def test_pagination(client, as_admin, make_group):
    """Case 21."""
    for name in ("A", "B", "C"):
        await make_group(f"Grupo {name}", items=[])

    response = await client.get(GROUPS_URL, params={"page_size": 1, "page": 2}, headers=as_admin)

    assert response.json()["meta"] == {"page": 2, "page_size": 1, "total_items": 3, "total_pages": 3}
    assert [group["name"] for group in response.json()["data"]] == ["Grupo B"]


async def test_detail(client, as_admin, items, make_routine, db_session):
    """Case 22."""
    items[0].sku = "ARZ-01"
    await db_session.flush()
    group = await create(client, as_admin, body(items))
    items[1].is_active = False
    await db_session.flush()
    stored = await db_session.get(StockCountGroup, uuid.UUID(group["id"]))
    for name in ("Rotina B", "Rotina A", "Rotina C", "Rotina D"):
        await make_routine(name, groups=[stored])

    response = await client.get(f"{GROUPS_URL}/{group['id']}", headers=as_admin)

    data = response.json()["data"]
    assert data["active_item_count"] == 2 and data["item_count"] == 3
    assert data["items"][0] == {
        "item_id": str(items[0].id), "position": 0, "name": "Arroz", "sku": "ARZ-01", "category": "Secos",
        "kind": "raw", "unit": "kg", "is_active": True,
    }  # fmt: skip
    assert data["items"][1]["is_active"] is False
    assert [routine["name"] for routine in data["routines"]] == ["Rotina A", "Rotina B", "Rotina C", "Rotina D"]
    assert data["routine_count"] == 4
    assert data["last_changed_by_name"] == "Admin A"


async def test_options(client, as_stockist, make_group):
    """Case 23."""
    await make_group("Carnes", items=[])
    await make_group("Bebidas", items=[])
    await make_group("Adega", items=[], is_active=False)
    await make_group("Açougue", items=[])

    response = await client.get(f"{GROUPS_URL}/options", headers=as_stockist)

    assert [option["name"] for option in response.json()["data"]] == ["Açougue", "Bebidas", "Carnes"]

async def test_options_is_not_read_as_an_id(client, as_admin):
    """Case 29."""
    assert (await client.get(f"{GROUPS_URL}/options", headers=as_admin)).status_code == 200

async def test_category_filter(client, as_admin, make_group, make_item, make_category, company_b):
    """Case 31."""
    meats = await make_category(name="Carnes")
    empty = await make_category(name="Vazia")
    theirs = await make_category(company_b, name="Carnes")
    steak = await make_item(name="Alcatra", category=meats)
    await make_group("Grelha", items=[steak])
    await make_group("Freezer", items=[steak])
    await make_group("Secos")

    async def names(category) -> list[str]:
        response = await client.get(GROUPS_URL, params={"category_id": str(category.id)}, headers=as_admin)
        return [group["name"] for group in response.json()["data"]]

    assert await names(meats) == ["Freezer", "Grelha"]
    assert await names(empty) == []
    assert await names(theirs) == []


async def test_linked_routines(client, as_admin, make_group, make_routine):
    """Case 32."""
    two = await make_group("Dois")
    none = await make_group("Nenhuma")
    four = await make_group("Quatro")
    await make_routine("Semanal", groups=[two])
    await make_routine("Pausada", groups=[two], status="paused")
    for name in ("R1", "R2", "R3", "R4"):
        await make_routine(name, groups=[four])

    listed = {group["name"]: group for group in (await client.get(GROUPS_URL, headers=as_admin)).json()["data"]}
    detail = (await client.get(f"{GROUPS_URL}/{four.id}", headers=as_admin)).json()["data"]

    assert (listed["Dois"]["routine_count"], [r["name"] for r in listed["Dois"]["routines"]]) == (2, ["Pausada", "Semanal"])
    assert (listed["Nenhuma"]["routine_count"], listed["Nenhuma"]["routines"]) == (0, [])
    assert listed["Quatro"]["routine_count"] == 4 and len(listed["Quatro"]["routines"]) == 3
    assert [routine["name"] for routine in detail["routines"]] == ["R1", "R2", "R3", "R4"]
    assert none.id


async def test_last_changed_by_name(client, as_admin, items, db_session, company_a):
    """Case 33."""
    from tests.modules.team.conftest import bearer, create_member

    other, _ = await create_member(db_session, company_a, name="Marcos Silva", role="admin")
    as_other = bearer(other, company_a, "admin")
    group = await create(client, as_admin, body(items))
    url = f"{GROUPS_URL}/{group['id']}"

    renamed = await client.patch(url, json={"name": "Nova"}, headers=as_other)
    inactivated = await client.patch(f"{url}/status", json={"is_active": False}, headers=as_admin)
    repeated = await client.patch(f"{url}/status", json={"is_active": False}, headers=as_other)

    assert group["last_changed_by_name"] == "Admin A"
    assert renamed.json()["data"]["last_changed_by_name"] == "Marcos Silva"
    assert inactivated.json()["data"]["last_changed_by_name"] == "Admin A"
    assert repeated.json()["data"]["last_changed_by_name"] == "Admin A"


async def test_search_length(client, as_admin):
    """Case 34."""
    response = await client.get(GROUPS_URL, params={"search": "x" * 121}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_messages(client, as_admin, items, make_item):
    """Case 35."""
    await create(client, as_admin, body(items))
    old = await make_item(name="Velho", is_active=False)

    taken = await client.post(GROUPS_URL, json=body(items), headers=as_admin)
    inactive = await client.post(GROUPS_URL, json=body([old], name="Outro"), headers=as_admin)

    assert error(taken)["message"] == "Já existe um grupo com este nome. Escolha outro nome."
    assert error(inactive)["message"] == "Insumo inativo: remova Velho para salvar."


async def test_options_fields(client, as_admin, make_group, make_item):
    """Case 36."""
    await make_group("Carnes", items=[await make_item(name="A"), await make_item(name="B")], description="Freezer")

    [option] = (await client.get(f"{GROUPS_URL}/options", headers=as_admin)).json()["data"]

    assert set(option) == {"id", "name", "description", "item_count"}
    assert (option["description"], option["item_count"]) == ("Freezer", 2)
