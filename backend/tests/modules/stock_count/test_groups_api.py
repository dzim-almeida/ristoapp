"""Groups of items (Stock-Count 02 §10, cases 01 to 36)."""

import asyncio
import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem
from src.modules.stock_count.database.model import StockCountGroup
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, committed_item, error

pytestmark = pytest.mark.anyio

GROUPS_URL = f"{STOCK_COUNT_URL}/groups"


@pytest.fixture
async def items(make_item):
    """Three active items of company A, in name order."""
    return [await make_item(name=name) for name in ("Arroz", "Feijão", "Milho")]


def body(items, name: str = "Câmara fria", **extra) -> dict:
    return {"name": name, "item_ids": [str(item.id) for item in items], **extra}


async def create(client, headers, payload) -> dict:
    response = await client.post(GROUPS_URL, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def test_admin_creates_a_group(client, as_admin, items):
    """Case 01."""
    data = await create(client, as_admin, body([items[2], items[0], items[1]], description="Freezer 1"))

    assert "code" not in data
    assert [item["name"] for item in data["items"]] == ["Milho", "Arroz", "Feijão"]
    assert [item["position"] for item in data["items"]] == [0, 1, 2]
    assert data["item_count"] == 3
    assert data["active_item_count"] == 3
    assert data["last_changed_by_name"] == "Admin A"
    assert data["routines"] == [] and data["routine_count"] == 0


async def test_groups_never_carry_a_code(client, as_admin, as_admin_b, items, make_item, company_b):
    """Case 02."""
    other = await make_item(company=company_b, name="Outro insumo")

    second = await create(client, as_admin, body(items, name="Secos"))
    first_b = await create(client, as_admin_b, body([other], name="Secos"))

    assert "code" not in second and "code" not in first_b


async def test_name_is_unique_regardless_of_case_and_accent(client, as_admin, items):
    """Case 03."""
    await create(client, as_admin, body(items, name="Câmara fria"))

    response = await client.post(GROUPS_URL, json=body(items, name="CAMARA FRIA"), headers=as_admin)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["field"]) == ("GROUP_NAME_TAKEN", "name")


async def test_the_same_name_in_another_company(client, as_admin, as_admin_b, items, make_item, company_b):
    """Case 04."""
    await create(client, as_admin, body(items))
    other = await make_item(company=company_b, name="Outro insumo")

    assert (await client.post(GROUPS_URL, json=body([other]), headers=as_admin_b)).status_code == 201


async def test_the_name_of_an_inactive_group_is_taken(client, as_admin, items):
    """Case 05."""
    group = await create(client, as_admin, body(items))
    await client.patch(f"{GROUPS_URL}/{group['id']}/status", json={"is_active": False}, headers=as_admin)

    response = await client.post(GROUPS_URL, json=body(items), headers=as_admin)

    assert error(response)["code"] == "GROUP_NAME_TAKEN"


