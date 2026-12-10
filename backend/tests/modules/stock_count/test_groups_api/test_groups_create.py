"""Create a group: name, items, the company limit and roles (Stock-Count 02 §10)."""

import uuid

import pytest

from tests.modules.stock_count.conftest import error
from tests.modules.stock_count.test_groups_api.helpers import GROUPS_URL, body, create, items  # noqa: F401


pytestmark = pytest.mark.anyio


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
