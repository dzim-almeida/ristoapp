"""Shortfall resolutions under real concurrency (Sales 07 §10, cases 23 to 25).

Real sessions and commits (committed_sales_company); each balance read pauses 0.2 s.
"""

import asyncio
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database.model import StockMovement
from src.modules.sales.database.model import SalePosting, SalePostingLine
from tests.modules.inventory.test_sale_ledger_concurrency import _raw_item, slow_balance_read  # noqa: F401
from tests.modules.sales.conftest import SALES_URL, manual_body, recipe_line
from tests.modules.sales.test_sales_confirm_concurrency import _recipe

pytestmark = pytest.mark.anyio

RESOLVE = f"{SALES_URL}/shortfalls/resolve"


async def _shortfall(company_data, item, grams: int) -> None:
    """A confirmed posting whose line of `item` misses `grams`."""
    company, admin_id = company_data["company"], company_data["admin_id"]
    today = datetime.now(UTC).date()
    async with company_data["factory"]() as session:
        posting = SalePosting(
            company_id=company.id, created_by=admin_id, code_year=1999, code_number=1, status="confirmed", source="manual",
            period_start=today, period_end=today, created_by_name="Admin C", total_units=Decimal(1), covered_units=Decimal(1),
        )  # fmt: skip
        session.add(posting)
        await session.flush()
        session.add(
            SalePostingLine(
                company_id=company.id, posting_id=posting.id, item_id=item.id, item_name=item.name, requested=Decimal(grams),
                posted=Decimal(0), shortfall=Decimal(grams), balance_after=Decimal(0), shortfall_reason="NO_STOCK", total_value=Decimal("0.00"),
            )  # fmt: skip
        )
        await session.commit()


async def _sales_total(company_data, item) -> Decimal:
    async with company_data["factory"]() as session:
        return -await session.scalar(
            select(func.coalesce(func.sum(StockMovement.quantity), 0)).where(
                StockMovement.item_id == item.id, StockMovement.movement_type == "sale_consumption"
            )
        )


async def test_two_resolutions_of_the_same_item(committed_sales_company, slow_balance_read):
    """Case 23: the stock covers the whole shortfall, so only the line lock keeps the second
    resolution from writing it off again."""
    company = committed_sales_company
    flour = await _raw_item(company, "Farinha", grams=2000)
    await _shortfall(company, flour, 500)
    body = {"item_id": str(flour.id)}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        responses = await asyncio.gather(*(http.post(RESOLVE, json=body, headers=company["admin"]) for _ in range(2)))

    statuses = sorted(r.status_code for r in responses)
    assert statuses[0] == 200 and statuses[1] in (404, 409), [r.text for r in responses]
    assert await _sales_total(company, flour) == Decimal(500)
    async with company["factory"]() as session:
        resolved = await session.scalar(select(SalePostingLine.resolved_quantity).where(SalePostingLine.item_id == flour.id))
    assert resolved == Decimal(500)


async def test_a_resolution_and_a_manual_saida(committed_sales_company, slow_balance_read):
    """Case 24."""
    company = committed_sales_company
    flour = await _raw_item(company, "Farinha", grams=1000)
    await _shortfall(company, flour, 800)
    saida = {"movement_type": "production_use", "item_id": str(flour.id), "quantity": "0.8", "unit": "kg", "reason": "Uso"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        resolution, manual = await asyncio.gather(
            http.post(RESOLVE, json={"item_id": str(flour.id)}, headers=company["admin"]),
            http.post("/api/v1/inventory/movements", json=saida, headers=company["admin"]),
        )

    assert resolution.status_code in (200, 409) and manual.status_code in (201, 409), (resolution.text, manual.text)
    taken = await _sales_total(company, flour) + (Decimal(800) if manual.status_code == 201 else Decimal(0))
    assert taken <= Decimal(1000)


async def test_a_resolution_and_a_confirmation(committed_sales_company, slow_balance_read):
    """Case 25."""
    company = committed_sales_company
    flour = await _raw_item(company, "Farinha", grams=1000)
    cheese = await _raw_item(company, "Queijo", grams=1000)
    await _shortfall(company, flour, 500)
    recipe = await _recipe(company, "Pizza", [(cheese, 100), (flour, 100)])

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        resolution, posting = await asyncio.wait_for(
            asyncio.gather(
                http.post(RESOLVE, json={"item_id": str(flour.id)}, headers=company["admin"]),
                http.post(f"{SALES_URL}/postings", json=manual_body(recipe_line(recipe, "3")), headers=company["admin"]),
            ),
            timeout=30,
        )

    assert (resolution.status_code, posting.status_code) == (200, 201), (resolution.text, posting.text)
    assert await _sales_total(company, flour) == Decimal(800)
    assert await _sales_total(company, cheese) == Decimal(300)
