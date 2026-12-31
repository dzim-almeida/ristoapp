"""Two writers of the day of sales under real concurrency (Stock-Count 59 §10, cases 22 and 23).

Real sessions and commits. The first request pauses right after it locks the count, and only then the
second is sent.
"""

import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update

from src.main import app
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import StockCountEvent, StockCountRound
from tests.modules.stock_count.conftest import committed_item, send_cards, unit
from tests.modules.stock_count.test_closings_api import start_closing
from tests.modules.stock_count.test_sales_day_api import TUESDAY, local
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, measured

pytestmark = pytest.mark.anyio


def _client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def closing(committed_stock_count_company) -> dict:
    """A closing with its one item measured at 22 h of Tuesday and the cards sent."""
    company = committed_stock_count_company
    await committed_item(company, "Arroz")
    async with _client() as http:
        execution, rows = await start_closing(http, company["admin"])
        for row in rows:
            await measured(http, company["admin"], execution, row, unit("10", "kg"))
        assert await send_cards(http, company["admin"], execution) is None
    async with company["factory"]() as session:
        await session.execute(
            update(StockCountRound)
            .where(StockCountRound.company_id == company["company"].id)
            .values(marked_at=local(TUESDAY, 22))
        )
        await session.commit()
    return {**company, "url": f"{EXECUTIONS_URL}/{execution['id']}", "execution_id": uuid.UUID(execution["id"])}


@pytest.fixture
def locked(monkeypatch) -> asyncio.Event:
    """The first read of the count with a lock waits 0.3 s before going on."""
    reached = asyncio.Event()
    original = repository.get_execution

    async def paused(*args, **kwargs):
        execution = await original(*args, **kwargs)
        if not reached.is_set() and kwargs.get("for_update"):
            reached.set()
            await asyncio.sleep(0.3)
        return execution

    def install() -> asyncio.Event:
        monkeypatch.setattr(repository, "get_execution", paused)
        return reached

    return install


async def _race(first, reached: asyncio.Event, second) -> tuple:
    async with _client() as http:
        started = asyncio.create_task(first(http))
        await asyncio.wait_for(reached.wait(), timeout=10)
        late = await asyncio.wait_for(second(http), timeout=30)
        return await asyncio.wait_for(started, timeout=30), late


def _patch(closing: dict, day: str):
    return lambda http: http.patch(f"{closing['url']}/sales-day", json={"last_sales_day": day}, headers=closing["admin"])


def _finalize(closing: dict, day: str):
    return lambda http: http.post(f"{closing['url']}/submit", json={"last_sales_day": day}, headers=closing["admin"])


async def _changes(closing: dict) -> list[tuple]:
    async with closing["factory"]() as session:
        stmt = (
            select(StockCountEvent.details)
            .where(StockCountEvent.execution_id == closing["execution_id"], StockCountEvent.event_type == "sales_day_set")
            .order_by(StockCountEvent.created_at)
        )
        return [(details["from"], details["to"]) for details in await session.scalars(stmt)]


async def test_two_corrections_at_once_are_chained(closing, locked):
    """Case 22: the second waits for the first and records what it replaced."""
    async with _client() as http:
        finalized = await http.post(f"{closing['url']}/submit", headers=closing["admin"])
    assert finalized.status_code == 200, finalized.text
    reached = locked()

    first, second = await _race(_patch(closing, "2026-11-24"), reached, _patch(closing, "2026-11-23"))

    assert (first.status_code, second.status_code) == (200, 200), (first.text, second.text)
    assert await _changes(closing) == [(None, "2026-11-24"), ("2026-11-24", "2026-11-23")]


async def test_a_correction_during_the_finalization_waits_for_it(closing, locked):
    """Case 23: it sees the count awaiting validation and replaces the day the finalization gave."""
    reached = locked()

    finalized, patched = await _race(_finalize(closing, "2026-11-24"), reached, _patch(closing, "2026-11-23"))

    assert (finalized.status_code, patched.status_code) == (200, 200), (finalized.text, patched.text)
    assert await _changes(closing) == [(None, "2026-11-24"), ("2026-11-24", "2026-11-23")]
