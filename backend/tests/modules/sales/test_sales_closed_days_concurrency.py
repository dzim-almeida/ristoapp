"""Marking a day against confirming a sale on it, under real concurrency (Sales 26 §10, cases 18 to 20).

Real sessions and commits (committed_sales_company). Each case pauses one side at a known point and
only then sends the other, so the race always happens.
"""

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.sales.database import repository
from src.modules.sales.database.model import SaleClosedDay
from src.modules.sales.services import clock as sales_clock
from tests.modules.sales.conftest import SALES_URL, committed_raw_item, manual_body, recipe_line
from tests.modules.sales.test_sales_confirm_concurrency import _recipe

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/closed-days"
POSTINGS = f"{SALES_URL}/postings"
NOW = datetime(2026, 11, 20, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
DAY = NOW.date().replace(day=9)
MARK = {"start": DAY.isoformat(), "end": DAY.isoformat()}


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(sales_clock, "now_utc", lambda: NOW)


@pytest.fixture
async def sale(committed_sales_company) -> dict:
    """The company and a manual entry of one pizza on DAY."""
    flour = await committed_raw_item(committed_sales_company, "Farinha")
    recipe = await _recipe(committed_sales_company, "Pizza", [(flour, 300)])
    return {**committed_sales_company, "body": manual_body(recipe_line(recipe, "1"), start=DAY, end=DAY)}


@pytest.fixture
def pause(monkeypatch):
    """Make the first call of a repository function wait 0.3 s after it ran; the event says it got there."""

    def install(name: str) -> asyncio.Event:
        reached = asyncio.Event()
        original = getattr(repository, name)

        async def paused(*args, **kwargs):
            result = await original(*args, **kwargs)
            if not reached.is_set():
                reached.set()
                await asyncio.sleep(0.3)
            return result

        monkeypatch.setattr(repository, name, paused)
        return reached

    return install


def _client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def _rows(company_data) -> list[SaleClosedDay]:
    async with company_data["factory"]() as session:
        stmt = select(SaleClosedDay).where(SaleClosedDay.company_id == company_data["company"].id)
        return list(await session.scalars(stmt))


async def _race(http, first, reached: asyncio.Event, second) -> tuple:
    started = asyncio.create_task(first(http))
    await asyncio.wait_for(reached.wait(), timeout=10)
    late = await asyncio.wait_for(second(http), timeout=30)
    return await asyncio.wait_for(started, timeout=30), late


async def test_a_confirmation_during_a_marking_undoes_it(sale, pause):
    """Case 18."""
    reached = pause("postings_in_window")
    async with _client() as http:
        marked, confirmed = await _race(
            http,
            lambda c: c.post(URL, json=MARK, headers=sale["admin"]),
            reached,
            lambda c: c.post(POSTINGS, json=sale["body"], headers=sale["admin"]),
        )

    assert (marked.status_code, confirmed.status_code) == (201, 201), (marked.text, confirmed.text)
    assert [row for row in await _rows(sale) if row.removed_at is None] == []


async def test_a_marking_during_a_confirmation_is_refused(sale, pause):
    """Case 19."""
    reached = pause("next_code_number")
    async with _client() as http:
        confirmed, marked = await _race(
            http,
            lambda c: c.post(POSTINGS, json=sale["body"], headers=sale["admin"]),
            reached,
            lambda c: c.post(URL, json=MARK, headers=sale["admin"]),
        )

    assert confirmed.status_code == 201, confirmed.text
    assert (marked.status_code, marked.json()["error"]["code"]) == (409, "DAY_HAS_SALES"), marked.text
    assert await _rows(sale) == []


async def test_two_markings_of_the_same_day_leave_one_row(sale, pause):
    """Case 20."""
    reached = pause("closed_days_between")
    async with _client() as http:
        first, second = await _race(
            http,
            lambda c: c.post(URL, json=MARK, headers=sale["admin"]),
            reached,
            lambda c: c.post(URL, json=MARK, headers=sale["admin"]),
        )

    assert (first.status_code, second.status_code) == (201, 201), (first.text, second.text)
    assert len(await _rows(sale)) == 1
