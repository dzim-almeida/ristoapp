"""Edit a group and its status (Stock-Count 02 §10)."""

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import InventoryItem
from tests.modules.stock_count.conftest import error
from tests.modules.stock_count.test_groups_api.helpers import GROUPS_URL, body, create, items  # noqa: F401


pytestmark = pytest.mark.anyio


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
