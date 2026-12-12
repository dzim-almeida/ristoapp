"""Item groups under real concurrency (Inventory 46 §6.6; cases 53, 57, 58 and 59).

Real sessions and commits; the first request keeps its critical read open for 0.3 s, so the
second one always arrives while the first transaction is still open.
"""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, update

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryGroup,
    InventoryGroupCategory,
    InventoryItem,
)
from tests.modules.inventory.conftest import (
    error,
    insert_category,
    insert_group,
    insert_link,
)

pytestmark = pytest.mark.anyio

BASE = "/api/v1/inventory/groups"


def slow_first_call(monkeypatch, name: str) -> None:
    """The first call of repository.<name> sleeps 0.3 s after reading."""
    original = getattr(repository, name)
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        result = await original(*args, **kwargs)
        calls += 1
        if calls == 1:
            await asyncio.sleep(0.3)
        return result

    monkeypatch.setattr(repository, name, slow)


async def _race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.wait_for(asyncio.gather(one, two), timeout=30)


async def _seed(committed_company, *, groups: int = 0):
    company, admin_id = committed_company["company"], committed_company["admin_id"]
    async with committed_company["factory"]() as session:
        created = [await insert_group(session, company, admin_id, name=f"Grupo {index}") for index in range(groups)]
        await session.commit()
    return created


async def _count(committed_company, model, **where) -> int:
    async with committed_company["factory"]() as session:
        return await session.scalar(select(func.count()).select_from(model).filter_by(**where))


def _create(name: str, headers):
    return lambda client: client.post(BASE, json={"name": name}, headers=headers)


async def test_two_creations_with_nine_groups_respect_the_limit(committed_company, monkeypatch):
    """Inventory 46 · case 57."""
    await _seed(committed_company, groups=9)
    slow_first_call(monkeypatch, "count_groups")
    admin = committed_company["admin"]

    responses = await _race(_create("Bebidas", admin), _create("Carnes", admin))

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert "GROUP_LIMIT_REACHED" in [error(r)["code"] for r in responses if r.status_code == 409]
    assert await _count(committed_company, InventoryGroup, company_id=committed_company["company"].id) == 10


async def test_two_links_with_fourteen_categories_respect_the_limit(committed_company, monkeypatch):
    """Inventory 46 · case 58."""
    company, admin_id = committed_company["company"], committed_company["admin_id"]
    async with committed_company["factory"]() as session:
        group = await insert_group(session, company, admin_id, name="Hortifrúti")
        for index in range(14):
            await insert_link(session, group, await insert_category(session, company, admin_id, name=f"Cat {index}"))
        free = [await insert_category(session, company, admin_id, name=name) for name in ("Folhas", "Frutas")]
        await session.commit()
    slow_first_call(monkeypatch, "count_group_categories")
    admin = committed_company["admin"]

    def link(category):
        return lambda client: client.post(
            f"{BASE}/{group.id}/categories", json={"category_id": str(category.id)}, headers=admin
        )

    responses = await _race(link(free[0]), link(free[1]))

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert "GROUP_CATEGORY_LIMIT_REACHED" in [error(r)["code"] for r in responses if r.status_code == 409]
    assert await _count(committed_company, InventoryGroupCategory, group_id=group.id) == 15


async def test_two_creations_with_the_same_name_keep_one_group(committed_company, monkeypatch):
    """Inventory 46 · case 59."""
    slow_first_call(monkeypatch, "find_group_by_normalized_name")
    admin = committed_company["admin"]

    responses = await _race(_create("Bebidas", admin), _create("bebidas", admin))

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert "GROUP_NAME_ALREADY_EXISTS" in [error(r)["code"] for r in responses if r.status_code == 409]
    assert await _count(committed_company, InventoryGroup, company_id=committed_company["company"].id) == 1


async def test_unlink_counts_after_the_delete(committed_company, monkeypatch):
    """Inventory 46 · case 53. Another connection commits an item of G1 with Molhos between the
    DELETE of the link and the count. It moves an item already in G1 to Molhos: inserting a new
    item would wait for the group lock held by the unlink (FOR UPDATE × the foreign key's
    FOR KEY SHARE), while an update that keeps group_id does not touch the group row."""
    company, admin_id, factory = committed_company["company"], committed_company["admin_id"], committed_company["factory"]
    async with factory() as session:
        group = await insert_group(session, company, admin_id, name="G1")
        molhos = await insert_category(session, company, admin_id, name="Molhos")
        await insert_link(session, group, molhos)
        item = InventoryItem(
            company_id=company.id, created_by=admin_id, category_id=committed_company["category"].id,
            group_id=group.id, name="Molho base", normalized_name="molho base", base_unit="g", unit="kg",
        )  # fmt: skip
        session.add(item)
        await session.commit()
    original = repository.delete_group_category

    async def delete_then_write(*args, **kwargs):
        deleted = await original(*args, **kwargs)
        async with factory() as other:
            await other.execute(update(InventoryItem).where(InventoryItem.id == item.id).values(category_id=molhos.id))
            await other.commit()
        return deleted

    monkeypatch.setattr(repository, "delete_group_category", delete_then_write)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await asyncio.wait_for(
            client.delete(f"{BASE}/{group.id}/categories/{molhos.id}", headers=committed_company["admin"]), timeout=30
        )

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_IN_USE_IN_GROUP"
    assert await _count(committed_company, InventoryGroupCategory, group_id=group.id) == 1
