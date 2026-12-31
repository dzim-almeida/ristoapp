"""GET /dashboard/periods: the options of the field, the period chosen and who may read it (Dashboard 01 §10, cases
14 to 25). The counts are written straight into the database: only their dates and what they miss matter."""

import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import select

from src.modules.dashboard.services import clock
from src.modules.stock_count.database.model import StockCountClosingItem, StockCountItem
from tests.item_replacement import recorded_statements
from tests.modules.dashboard.conftest import DASHBOARD_URL, error

pytestmark = pytest.mark.anyio

PERIODS_URL = f"{DASHBOARD_URL}/periods"


@pytest.fixture(autouse=True)
def december(monkeypatch):
    """Today is 10/12/2026."""
    monkeypatch.setattr(clock, "now_utc", lambda: datetime(2026, 12, 10, 15, tzinfo=UTC))


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


@pytest.fixture
def count(db_session, make_execution, admin_a, admin_b, company_a, flour):
    """A completed complete count of one item on a day; without `measured`, the item is missing."""

    async def factory(day: str, *, measured: bool = True, kind: str = "closing", company=None, item=None):
        moment = datetime.fromisoformat(f"{day}T15:00:00+00:00")
        user, item = (admin_a if company is None else admin_b), item or flour
        execution = await make_execution(
            company, kind=kind, status="completed", cut_at=moment, submitted_at=moment, started_at=moment, validated_at=moment,
            validated_by=user[0].id, validated_by_name="Admin", created_by=user[0].id, responsible_id=user[0].id,
        )  # fmt: skip
        row = StockCountItem(
            company_id=execution.company_id, execution_id=execution.id, item_id=item.id, position=0, item_name=item.name,
            category_name="Secos", kind="raw", unit="kg", base_unit="g",
        )  # fmt: skip
        db_session.add(row)
        await db_session.flush()
        if kind == "closing":
            db_session.add(
                StockCountClosingItem(
                    company_id=execution.company_id, closing_execution_id=execution.id, count_item_id=row.id, item_id=item.id,
                    measured_by_execution_id=execution.id if measured else None,
                )  # fmt: skip
            )
            await db_session.flush()
        return execution

    return factory


@pytest.fixture
def read(client, as_admin):
    async def factory(**params) -> dict:
        response = await client.get(PERIODS_URL, params=params, headers=as_admin)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    return factory


async def november(count) -> list:
    return [await count(day) for day in ("2026-10-12", "2026-10-26", "2026-11-09", "2026-12-03")]


async def test_it_opens_on_the_last_cycle(read, count):
    """Case 14."""
    counts = await november(count)

    data = await read()

    selected = data["selected"]
    assert (selected["period"], selected["stage"], selected["cycles"]) == ("last_cycle", "closed", 1)
    assert (selected["start_day"], selected["end_day"], selected["excluded"]) == ("2026-11-09", "2026-12-03", [])
    assert selected["first_count"] == {"id": str(counts[2].id), "code": counts[2].code, "day": "2026-11-09"}
    assert selected["last_count"]["code"] == counts[3].code
    assert data["last_cycle"] == {"cycles": 1, "start_day": "2026-11-09", "end_day": "2026-12-03"}
    assert data["last_3_cycles"] == {"cycles": 3, "start_day": "2026-10-12", "end_day": "2026-12-03"}
    assert data["months"] == [{"month": "2026-11", "cycles": 2, "excluded_cycles": 0}, {"month": "2026-10", "cycles": 1, "excluded_cycles": 0}]
    assert data["last_3_months"] == {"first_month": "2026-09", "last_month": "2026-11", "cycles": 3}
    assert (data["years"], data["open_since"]) == ([{"year": 2026, "cycles": 3}], "2026-12-03")


async def test_without_a_complete_cycle(read, count):
    """Case 15."""
    nothing = await read()
    await count("2026-10-26")
    single = await read()
    await count("2026-11-09", measured=False)
    await count("2026-11-20")
    apart = await read()

    assert [(data["selected"]["stage"], data["selected"]["start_day"], data["selected"]["end_day"]) for data in (nothing, single, apart)] == [
        ("no_count", None, "2026-12-10"), ("first_count", "2026-10-26", "2026-12-10"), ("open", "2026-11-20", "2026-12-10"),
    ]  # fmt: skip
    assert (nothing["selected"]["last_count"], nothing["last_cycle"], nothing["last_3_months"]) == (None, None, None)
    assert (nothing["counts"], nothing["months"], nothing["years"], nothing["open_since"]) == ([], [], [], None)


async def test_a_month_and_a_month_without_a_cycle(read, count):
    """Case 16."""
    await november(count)

    found, empty = (await read(period="month", month="2026-11"))["selected"], (await read(period="month", month="2026-08"))["selected"]

    assert (found["cycles"], found["start_day"], found["end_day"], found["first_month"]) == (2, "2026-10-26", "2026-12-03", "2026-11")
    assert (empty["stage"], empty["cycles"], empty["start_day"], empty["end_day"], empty["last_month"]) == ("empty", 0, None, None, "2026-08")


