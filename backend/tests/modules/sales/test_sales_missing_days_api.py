"""Days missing in what was posted (Sales 40 §10). today is fixed on 2026-11-18."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import event

from src.modules.sales.database.model import SaleClosedDay
from src.modules.sales.services import clock
from tests.modules.sales.conftest import SALES_URL

pytestmark = pytest.mark.anyio

URL, STATUS = f"{SALES_URL}/missing-days", f"{SALES_URL}/status"
TODAY = date(2026, 11, 18)


def day(number: int) -> date:
    return date(2026, 11, number)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    noon = datetime(TODAY.year, TODAY.month, TODAY.day, 15, tzinfo=UTC)  # noon in São Paulo
    monkeypatch.setattr(clock, "now_utc", lambda: noon)


@pytest.fixture
def mark(db_session, company_a, admin_a):
    """Mark days as without sales straight in the table: the rules of marking are Sales 26's."""

    async def factory(start: date, end: date | None = None, company=None, actor: uuid.UUID | None = None, removed: bool = False) -> None:
        company = company or company_a
        for offset in range(((end or start) - start).days + 1):
            row = SaleClosedDay(
                company_id=company.id, created_by=actor or admin_a[0].id, created_by_name="Admin",
                day=start + timedelta(days=offset),
            )  # fmt: skip
            if removed:
                row.removed_at, row.removed_by, row.removed_by_name = datetime.now(UTC), actor or admin_a[0].id, "Admin"
            db_session.add(row)
        await db_session.flush()

    return factory


@pytest.fixture
def posted(make_posting):
    async def factory(start: date, end: date | None = None, **columns):
        return await make_posting(period_start=start, period_end=end or start, **columns)

    return factory


async def _missing(client, headers) -> dict:
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def ranges(data: dict) -> list[tuple[str, str, int]]:
    return [(r["start"], r["end"], r["days"]) for r in data["ranges"]]


def nov(start: int, end: int) -> tuple[str, str, int]:
    return (day(start).isoformat(), day(end).isoformat(), end - start + 1)


async def test_a_week_in_the_middle(client, as_admin, posted):
    """Case 01: weeks 1 and 3 posted."""
    await posted(day(2), day(8))
    await posted(day(16), day(17))

    data = await _missing(client, as_admin)

    assert (data["since"], data["total_days"]) == (day(2).isoformat(), 7)
    assert ranges(data) == [nov(9, 15)]


async def test_two_gaps_the_newest_first(client, as_admin, posted):
    """Case 02."""
    await posted(day(2), day(3))
    await posted(day(6), day(8))
    await posted(day(12), day(17))

    data = await _missing(client, as_admin)

    assert ranges(data) == [nov(9, 11), nov(4, 5)]
    assert data["total_days"] == 5


async def test_a_gap_partly_marked(client, as_admin, posted, mark):
    """Case 03: an undone mark does not count."""
    await posted(day(2), day(3))
    await posted(day(10), day(17))
    await mark(day(6))
    await mark(day(8), removed=True)

    data = await _missing(client, as_admin)

    assert ranges(data) == [nov(7, 9), nov(4, 5)]


async def test_without_any_posting(client, as_admin, mark):
    """Case 04."""
    await mark(day(2))

    assert await _missing(client, as_admin) == {"since": None, "ranges": [], "total_days": 0}


async def test_only_the_last_90_days(client, as_admin, posted):
    """Case 05: a gap older than the range is out; one across the edge is cut in since."""
    since = TODAY - timedelta(days=89)
    await posted(since - timedelta(days=120))
    await posted(since - timedelta(days=100))  # the gap between them is before since
    await posted(since + timedelta(days=5), day(17))

    data = await _missing(client, as_admin)

    assert data["since"] == since.isoformat()
    assert ranges(data) == [(since.isoformat(), (since + timedelta(days=4)).isoformat(), 5)]


async def test_after_the_last_posting_is_not_missing(client, as_admin, posted):
    """Case 06: up to the day before yesterday, yesterday is late, not missing."""
    await posted(day(2), day(16))

    assert ranges(await _missing(client, as_admin)) == []


async def test_today_never_misses(client, as_admin, posted):
    """Case 07: posted up to today."""
    await posted(day(2), day(10))
    await posted(day(18))

    data = await _missing(client, as_admin)

    assert ranges(data) == [nov(11, 17)]


async def test_cancelling_the_one_in_the_middle(client, as_admin, posted, admin_a, db_session):
    """Case 08."""
    await posted(day(2), day(8))
    middle = await posted(day(9), day(15))
    await posted(day(16), day(17))
    assert ranges(await _missing(client, as_admin)) == []

    middle.status, middle.reversed_at, middle.reversed_by = "reversed", datetime.now(UTC), admin_a[0].id
    middle.reversed_by_name, middle.reversal_reason = "Admin A", "Arquivo errado"
    await db_session.flush()

    assert ranges(await _missing(client, as_admin)) == [nov(9, 15)]


@pytest.mark.parametrize(("marked_from", "days_behind"), [(9, 7), (10, 10)])
async def test_late_days_discount_the_marked_ones(client, as_admin, posted, mark, marked_from, days_behind):
    """Case 09: 3 marked days right after the last one discount; after an open day they do not."""
    await posted(day(2), day(8))
    await mark(day(marked_from), day(marked_from + 2))

    data = (await client.get(STATUS, headers=as_admin)).json()["data"]

    assert (data["posted_until"], data["days_behind"]) == (day(8).isoformat(), days_behind)


async def test_marked_up_to_today_is_never_late(client, as_admin, posted, mark):
    """Case 10, and three marked weeks after the last posting."""
    await posted(date(2026, 10, 20), date(2026, 10, 27))
    await mark(date(2026, 10, 28), TODAY)

    data = (await client.get(STATUS, headers=as_admin)).json()["data"]

    assert (data["days_behind"], data["overdue"]) == (0, False)


async def test_another_company_changes_nothing(client, as_admin, posted, mark, make_posting, company_b, admin_b):
    """Case 11."""
    await posted(day(2), day(3))
    await posted(day(10), day(17))
    await make_posting(company_b, created_by=admin_b[0].id, period_start=date(2026, 10, 1), period_end=day(9))
    await mark(day(4), day(9), company=company_b, actor=admin_b[0].id)

    data = await _missing(client, as_admin)

    assert (data["since"], ranges(data)) == (day(2).isoformat(), [nov(4, 9)])


async def test_roles(client, as_stockist, as_cook, posted, mark):
    """Case 12: the marks are the admin's; the stockist reads the status without any day."""
    await posted(day(2))
    await mark(day(3))

    for headers in (as_stockist, as_cook):
        response = await client.get(URL, headers=headers)
        assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401
    response = await client.get(STATUS, headers=as_stockist)
    assert response.status_code == 200
    assert set(response.json()["data"]) == {
        "posted_until", "last_confirmed_at", "rhythm", "today", "days_behind", "overdue",
    }  # fmt: skip


async def test_four_queries_whatever_the_postings(client, as_admin, posted, mark, db_session):
    """Acceptance: at most four queries."""
    statements = []

    def count(conn, cursor, statement, *args):
        if "sale_" in statement:
            statements.append(statement)

    for number in range(2, 17, 2):
        await posted(day(number))
    await mark(day(3))
    engine = db_session.bind.sync_engine
    event.listen(engine, "before_cursor_execute", count)
    try:
        await _missing(client, as_admin)
    finally:
        event.remove(engine, "before_cursor_execute", count)

    assert 0 < len(statements) <= 4
