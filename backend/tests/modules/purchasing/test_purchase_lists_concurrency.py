"""Writes on a purchase list under real concurrency (Purchasing 10 §10, case 45).

Real sessions and commits; the first request keeps the list locked for 0.3 s after reading it, so the second
one always arrives while the first transaction is still open (the pattern of test_purchases_concurrency.py)."""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.modules.purchasing.database import repository
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_list_helpers import LISTS, body
from tests.modules.stock_count.conftest import committed_item

pytestmark = pytest.mark.anyio


def slow_first_locked_read(monkeypatch) -> None:
    """The first call of repository.get_purchase_list that takes a lock sleeps 0.3 s after reading."""
    original = repository.get_purchase_list
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        result = await original(*args, **kwargs)
        if kwargs.get("lock") or kwargs.get("exclusive"):
            calls += 1
            if calls == 1:
                await asyncio.sleep(0.3)
        return result

    monkeypatch.setattr(repository, "get_purchase_list", slow)


async def _race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.wait_for(asyncio.gather(one, two), timeout=30)


async def _list(company_data) -> dict:
    item = await committed_item(company_data, "Farinha concorrente")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(LISTS, json=body(item), headers=company_data["admin"])
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def test_two_patches_with_the_same_token_make_one_200_and_one_409(committed_purchasing_company, monkeypatch):
    """Case 45."""
    data = await _list(committed_purchasing_company)
    slow_first_locked_read(monkeypatch)
    headers = committed_purchasing_company["admin"]

    async def edit(client):
        return await client.patch(
            f"{LISTS}/{data['id']}", json={"expected_updated_at": data["updated_at"], "name": "Outro nome"}, headers=headers
        )

    responses = await _race(edit, edit)

    assert sorted(response.status_code for response in responses) == [200, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert error(loser)["code"] == "PURCHASE_LIST_CHANGED"


async def test_a_patch_and_a_delete_together_have_one_winner_and_no_500(committed_purchasing_company, monkeypatch):
    data = await _list(committed_purchasing_company)
    slow_first_locked_read(monkeypatch)
    headers = committed_purchasing_company["admin"]

    async def edit(client):
        return await client.patch(
            f"{LISTS}/{data['id']}", json={"expected_updated_at": data["updated_at"], "name": "Outro nome"}, headers=headers
        )

    async def remove(client):
        return await client.delete(f"{LISTS}/{data['id']}", headers=headers)

    responses = await _race(edit, remove)

    assert all(response.status_code < 500 for response in responses)
    assert sorted(response.status_code for response in responses) in ([200, 204], [204, 404])