async def test_what_was_left_out(read, count):
    """The warning of an incomplete count: how many cycles, from when to when, and what it missed."""
    await count("2026-10-26")
    gap = await count("2026-11-09", measured=False)
    await count("2026-12-03")

    [run] = (await read(period="year", year=2026))["selected"]["excluded"]

    assert (run["cycles"], run["start_day"], run["end_day"]) == (2, "2026-10-26", "2026-12-03")
    assert run["counts"] == [{"id": str(gap.id), "code": gap.code, "day": "2026-11-09", "missing_items": 1}]


async def refused(client, headers, **params) -> tuple:
    response = await client.get(PERIODS_URL, params=params, headers=headers)
    return response.status_code, error(response)["code"], error(response)["field"]


async def test_a_period_without_what_it_needs(client, as_admin, count):
    """Cases 17 and 18."""
    first, second = await count("2026-10-26"), await count("2026-11-09")
    broken = await count("2026-11-20", measured=False)

    assert await refused(client, as_admin, period="month") == (422, "PERIOD_INVALID", "month")
    assert await refused(client, as_admin, period="year") == (422, "PERIOD_INVALID", "year")
    for (start, end), field in (
        ((first.id, None), "last_count_id"), ((None, second.id), "first_count_id"), ((second.id, first.id), "last_count_id"),
        ((first.id, first.id), "last_count_id"), ((first.id, broken.id), "last_count_id"), ((broken.id, second.id), "first_count_id"),
    ):  # fmt: skip
        ids = {"first_count_id": start, "last_count_id": end}
        params = {name: str(value) for name, value in ids.items() if value}
        assert await refused(client, as_admin, period="custom", **params) == (422, "PERIOD_INVALID", field)


async def test_counts_that_cannot_be_an_end(client, as_admin, count, company_b, make_item, make_category):
    """Case 19: a partial one, an unknown one and another company's, never told apart."""
    last = await count("2026-11-09")
    partial = await count("2026-11-01", kind="regular")
    theirs = await count("2026-10-01", company=company_b, item=await make_item(company_b, await make_category(company_b, name="Secos B"), name="Arroz"))

    for first in (partial.id, theirs.id, uuid.uuid4()):
        found = await refused(client, as_admin, period="custom", first_count_id=str(first), last_count_id=str(last.id))
        assert found == (404, "PERIOD_COUNT_NOT_FOUND", None)


@pytest.mark.parametrize("params", [{"month": "2026-13"}, {"period": "foo"}, {"company_id": "1"}, {"year": "abc"}])
async def test_a_wrong_parameter(client, as_admin, params):
    """Case 20."""
    assert (await refused(client, as_admin, **params))[:2] == (422, "VALIDATION_ERROR")


async def test_the_counts_and_the_cycles_they_close(read, count):
    """Case 21: newest first, and a cycle needs both ends complete."""
    for day, measured in (("2026-10-26", True), ("2026-11-09", False), ("2026-12-03", True)):
        await count(day, measured=measured)

    found = [(option["day"], option["complete"], option["closes_cycle"]) for option in (await read())["counts"]]

    assert found == [("2026-12-03", True, False), ("2026-11-09", False, False), ("2026-10-26", True, False)]


async def test_a_late_count_completes_the_cycles(read, count, db_session):
    """Case 22: once the missing item is measured, both cycles enter with nothing else to do."""
    first, gap, _ = [await count(day, measured=day != "2026-11-09") for day in ("2026-10-26", "2026-11-09", "2026-12-03")]
    before = await read(period="month", month="2026-11")
    missing = await db_session.scalar(select(StockCountClosingItem).where(StockCountClosingItem.closing_execution_id == gap.id))
    missing.measured_by_execution_id = first.id
    await db_session.flush()

    after = await read(period="month", month="2026-11")

    assert (before["selected"]["stage"], len(before["selected"]["excluded"])) == ("empty", 1)
    assert (after["selected"]["stage"], after["selected"]["cycles"], after["selected"]["excluded"]) == ("closed", 2, [])


async def test_a_custom_period(read, count):
    counts = await november(count)

    data = await read(period="custom", first_count_id=str(counts[0].id), last_count_id=str(counts[2].id))

    assert (data["selected"]["cycles"], data["selected"]["start_day"], data["selected"]["end_day"]) == (2, "2026-10-12", "2026-11-09")
    assert [option["closes_cycle"] for option in data["counts"]] == [True, True, True, False]


async def test_only_the_admin_reads(client, as_admin, as_stockist, as_cook, as_admin_b, count):
    """Cases 23 and 25, and the other company."""
    await november(count)

    allowed = await client.get(PERIODS_URL, headers=as_admin)
    refusals = [(await client.get(PERIODS_URL, headers=headers)).status_code for headers in (as_stockist, as_cook, {})]
    theirs = (await client.get(PERIODS_URL, headers=as_admin_b)).json()["data"]

    assert (allowed.status_code, allowed.headers["cache-control"]) == (200, "no-store")
    assert refusals == [403, 403, 401]
    assert (theirs["counts"], theirs["selected"]["stage"]) == ([], "no_count")


async def test_the_queries_do_not_grow(client, as_admin, count):
    """Two and ten counts."""

    async def cost() -> int:
        with recorded_statements() as statements:
            assert (await client.get(PERIODS_URL, headers=as_admin)).status_code == 200
        return len(statements)

    await count("2026-01-05", measured=False)
    await count("2026-01-19")
    few = await cost()
    for month in range(2, 10):
        await count(date(2026, month, 10).isoformat(), measured=month % 2 == 0)

    assert await cost() == few
