"""Virtual schedule and the overview (Stock-Count 03 §10, cases 37 to 52)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from src.core.database.base import Base
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, cancelled, completed, error, today

pytestmark = pytest.mark.anyio

SCHEDULE_URL = f"{STOCK_COUNT_URL}/schedule"
OVERVIEW_URL = f"{STOCK_COUNT_URL}/overview"


def days_ago(days: int):
    return today() - timedelta(days=days)


async def schedule(client, headers, date_from, date_to=None) -> list[dict]:
    params = {"date_from": date_from.isoformat(), "date_to": (date_to or today()).isoformat()}
    response = await client.get(SCHEDULE_URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def routine_row(client, headers, routine) -> dict:
    return (await client.get(f"{STOCK_COUNT_URL}/routines/{routine.id}", headers=headers)).json()["data"]


def by_date(items: list[dict]) -> dict[str, dict]:
    return {item["scheduled_for"]: item for item in items}


async def test_a_daily_routine_without_executions(client, as_admin, make_routine):
    """Case 37."""
    routine = await make_routine(starts_on=days_ago(5))

    items = by_date(await schedule(client, as_admin, days_ago(5)))
    row = await routine_row(client, as_admin, routine)

    assert set(items) == {today().isoformat(), days_ago(1).isoformat()}
    assert (items[today().isoformat()]["condition"], items[today().isoformat()]["can_start"]) == ("today", True)
    assert items[days_ago(1).isoformat()]["condition"] == "overdue"
    assert (row["overdue_date"], row["not_performed_count"]) == (days_ago(1).isoformat(), 4)


async def test_an_execution_recorded_yesterday(client, as_admin, admin_a, make_routine, make_execution):
    """Case 38."""
    routine = await make_routine(starts_on=days_ago(2))
    await make_execution(routine=routine, scheduled_for=days_ago(1), **completed(admin_a))

    items = by_date(await schedule(client, as_admin, days_ago(2)))
    row = await routine_row(client, as_admin, routine)

    assert items[days_ago(1).isoformat()]["kind"] == "execution"
    assert items[days_ago(1).isoformat()]["execution"]["status"] == "completed"
    assert all(item.get("condition") != "overdue" for item in items.values())
    assert (row["overdue_date"], row["not_performed_count"]) == (None, 1)


async def test_the_overdue_is_after_the_last_execution(client, as_admin, admin_a, make_routine, make_execution):
    """Case 39."""
    routine = await make_routine(starts_on=days_ago(5))
    await make_execution(routine=routine, scheduled_for=days_ago(3), **completed(admin_a))

    row = await routine_row(client, as_admin, routine)

    assert row["overdue_date"] == days_ago(1).isoformat()
    assert row["not_performed_count"] == 3  # 5 and 4 days ago, and the day between (2 days ago)


async def test_an_execution_recorded_today(client, as_admin, make_routine, make_execution):
    """Case 40."""
    routine = await make_routine()
    execution = await make_execution(routine=routine)

    items = await schedule(client, as_admin, today())

    assert len(items) == 1
    assert (items[0]["kind"], items[0]["execution"]["id"], items[0]["condition"]) == ("execution", str(execution.id), None)


async def test_a_cancelled_day_is_handled(client, as_admin, admin_a, make_routine, make_execution):
    """Case 41."""
    routine = await make_routine(starts_on=days_ago(1))
    await make_execution(routine=routine, scheduled_for=days_ago(1), **cancelled(admin_a, started=False))

    row = await routine_row(client, as_admin, routine)

    assert (row["overdue_date"], row["not_performed_count"]) == (None, 0)


async def test_a_paused_routine_shows_only_recorded(client, as_admin, admin_a, make_routine, make_execution):
    """Case 42."""
    routine = await make_routine(starts_on=days_ago(5), status="paused")
    await make_execution(routine=routine, scheduled_for=days_ago(3), **completed(admin_a))

    items = await schedule(client, as_admin, days_ago(5), today() + timedelta(days=5))

    assert [(item["kind"], item["scheduled_for"]) for item in items] == [("execution", days_ago(3).isoformat())]


async def test_an_open_execution_blocks(client, as_admin, make_routine, make_execution):
    """Case 43."""
    routine = await make_routine(starts_on=days_ago(1))
    execution = await make_execution(routine=routine, scheduled_for=days_ago(1))

    item = by_date(await schedule(client, as_admin, today()))[today().isoformat()]

    assert (item["can_start"], item["blocked_by"]) == (False, {"id": str(execution.id), "code": "CT-0001"})


async def test_who_can_start(client, as_admin, as_stockist, stockist_a, make_routine):
    """Case 44."""
    await make_routine("Do admin")
    await make_routine("Do estoquista", responsible=stockist_a)

    async def can_start(headers) -> dict:
        return {item["routine"]["name"]: item["can_start"] for item in await schedule(client, headers, today())}

    assert await can_start(as_stockist) == {"Do admin": False, "Do estoquista": True}
    assert await can_start(as_admin) == {"Do admin": True, "Do estoquista": True}


async def test_a_period_of_forty_days(client, as_admin):
    """Case 45."""
    response = await client.get(
        SCHEDULE_URL, params={"date_from": days_ago(39).isoformat(), "date_to": today().isoformat()}, headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (422, "SCHEDULE_RANGE_INVALID")


@pytest.mark.parametrize(
    ("date_from", "date_to"),
    [(91, 85), (-25, -31), (0, 1)],
)
async def test_periods_outside_the_window(client, as_admin, date_from, date_to):
    """Case 46: days ago (negative: ahead)."""
    params = {"date_from": days_ago(date_from).isoformat(), "date_to": days_ago(date_to).isoformat()}

    response = await client.get(SCHEDULE_URL, params=params, headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "SCHEDULE_RANGE_INVALID", "date_from",
    )  # fmt: skip


async def test_the_default_period(client, as_admin, make_routine):
    """Case 47."""
    await make_routine()

    response = await client.get(SCHEDULE_URL, headers=as_admin)

    assert [item["scheduled_for"] for item in response.json()["data"]] == [
        (today() + timedelta(days=n)).isoformat() for n in range(7)
    ]


async def _stock_count_rows(db_session) -> list[int]:
    tables = [table for name, table in Base.metadata.tables.items() if name.startswith("stock_count_")]
    return [await db_session.scalar(select(func.count()).select_from(table)) for table in tables]


async def test_reads_write_nothing(client, as_admin, make_routine, db_session):
    """Case 48."""
    await make_routine(starts_on=days_ago(10))
    before = await _stock_count_rows(db_session)

    await client.get(SCHEDULE_URL, headers=as_admin)
    await client.get(OVERVIEW_URL, headers=as_admin)
    await client.get(f"{STOCK_COUNT_URL}/routines", headers=as_admin)

    assert await _stock_count_rows(db_session) == before


async def test_overview_counts(client, as_admin, admin_a, make_routine, make_execution):
    """Case 49."""
    routine = await make_routine(status="paused")
    await make_execution(routine=routine, scheduled_for=days_ago(2))
    await make_execution()
    await make_execution(status="awaiting_validation", submitted_at=datetime.now(UTC))
    await make_execution(**completed(admin_a))
    await make_execution(**completed(admin_a))
    first_of_month = today().replace(day=1)
    last_month = datetime(first_of_month.year, first_of_month.month, 1, 12, tzinfo=UTC) - timedelta(days=2)
    await make_execution(**(completed(admin_a) | {"validated_at": last_month, "submitted_at": last_month}))

    data = (await client.get(OVERVIEW_URL, headers=as_admin)).json()["data"]

    assert (data["in_progress"], data["awaiting_validation"], data["completed_this_month"]) == (2, 1, 2)
    assert data["today"] == today().isoformat()


async def test_scheduled_today_does_not_duplicate(client, as_admin, make_routine, make_execution):
    """Case 50."""
    recorded = await make_routine("Gravada")
    await make_execution(routine=recorded)
    await make_routine("Virtual")

    data = (await client.get(OVERVIEW_URL, headers=as_admin)).json()["data"]

    assert data["scheduled_today"] == 2


async def test_overdue_routines(client, as_admin, make_routine, make_execution):
    """Case 51."""
    await make_routine("Atrasada 1", starts_on=days_ago(3))
    await make_routine("Atrasada 2", starts_on=days_ago(4))
    open_one = await make_routine("Com aberta", starts_on=days_ago(1))
    await make_execution(routine=open_one, scheduled_for=days_ago(1))

    data = (await client.get(OVERVIEW_URL, headers=as_admin)).json()["data"]

    assert data["overdue"] == 2


async def test_tenant_isolation(client, as_admin_b, admin_a, make_routine, make_execution):
    """Case 52."""
    routine = await make_routine(starts_on=days_ago(3))
    await make_execution(routine=routine, scheduled_for=days_ago(1))
    await make_execution(**completed(admin_a))

    items = await schedule(client, as_admin_b, days_ago(3))
    data = (await client.get(OVERVIEW_URL, headers=as_admin_b)).json()["data"]
    listed = (await client.get(f"{STOCK_COUNT_URL}/routines", headers=as_admin_b)).json()["data"]

    assert items == [] and listed == []
    assert (data["scheduled_today"], data["in_progress"], data["completed_this_month"], data["overdue"]) == (0, 0, 0, 0)


async def test_recorded_executions_before_the_start_still_show(client, as_admin, admin_a, make_routine, make_execution):
    """Case 42 (a resumed routine moves starts_on to today; what was recorded before stays)."""
    routine = await make_routine(starts_on=today())
    await make_execution(routine=routine, scheduled_for=days_ago(2), **completed(admin_a))

    items = await schedule(client, as_admin, days_ago(3))

    assert [(item["kind"], item["scheduled_for"]) for item in items] == [
        ("execution", days_ago(2).isoformat()), ("occurrence", today().isoformat()),
    ]  # fmt: skip