@pytest.mark.parametrize("count", [0, 501])
async def test_item_list_size(client, as_admin, count):
    """Case 06."""
    response = await client.post(
        GROUPS_URL, json={"name": "Grande", "item_ids": [str(uuid.uuid4()) for _ in range(count)]}, headers=as_admin
    )

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_repeated_items_are_refused(client, as_admin, items):
    """Case 07."""
    response = await client.post(GROUPS_URL, json=body([items[0], items[0]]), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("GROUP_ITEM_DUPLICATED", "item_ids")


async def test_unknown_items_and_other_companies_items(client, as_admin, items, make_item, company_b):
    """Case 08."""
    other = await make_item(company=company_b, name="Outro insumo")

    unknown = await client.post(
        GROUPS_URL, json={"name": "X1", "item_ids": [str(uuid.uuid4())]}, headers=as_admin
    )
    foreign = await client.post(GROUPS_URL, json=body([other], name="X2"), headers=as_admin)

    assert error(unknown) == error(foreign)
    assert (unknown.status_code, error(unknown)["code"]) == (422, "GROUP_ITEM_NOT_FOUND")


async def test_inactive_items_are_refused_on_create(client, as_admin, items, make_item):
    """Case 09."""
    old = await make_item(name="Velho", is_active=False)

    response = await client.post(GROUPS_URL, json=body([items[0], old]), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "GROUP_ITEM_INACTIVE"
    assert "Velho" in error(response)["message"]


async def test_the_company_limit(client, as_admin, items, make_group):
    """Case 10."""
    for number in range(200):
        await make_group(f"G{number:03d}", items=[])

    response = await client.post(GROUPS_URL, json=body(items), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "GROUP_LIMIT_REACHED")


async def test_roles(client, as_stockist, as_cook, items):
    """Case 11."""
    stockist_writes = await client.post(GROUPS_URL, json=body(items), headers=as_stockist)
    cook_reads = await client.get(GROUPS_URL, headers=as_cook)

    assert (stockist_writes.status_code, error(stockist_writes)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (cook_reads.status_code, error(cook_reads)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(GROUPS_URL, headers=as_stockist)).status_code == 200


async def test_patch_of_the_name_only(client, as_admin, items):
    """Case 12."""
    group = await create(client, as_admin, body(items))

    response = await client.patch(f"{GROUPS_URL}/{group['id']}", json={"name": "Despensa"}, headers=as_admin)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["name"] == "Despensa"
    assert [item["item_id"] for item in data["items"]] == [item["item_id"] for item in group["items"]]


async def test_patch_reorders_and_removes(client, as_admin, items, db_session):
    """Case 13."""
    group = await create(client, as_admin, body(items))

    response = await client.patch(
        f"{GROUPS_URL}/{group['id']}", json={"item_ids": [str(items[2].id), str(items[0].id)]}, headers=as_admin
    )

    data = response.json()["data"]
    assert [(item["name"], item["position"]) for item in data["items"]] == [("Milho", 0), ("Arroz", 1)]
    assert data["item_count"] == 2
    assert await db_session.scalar(select(func.count()).where(InventoryItem.id == items[1].id)) == 1


async def test_an_inactive_item_blocks_saving_the_list_only(client, as_admin, items, db_session):
    """Case 14."""
    group = await create(client, as_admin, body(items))
    items[1].is_active = False
    await db_session.flush()
    url = f"{GROUPS_URL}/{group['id']}"

    kept = await client.patch(url, json={"item_ids": [str(item.id) for item in items]}, headers=as_admin)
    removed = await client.patch(url, json={"item_ids": [str(items[0].id), str(items[2].id)]}, headers=as_admin)

    assert (kept.status_code, error(kept)["code"]) == (422, "GROUP_ITEM_INACTIVE")
    assert removed.status_code == 200


async def test_name_only_patch_with_an_inactive_item_inside(client, as_admin, items, db_session):
    """Case 14 (third part: the inactive item is still linked)."""
    group = await create(client, as_admin, body(items))
    items[1].is_active = False
    await db_session.flush()

    response = await client.patch(f"{GROUPS_URL}/{group['id']}", json={"name": "Outro nome"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["active_item_count"] == 2


async def test_blank_description_clears_it(client, as_admin, items):
    """Case 15."""
    group = await create(client, as_admin, body(items, description="Freezer"))

    response = await client.patch(f"{GROUPS_URL}/{group['id']}", json={"description": ""}, headers=as_admin)

    assert response.json()["data"]["description"] is None


async def test_explicit_nulls_are_accepted(client, as_admin, items):
    """Case 15 (null instead of "": Pydantic learning of 2026-10-08)."""
    group = await create(client, as_admin, body(items, description="Freezer"))

    url = f"{GROUPS_URL}/{group['id']}"

    cleared = await client.patch(url, json={"description": None}, headers=as_admin)
    no_name = await client.patch(url, json={"name": None}, headers=as_admin)
    no_items = await client.patch(url, json={"item_ids": None}, headers=as_admin)

    assert cleared.json()["data"]["description"] is None
    assert (no_name.status_code, error(no_name)["code"]) == (422, "VALIDATION_ERROR")
    assert (no_items.status_code, error(no_items)["code"]) == (422, "VALIDATION_ERROR")


async def test_patch_of_another_company(client, as_admin_b, as_admin, items):
    """Case 16."""
    group = await create(client, as_admin, body(items))

    response = await client.patch(f"{GROUPS_URL}/{group['id']}", json={"name": "Meu"}, headers=as_admin_b)

    assert (response.status_code, error(response)["code"]) == (404, "GROUP_NOT_FOUND")


async def test_status_is_idempotent(client, as_admin, items):
    """Case 17."""
    group = await create(client, as_admin, body(items))
    url = f"{GROUPS_URL}/{group['id']}/status"

    answers = [
        await client.patch(url, json={"is_active": False}, headers=as_admin),
        await client.patch(url, json={"is_active": False}, headers=as_admin),
        await client.patch(url, json={"is_active": True}, headers=as_admin),
    ]

    assert [answer.status_code for answer in answers] == [200, 200, 200]
    assert [answer.json()["data"]["is_active"] for answer in answers] == [False, False, True]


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


async def test_simultaneous_creations_of_the_same_name(committed_stock_count_company):
    """Case 24."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    company = committed_stock_count_company
    item = await committed_item(company, "Arroz")
    payload = {"name": "Corrida", "item_ids": [str(item.id)]}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        answers = await asyncio.gather(
            client.post(GROUPS_URL, json=payload, headers=company["admin"]),
            client.post(GROUPS_URL, json=payload, headers=company["admin"]),
        )

    assert sorted(answer.status_code for answer in answers) == [201, 409]
    assert {error(answer)["code"] for answer in answers if answer.status_code == 409} == {"GROUP_NAME_TAKEN"}


async def test_simultaneous_creations_of_different_names(committed_stock_count_company):
    """Case 25 (groups have no code since Revision 1: both are created)."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    company = committed_stock_count_company
    item = await committed_item(company, "Feijão")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        answers = await asyncio.gather(
            client.post(GROUPS_URL, json={"name": "Um", "item_ids": [str(item.id)]}, headers=company["admin"]),
            client.post(GROUPS_URL, json={"name": "Dois", "item_ids": [str(item.id)]}, headers=company["admin"]),
        )

    assert [answer.status_code for answer in answers] == [201, 201]


async def test_a_link_that_fails_leaves_no_group(client, as_admin, items, db_session, monkeypatch, company_a):
    """Case 26: the item vanished between the check and the insert."""
    from src.modules.stock_count.services import groups

    async def no_check(*args, **kwargs):
        return None

    monkeypatch.setattr(groups, "_check_items", no_check)
    payload = {"name": "Sumiu", "item_ids": [str(items[0].id), str(uuid.uuid4())]}

    response = await client.post(GROUPS_URL, json=payload, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "GROUP_ITEM_NOT_FOUND")
    count = select(func.count()).select_from(StockCountGroup).where(StockCountGroup.company_id == company_a.id)
    assert await db_session.scalar(count) == 0


async def test_responses_hide_company_and_creator(client, as_admin, items):
    """Case 27."""
    data = await create(client, as_admin, body(items))
    listed = (await client.get(GROUPS_URL, headers=as_admin)).json()["data"][0]

    for payload in (data, listed):
        assert "company_id" not in payload and "created_by" not in payload


async def test_responses_are_not_cached(client, as_admin):
    """Case 28."""
    ok = await client.get(GROUPS_URL, headers=as_admin)
    missing = await client.get(f"{GROUPS_URL}/{uuid.uuid4()}", headers=as_admin)

    assert ok.headers["cache-control"] == missing.headers["cache-control"] == "no-store"
    assert missing.status_code == 404


async def test_options_is_not_read_as_an_id(client, as_admin):
    """Case 29."""
    assert (await client.get(f"{GROUPS_URL}/options", headers=as_admin)).status_code == 200


async def test_tenant_isolation(client, as_admin, as_admin_b, items):
    """Case 30."""
    group = await create(client, as_admin, body(items))
    url = f"{GROUPS_URL}/{group['id']}"

    answers = [
        await client.get(url, headers=as_admin_b),
        await client.patch(url, json={"name": "Grupo B"}, headers=as_admin_b),
        await client.patch(f"{url}/status", json={"is_active": False}, headers=as_admin_b),
    ]
    listed = await client.get(GROUPS_URL, headers=as_admin_b)
    options = await client.get(f"{GROUPS_URL}/options", headers=as_admin_b)

    assert [answer.status_code for answer in answers] == [404, 404, 404]
    assert listed.json()["data"] == [] and options.json()["data"] == []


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
