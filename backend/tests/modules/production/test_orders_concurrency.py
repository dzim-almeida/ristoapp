"""Two openings that compete for the same free stock (Production 01 · case 24).

Real sessions and commits; each reservation pauses 0.2 s right after reading the reserved
stock, so without the item lock both would see 50 kg free.
"""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.inventory.database import repository as inventory_repository
from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL, seed_committed_molho, selection

pytestmark = pytest.mark.anyio


@pytest.fixture
def slow_reserved_read(monkeypatch):
    original = inventory_repository.reserved_by_item

    async def slow(*args, **kwargs):
        reserved = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return reserved

    monkeypatch.setattr(inventory_repository, "reserved_by_item", slow)


async def test_two_openings_never_share_the_free_stock(committed_production_company, slow_reserved_read):
    setup = committed_production_company
    molho = await seed_committed_molho(setup)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        responses = await asyncio.gather(
            client.post(ORDERS_URL, json=selection((molho, "15")), headers=setup["admin"]),
            client.post(ORDERS_URL, json=selection((molho, "12")), headers=setup["cook"]),
        )

    assert sorted(response.status_code for response in responses) == [201, 409]
    refused = next(response for response in responses if response.status_code == 409)
    assert refused.json()["error"]["code"] == "INSUFFICIENT_FREE_STOCK"
    async with setup["factory"]() as session:
        in_company = ProductionOrder.company_id == setup["company"].id
        numbers = list(await session.scalars(select(ProductionOrder.code_number).where(in_company)))
    assert len(numbers) == len(set(numbers)) == 1
