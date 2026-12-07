"""GET /api/v1/dashboard/context (Dashboard 01 §10, cases 23 to 36)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event

from tests.modules.dashboard.conftest import DASHBOARD_URL, days_ago, today

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/context"


async def context(client, headers, **params) -> dict:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_the_admin_reads_the_context(client, as_admin, complete_count):
    """Case 23."""
    await complete_count(days_ago(10))
    await complete_count(days_ago(3))

    data = await context(client, as_admin)

    assert set(data) == {
        "generated_at", "today", "requested_mode", "mode", "fell_back", "period", "comparison", "seal", "count_state",
        "awaiting_day", "last_complete_count_at", "uses_sales",
    }  # fmt: skip
    assert data["period"]["start"] == days_ago(9).isoformat() and data["period"]["end"] == days_ago(3).isoformat()
    assert data["today"] == today().isoformat()


@pytest.mark.parametrize(("role", "status"), [("stockist", 403), ("cook", 403)])
async def test_only_the_admin(client, headers_of, role, status):
    """Case 24."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (status, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_no_store(client, as_admin):
    """Case 25."""
    response = await client.get(URL, headers=as_admin)

    assert response.headers["cache-control"] == "no-store"


async def test_without_any_complete_count(client, as_admin):
    """Case 26."""
    data = await context(client, as_admin)

    assert (data["count_state"], data["fell_back"], data["mode"], data["seal"], data["last_complete_count_at"]) == (
        "none", True, "week", None, None,
    )  # fmt: skip


async def test_the_first_complete_count(client, as_admin, complete_count):
    """Case 27."""
    count = await complete_count(days_ago(2))

    data = await context(client, as_admin)

    assert (data["count_state"], data["seal"], data["awaiting_day"]) == ("single", None, days_ago(2).isoformat())
    assert datetime.fromisoformat(data["last_complete_count_at"]) == count.cut_at
    assert (await context(client, as_admin, mode="week"))["awaiting_day"] is None


async def test_two_complete_counts(client, as_admin, complete_count):
    """Case 28."""
    await complete_count(days_ago(10))
    await complete_count(days_ago(3))

    data = await context(client, as_admin)

    assert (data["count_state"], data["mode"], data["fell_back"], data["seal"]) == ("interval", "last_interval", False, "exact")
    assert data["comparison"] is None


async def test_partial_and_reversed_counts_stay_out(client, as_admin, admin_a, complete_count):
    """Case 29."""
    await complete_count(days_ago(20))
    await complete_count(days_ago(10))
    await complete_count(days_ago(5), completeness="partial", missing_items=2)
    newest = await complete_count(days_ago(3))
    before = await context(client, as_admin)
    newest.reversed_at, newest.reversed_by = datetime.now(UTC), admin_a[0].id
    newest.reversed_by_name, newest.reversal_reason = "Admin A", "Estorno de teste"

    after = await context(client, as_admin)

    assert (before["period"]["start"], before["period"]["end"]) == (days_ago(9).isoformat(), days_ago(3).isoformat())
    assert (after["period"]["start"], after["period"]["end"]) == (days_ago(19).isoformat(), days_ago(10).isoformat())


async def test_prorated_and_estimated(client, as_admin, complete_count):
    """Case 30."""
    await complete_count(days_ago(10))
    await complete_count(days_ago(3))

    prorated = await context(client, as_admin, mode="custom", start=days_ago(12).isoformat(), end=days_ago(5).isoformat())
    estimated = await context(client, as_admin, mode="day", anchor=days_ago(1).isoformat())

    assert (prorated["seal"], estimated["seal"]) == ("prorated", "estimated")


async def test_uses_sales(client, as_admin, make_posting, admin_a):
    """Case 31."""
    assert (await context(client, as_admin))["uses_sales"] is False
    posting = await make_posting(period_start=days_ago(400), period_end=days_ago(394))
    assert (await context(client, as_admin))["uses_sales"] is True
    posting.status, posting.reversed_at, posting.reversed_by = "reversed", datetime.now(UTC), admin_a[0].id
    posting.reversal_reason = "Lançamento duplicado"

    assert (await context(client, as_admin))["uses_sales"] is False


async def test_an_invalid_period(client, as_admin):
    """Case 32."""
    missing = await client.get(URL, params={"mode": "custom", "end": days_ago(1).isoformat()}, headers=as_admin)
    late = await client.get(URL, params={"mode": "custom", "start": days_ago(1).isoformat(), "end": (today() + timedelta(days=1)).isoformat()}, headers=as_admin)
    unknown = await client.get(URL, params={"from": "x"}, headers=as_admin)

    assert (missing.status_code, missing.json()["error"]["code"], missing.json()["error"]["field"]) == (422, "DASHBOARD_PERIOD_INVALID", "start")
    assert (late.json()["error"]["code"], late.json()["error"]["field"]) == ("DASHBOARD_PERIOD_INVALID", "end")
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (422, "VALIDATION_ERROR")


async def test_another_company_is_apart(client, as_admin, complete_count, company_b, make_posting):
    """Case 33."""
    await complete_count(days_ago(10), company=company_b)
    await complete_count(days_ago(3), company=company_b)
    await make_posting(company_b, period_start=days_ago(5), period_end=days_ago(5))

    data = await context(client, as_admin)

    assert (data["count_state"], data["uses_sales"], data["last_complete_count_at"]) == ("none", False, None)


async def test_the_queries_do_not_grow_with_the_counts(client, as_admin, db_engine, complete_count):
    """Case 34."""

    async def statements() -> int:
        found = []

        def count(*args):
            found.append(1)

        event.listen(db_engine.sync_engine, "before_cursor_execute", count)
        try:
            await context(client, as_admin)
        finally:
            event.remove(db_engine.sync_engine, "before_cursor_execute", count)
        return len(found)

    await complete_count(days_ago(30))
    await complete_count(days_ago(20))
    few = await statements()
    for n in (15, 12, 9, 6, 3):
        await complete_count(days_ago(n))

    assert await statements() == few


async def test_the_instants_of_the_period(client, as_admin):
    """Case 36."""
    data = await context(client, as_admin, mode="day", anchor=days_ago(2).isoformat())
    period = data["period"]
    start_at, end_at = datetime.fromisoformat(period["start_at"]), datetime.fromisoformat(period["end_at"])

    assert end_at - start_at == timedelta(hours=24 * period["days"])
    assert start_at.astimezone(UTC).hour == 7  # 4 a.m. in São Paulo
