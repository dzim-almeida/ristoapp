"""Reopening a card against the finalization of the count (Stock-Count 71 §10, cases 13 and 14).

Real sessions and commits. The first request pauses right after it locks the count, and only then the
second is sent.
"""

import uuid

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountExecution, StockCountExecutionGroup, StockCountRound
from tests.modules.stock_count.conftest import committed_item, error, send_cards, unit
from tests.modules.stock_count.test_closings_api import start_closing
from tests.modules.stock_count.test_sales_day_concurrency import _client, _race, locked  # noqa: F401
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, measured

pytestmark = pytest.mark.anyio


@pytest.fixture
async def sent(committed_stock_count_company) -> dict:
    """A count with its one item measured and its card sent."""
    company = committed_stock_count_company
    await committed_item(company, "Arroz")
    async with _client() as http:
        execution, rows = await start_closing(http, company["admin"])
        for row in rows:
            await measured(http, company["admin"], execution, row, unit("10", "kg"))
        assert await send_cards(http, company["admin"], execution) is None
        detail = await http.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=company["admin"])
    card = detail.json()["data"]["groups"][0]
    url = f"{EXECUTIONS_URL}/{execution['id']}"
    return {**company, "url": url, "execution_id": uuid.UUID(execution["id"]), "card": card["id"]}


def _finalize(sent: dict):
    return lambda http: http.post(f"{sent['url']}/submit", headers=sent["admin"])


def _reopen(sent: dict):
    return lambda http: http.post(f"{sent['url']}/cards/{sent['card']}/reopen", headers=sent["admin"])


async def _state(sent: dict) -> tuple:
    async with sent["factory"]() as session:
        status = await session.scalar(select(StockCountExecution.status).where(StockCountExecution.id == sent["execution_id"]))
        card = await session.get(StockCountExecutionGroup, uuid.UUID(sent["card"]))
        rounds = await session.scalars(select(StockCountRound.status).where(StockCountRound.company_id == sent["company"].id))
        return status, card.submitted_at is not None, list(rounds)


async def test_finalizing_first_refuses_the_reopening(sent, locked):
    """Case 13."""
    finalized, reopened = await _race(_finalize(sent), locked(), _reopen(sent))

    assert finalized.status_code == 200, finalized.text
    assert (reopened.status_code, error(reopened)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert await _state(sent) == ("awaiting_validation", True, ["submitted"])


async def test_reopening_first_refuses_the_finalization(sent, locked):
    """Case 14."""
    reopened, finalized = await _race(_reopen(sent), locked(), _finalize(sent))

    assert reopened.status_code == 200, reopened.text
    assert (finalized.status_code, error(finalized)["code"]) == (409, "COUNT_NOT_ALL_CARDS_SENT")
    assert await _state(sent) == ("in_progress", False, ["open"])
