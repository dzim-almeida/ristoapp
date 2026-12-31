"""Overlapping postings and their declaration under real concurrency (Sales 27 §10, cases 17 to 19).

Real sessions and commits (committed_sales_company). Each case pauses one side at a known point and
only then sends the other.
"""

import asyncio
from datetime import date

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.sales.database import repository
from src.modules.sales.database.model import SaleOverlapConfirmation
from tests.modules.sales.conftest import SALES_URL, committed_raw_item, manual_body, recipe_line
from tests.modules.sales.test_sales_confirm_concurrency import _recipe

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"
DAY = date(2026, 11, 9)


@pytest.fixture
async def sale(committed_sales_company) -> dict:
    flour = await committed_raw_item(committed_sales_company, "Farinha")
    recipe = await _recipe(committed_sales_company, "Pizza", [(flour, 300)])
    return {**committed_sales_company, "body": manual_body(recipe_line(recipe, "1"), start=DAY, end=DAY)}


@pytest.fixture
def pause(monkeypatch):
    """Make the first matching call of a repository function wait after it ran; the event says it got there."""

    def install(name: str, seconds: float = 0.3, *, when=lambda kwargs: True) -> asyncio.Event:
        reached = asyncio.Event()
        original = getattr(repository, name)

        async def paused(*args, **kwargs):
            result = await original(*args, **kwargs)
            if not reached.is_set() and when(kwargs):
                reached.set()
                await asyncio.sleep(seconds)
            return result

        monkeypatch.setattr(repository, name, paused)
        return reached

    return install


def _client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def _race(first, reached: asyncio.Event, second) -> tuple:
    async with _client() as http:
        started = asyncio.create_task(first(http))
        await asyncio.wait_for(reached.wait(), timeout=10)
        late = await asyncio.wait_for(second(http), timeout=30)
        return await asyncio.wait_for(started, timeout=30), late


async def _post(company, http, body) -> dict:
    response = await http.post(URL, json=body, headers=company["admin"])
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def _pending(company, posting_id: str) -> int:
    async with _client() as http:
        response = await http.get(f"{URL}/{posting_id}", headers=company["admin"])
    return response.json()["data"]["pending_overlaps_total"]


async def _rows(company) -> int:
    async with company["factory"]() as session:
        stmt = select(func.count()).where(SaleOverlapConfirmation.company_id == company["company"].id)
        return await session.scalar(stmt)


async def _two_postings(company) -> tuple[dict, dict]:
    async with _client() as http:
        return await _post(company, http, company["body"]), await _post(company, http, company["body"])


def _declare(company, posting: dict, other: dict):
    return lambda http: http.post(
        f"{URL}/{posting['id']}/overlap-confirmation", json={"posting_ids": [other["id"]]}, headers=company["admin"]
    )


async def test_two_postings_of_the_same_period_at_once(sale, pause):
    """Case 17."""
    reached = pause("next_code_number", 0.2)
    send = lambda http: http.post(URL, json=sale["body"], headers=sale["admin"])

    first, second = await _race(send, reached, send)

    assert (first.status_code, second.status_code) == (201, 201), (first.text, second.text)
    assert await _pending(sale, first.json()["data"]["id"]) == 1
    assert await _pending(sale, second.json()["data"]["id"]) == 1


async def test_the_same_declaration_twice_at_once(sale, pause):
    """Case 18: the second insert waits for the first and does nothing."""
    a, b = await _two_postings(sale)
    reached = pause("confirm_overlaps")  # inserted, not committed yet

    first, second = await _race(_declare(sale, a, b), reached, _declare(sale, a, b))

    assert (first.status_code, second.status_code) == (200, 200), (first.text, second.text)
    assert await _rows(sale) == 1


async def test_declaring_while_one_of_them_is_cancelled(sale, pause):
    """Case 19: no deadlock and no 500; the pair no longer counts."""
    a, b = await _two_postings(sale)
    reached = pause("get_posting", when=lambda kwargs: kwargs.get("for_update", False))  # the row is locked
    cancel = lambda http: http.post(
        f"{URL}/{a['id']}/reversal", json={"reason": "Lançado por engano"}, headers=sale["admin"]
    )

    cancelled, declared = await _race(cancel, reached, _declare(sale, b, a))

    assert (cancelled.status_code, declared.status_code) == (200, 200), (cancelled.text, declared.text)
    assert await _pending(sale, b["id"]) == 0
