"""Concurrency, all-or-nothing writes, hidden fields, cache and tenant isolation of the groups
(Stock-Count 02 §10)."""

import asyncio
import uuid

import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import StockCountGroup
from tests.modules.stock_count.conftest import committed_item, error
from tests.modules.stock_count.test_groups_api.helpers import GROUPS_URL, body, create, items  # noqa: F401


pytestmark = pytest.mark.anyio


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
