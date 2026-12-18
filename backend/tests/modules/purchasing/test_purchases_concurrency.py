"""Writes on a purchase under real concurrency (Purchasing 02 §10, cases 59 to 62).

Real sessions and commits; the first request keeps the purchase locked for 0.3 s after reading it, so
the second one always arrives while the first transaction is still open.
"""

import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import Purchase, PurchaseItem
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE, line
from tests.modules.stock_count.conftest import committed_item

pytestmark = pytest.mark.anyio


def slow_first_call(monkeypatch, name: str, *, only_locked: bool = False) -> None:
    """The first call of repository.<name> sleeps 0.3 s after reading (holding the lock it took)."""
    original = getattr(repository, name)
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        result = await original(*args, **kwargs)
        if not only_locked or kwargs.get("lock"):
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


async def _draft(company_data, *, with_item: bool = True) -> dict:
    """A draft of the committed company, with one line when asked."""
    item = await committed_item(company_data, f"Farinha {uuid.uuid4().hex[:6]}") if with_item else None
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        body = {"name": "Compra", **({"items": [line(item)]} if item else {})}
        response = await client.post(BASE, json=body, headers=company_data["admin"])
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def test_two_patches_with_the_same_token_make_one_200_and_one_409(committed_purchasing_company, monkeypatch):
    """Case 59."""
    data = await _draft(committed_purchasing_company, with_item=False)
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)
    headers = committed_purchasing_company["admin"]

    async def edit(client):
        return await client.patch(
            f"{BASE}/{data['id']}", json={"expected_updated_at": data["updated_at"], "name": "Outro nome"}, headers=headers
        )

    responses = await _race(edit, edit)

    assert sorted(response.status_code for response in responses) == [200, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert error(loser)["code"] == "PURCHASE_CHANGED"


@pytest.mark.parametrize("edit_first", [True, False])
async def test_patch_and_confirm_together_have_one_winner_and_no_500(committed_purchasing_company, monkeypatch, edit_first):
    """Case 60."""
    data = await _draft(committed_purchasing_company)
    slow_first_call(monkeypatch, "get_purchase", only_locked=True)
    headers = committed_purchasing_company["admin"]
    stamp = {"expected_updated_at": data["updated_at"]}

    async def edit(client):
        return await client.patch(f"{BASE}/{data['id']}", json=stamp | {"name": "Outro nome"}, headers=headers)

    async def place(client):
        return await client.post(f"{BASE}/{data['id']}/confirm", json=stamp, headers=headers)

    responses = await (_race(edit, place) if edit_first else _race(place, edit))

    assert sorted(response.status_code for response in responses) == [200, 409]
    loser = next(response for response in responses if response.status_code == 409)
    assert error(loser)["code"] in {"PURCHASE_CHANGED", "PURCHASE_NOT_DRAFT"}


async def test_confirm_and_discard_together_are_serialized(committed_purchasing_company, monkeypatch):
    """Case 61: confirm then discard (409, ends placed) in one run, discard then confirm (404) in the other."""
    data = await _draft(committed_purchasing_company)
    headers = committed_purchasing_company["admin"]
    factory = committed_purchasing_company["factory"]
    stamp = {"expected_updated_at": data["updated_at"]}

    async def place(client):
        return await client.post(f"{BASE}/{data['id']}/confirm", json=stamp, headers=headers)

    async def discard(client):
        return await client.delete(f"{BASE}/{data['id']}", headers=headers)

    with monkeypatch.context() as patched:
        slow_first_call(patched, "get_purchase", only_locked=True)
        placed, refused = await _race(place, discard)
    assert (placed.status_code, refused.status_code, error(refused)["code"]) == (200, 409, "PURCHASE_NOT_DRAFT")
    async with factory() as session:
        assert await session.scalar(select(Purchase.status)) == "placed"

    second = await _draft(committed_purchasing_company)
    stamp = {"expected_updated_at": second["updated_at"]}

    async def place_second(client):
        return await client.post(f"{BASE}/{second['id']}/confirm", json=stamp, headers=headers)

    async def discard_second(client):
        return await client.delete(f"{BASE}/{second['id']}", headers=headers)

    with monkeypatch.context() as patched:
        slow_first_call(patched, "get_purchase", only_locked=True)
        discarded, gone = await _race(discard_second, place_second)
    assert (discarded.status_code, gone.status_code, error(gone)["code"]) == (204, 404, "PURCHASE_NOT_FOUND")
    async with factory() as session:
        assert await session.scalar(select(func.count()).select_from(PurchaseItem).where(PurchaseItem.purchase_id == second["id"])) == 0


async def test_two_creations_together_get_distinct_consecutive_codes(committed_purchasing_company, monkeypatch):
    """Case 62."""
    slow_first_call(monkeypatch, "next_code_number")
    headers = committed_purchasing_company["admin"]

    async def create(client):
        return await client.post(BASE, json={"name": "Compra"}, headers=headers)

    responses = await _race(create, create)

    assert [response.status_code for response in responses] == [201, 201]
    assert sorted(response.json()["data"]["code"] for response in responses) == ["CP-0001", "CP-0002"]
