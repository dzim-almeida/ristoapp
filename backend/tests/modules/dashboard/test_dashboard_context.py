"""GET /api/v1/dashboard/context (Dashboard 01 §10, cases 12 to 24). The closings are real (stock count tests)."""

from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.stock_count import public as stock_count
from tests.modules.dashboard.conftest import DASHBOARD_URL, ADMIN_PASSWORD, at, close_at, put  # noqa: F401
from tests.modules.stock_count.cycle_world import partial_at
from tests.modules.stock_count.test_reversal_api import reverse

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/context"


async def context(client, headers) -> dict:
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def closings(client, as_admin, db_session, stock, days, **kwargs) -> list[dict]:
    return [await close_at(client, as_admin, db_session, stock, n, **kwargs) for n in days]


async def test_the_admin_reads_the_context(client, as_admin, db_session, stock):
    """Case 12."""
    await closings(client, as_admin, db_session, stock, (1, 8))

    data = await context(client, as_admin)

    assert set(data) == {"generated_at", "cycles", "latest_closing"}
    assert set(data["cycles"][0]) == {
        "execution_id", "code", "start_day", "end_day", "start_cut_at", "end_cut_at", "from_at", "to_at", "revised_at",
    }  # fmt: skip
    assert set(data["latest_closing"]) == {"execution_id", "code", "cut_at", "day", "complete", "missing_items", "reversed"}


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, role):
    """Case 13."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_no_store(client, as_admin):
    """Case 14."""
    assert (await client.get(URL, headers=as_admin)).headers["cache-control"] == "no-store"


async def test_a_company_without_closings(client, as_admin):
    """Case 15."""
    data = await context(client, as_admin)

    assert (data["cycles"], data["latest_closing"]) == ([], None)


async def test_a_single_closing_is_not_a_cycle(client, as_admin, db_session, stock):
    """Case 16."""
    await closings(client, as_admin, db_session, stock, (1,))

    data = await context(client, as_admin)

    assert data["cycles"] == [] and data["latest_closing"]["complete"] is True


async def test_three_closings_make_two_cycles_newest_first(client, as_admin, db_session, stock):
    """Case 17."""
    first, second, third = await closings(client, as_admin, db_session, stock, (1, 8, 15))

    data = await context(client, as_admin)

    assert [(c["execution_id"], c["code"]) for c in data["cycles"]] == [(third["id"], third["code"]), (second["id"], second["code"])]
    assert data["cycles"][1]["start_cut_at"] != data["cycles"][1]["end_cut_at"]
    assert data["latest_closing"]["execution_id"] == third["id"]


async def test_only_the_eight_newest_cycles_are_listed(client, as_admin, db_session, stock):
    """Case 18: ten closed cycles, eleven closings."""
    made = await closings(client, as_admin, db_session, stock, range(1, 12))

    data = await context(client, as_admin)

    assert len(data["cycles"]) == 8
    assert data["cycles"][0]["execution_id"] == made[-1]["id"]
    assert data["cycles"][-1]["execution_id"] == made[3]["id"]


async def test_an_incomplete_newest_closing(client, as_admin, db_session, stock):
    """Case 19: two items without measurement; the two cycles that touch the closing leave the list."""
    await closings(client, as_admin, db_session, stock, (1, 8))
    await close_at(client, as_admin, db_session, stock, 15, exclude=("Queijo", "Sal"))

    data = await context(client, as_admin)

    assert (data["latest_closing"]["complete"], data["latest_closing"]["missing_items"]) == (False, 2)
    assert len(data["cycles"]) == 1  # only the one between the first two closings
    assert data["cycles"][0]["end_day"] != data["latest_closing"]["day"]


async def test_a_reversed_newest_closing(client, as_admin, admin_password, db_session, stock):  # noqa: F811
    """Case 20."""
    await closings(client, as_admin, db_session, stock, (1,))
    second = await close_at(client, as_admin, db_session, stock, 8)
    response = await reverse(client, admin_password["headers"], second)
    assert response.status_code == 200, response.text

    data = await context(client, as_admin)

    assert data["latest_closing"]["reversed"] is True and data["latest_closing"]["execution_id"] == second["id"]


async def test_the_window_of_a_cycle_covers_it_as_start_exclusive_end_inclusive(client, as_admin, db_session, stock):
    """Case 21: a line dated at the end cut is inside [from_at, to_at); one at the start cut is outside."""
    await closings(client, as_admin, db_session, stock, (1, 8))
    ref = (await context(client, as_admin))["cycles"][0]
    start, end = datetime.fromisoformat(ref["start_cut_at"]), datetime.fromisoformat(ref["end_cut_at"])
    from_at, to_at = datetime.fromisoformat(ref["from_at"]), datetime.fromisoformat(ref["to_at"])

    assert from_at > start and to_at > end
    assert not (from_at <= start < to_at)
    assert from_at <= end < to_at


async def test_a_partial_count_does_not_change_the_cycles(client, as_admin, db_session, stock):
    """Case 22."""
    await closings(client, as_admin, db_session, stock, (1,))
    await partial_at(client, as_admin, db_session, stock["Carne"], 4)
    await closings(client, as_admin, db_session, stock, (8,))

    data = await context(client, as_admin)

    assert len(data["cycles"]) == 1


async def test_another_company_changes_nothing(client, as_admin, as_admin_b, db_session, stock):
    """Case 23."""
    await closings(client, as_admin, db_session, stock, (1, 8))
    before = await context(client, as_admin)

    theirs = await context(client, as_admin_b)

    assert (theirs["cycles"], theirs["latest_closing"]) == ([], None)
    assert (await context(client, as_admin))["cycles"] == before["cycles"]


async def test_the_context_adds_no_queries_per_cycle(client, as_admin, db_session, db_engine, ctx_a, stock):
    """Case 24: the route costs what the two contract reads cost, whatever the number of cycles."""
    await closings(client, as_admin, db_session, stock, range(1, 6))
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await stock_count.get_recent_cycles(db_session, ctx_a, limit=9)
        await stock_count.get_closings(db_session, ctx_a, limit=1)
        direct = len(statements)
        statements.clear()
        await context(client, as_admin)
        routed = len(statements)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert routed - direct <= 3  # the token, the user and the company of the request; nothing per cycle
