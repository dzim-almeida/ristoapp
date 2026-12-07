"""Two openings at once (Production 01 · case 24; Production 20): both open, with their own codes."""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL, seed_committed_molho, selection

pytestmark = pytest.mark.anyio


async def test_two_openings_take_their_own_codes(committed_production_company):
    setup = committed_production_company
    molho = await seed_committed_molho(setup)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        responses = await asyncio.gather(
            client.post(ORDERS_URL, json=selection((molho, "15")), headers=setup["admin"]),
            client.post(ORDERS_URL, json=selection((molho, "12")), headers=setup["admin"]),
        )

    assert sorted(response.status_code for response in responses) == [201, 201]
    async with setup["factory"]() as session:
        in_company = ProductionOrder.company_id == setup["company"].id
        numbers = list(await session.scalars(select(ProductionOrder.code_number).where(in_company)))
    assert sorted(numbers) == [1, 2]
