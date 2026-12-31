"""Days without sales (Sales 26 §10; decisions 212 to 215)."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from src.modules.sales import errors
from src.modules.sales.database.model import SaleClosedDay
from src.modules.sales.services import planning
from src.modules.stock_count.services import cmv
from src.modules.sales.services import clock as sales_clock
from tests.modules.sales.conftest import SALES_URL, file_body, manual_body, recipe_line, sold

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/closed-days"
POSTINGS = f"{SALES_URL}/postings"
ZONE = ZoneInfo("America/Sao_Paulo")
NOW = datetime(2026, 11, 20, 12, 0, tzinfo=ZONE)
TODAY = NOW.date()


def error(response) -> dict:
    return response.json()["error"]


def day(number: int) -> date:
    return date(2026, 11, number)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """The module's "now"; a test moves it with clock(moment)."""

    def set_now(moment: datetime) -> None:
        monkeypatch.setattr(sales_clock, "now_utc", lambda: moment)

    set_now(NOW)
    return set_now


async def mark(client, headers, start: date, end: date | None = None):
    return await client.post(URL, json={"start": start.isoformat(), "end": (end or start).isoformat()}, headers=headers)


async def marked(client, headers, start: date = day(1), end: date = day(30)) -> list[dict]:
    response = await client.get(URL, params={"start": start.isoformat(), "end": end.isoformat()}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def days_of(client, headers) -> list[str]:
    return [row["day"] for row in await marked(client, headers)]


async def rows(db_session) -> list[SaleClosedDay]:
    stmt = select(SaleClosedDay).order_by(SaleClosedDay.day, SaleClosedDay.created_at).execution_options(populate_existing=True)
    return list(await db_session.scalars(stmt))


@pytest.fixture
def sell(client, as_admin, kitchen):
    """Confirm a manual entry of one pizza over [start, end]."""

    async def confirm(start: date, end: date | None = None, headers: dict | None = None) -> dict:
        body = manual_body(recipe_line(kitchen["pizza"], "1"), start=start, end=end or start)
        response = await client.post(POSTINGS, json=body, headers=headers or as_admin)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    return confirm


async def test_mark_one_day(client, as_admin, admin_a):
    """Case 01."""
    response = await mark(client, as_admin, day(9))

    assert response.status_code == 201, response.text
    [row] = response.json()["data"]
    assert (row["day"], row["created_by_name"]) == ("2026-11-09", admin_a[0].name)
    assert row["created_at"]
    assert await days_of(client, as_admin) == ["2026-11-09"]


async def test_mark_a_run_of_days(client, as_admin, db_session):
    """Case 02."""
    response = await mark(client, as_admin, day(9), day(11))

    assert [row["day"] for row in response.json()["data"]] == ["2026-11-09", "2026-11-10", "2026-11-11"]
    assert len(await rows(db_session)) == 3


async def test_marking_again_keeps_the_first_author(client, as_admin, admin_a, admin_password, db_session):
    """Case 03 (D2)."""
    await mark(client, as_admin, day(10))

    response = await mark(client, admin_password["headers"], day(9), day(11))

    assert response.status_code == 201, response.text
    authors = {row["day"]: row["created_by_name"] for row in response.json()["data"]}
    assert authors == {"2026-11-09": "Gerente A", "2026-11-10": admin_a[0].name, "2026-11-11": "Gerente A"}
    assert len(await rows(db_session)) == 3


@pytest.mark.parametrize("period", [(9, 9), (7, 13)], ids=["one day", "weekly"])
async def test_a_day_with_sales_is_refused(client, as_admin, db_session, sell, period):
    """Case 04 (decision 213)."""
    posting = await sell(day(period[0]), day(period[1]))

    response = await mark(client, as_admin, day(9))

    assert response.status_code == 409, response.text
    assert error(response)["code"] == "DAY_HAS_SALES"
    assert posting["code"] in error(response)["message"]
    assert error(response)["details"] == [{"field": posting["id"], "message": posting["code"]}]
    assert await rows(db_session) == []


async def test_a_run_with_one_sold_day_marks_nothing(client, as_admin, db_session, sell):
    """Case 05."""
    await sell(day(10))

    response = await mark(client, as_admin, day(9), day(10))

    assert response.status_code == 409, response.text
    assert await rows(db_session) == []


async def test_a_day_covered_only_by_a_cancelled_posting_is_free(client, as_admin, sell):
    """Case 06."""
    posting = await sell(day(9))
    await client.post(f"{POSTINGS}/{posting['id']}/reversal", json={"reason": "Lançado por engano"}, headers=as_admin)

    response = await mark(client, as_admin, day(9))

    assert response.status_code == 201, response.text


@pytest.mark.parametrize("hour, today", [(3, 19), (5, 20)])
async def test_today_is_the_operational_day(client, as_admin, clock, hour, today):
    """Case 07: before 4 a.m. the calendar day has not started yet."""
    clock(datetime(2026, 11, 20, hour, 0, tzinfo=ZONE))

    accepted = await mark(client, as_admin, day(today))
    refused = await mark(client, as_admin, day(today + 1))

    assert accepted.status_code == 201, accepted.text
    assert (refused.status_code, error(refused)["code"], error(refused)["field"]) == (422, "CLOSED_DAYS_INVALID", "end")


async def test_the_limits_of_a_marking(client, as_admin, db_session):
    """Case 08 (decision 215)."""
    oldest = TODAY - timedelta(days=366)
    assert (await mark(client, as_admin, oldest)).status_code == 201
    older = await mark(client, as_admin, oldest - timedelta(days=1))
    assert (older.status_code, error(older)["code"], error(older)["field"]) == (422, "CLOSED_DAYS_INVALID", "start")

    longest = await mark(client, as_admin, date(2026, 9, 1), date(2026, 10, 1))  # 31 days
    assert longest.status_code == 201, longest.text
    too_long = await mark(client, as_admin, date(2026, 7, 1), date(2026, 8, 1))  # 32 days
    assert (too_long.status_code, error(too_long)["code"]) == (422, "CLOSED_DAYS_INVALID")

    reversed_range = await mark(client, as_admin, day(10), day(9))
    assert (reversed_range.status_code, error(reversed_range)["code"]) == (422, "CLOSED_DAYS_INVALID")
    assert len(await rows(db_session)) == 32  # the accepted ones only


@pytest.mark.parametrize(
    "start, end, code",
    [("2026-11-10", "2026-11-09", "PERIOD_INVALID"), ("2025-11-01", "2026-11-09", "PERIOD_TOO_LONG")],
)
async def test_the_list_refuses_a_bad_period(client, as_admin, start, end, code):
    response = await client.get(URL, params={"start": start, "end": end}, headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, code, "end")


async def test_unmark_a_day(client, as_admin, admin_a, db_session):
    """Case 09: the row stays, with who undid it."""
    await mark(client, as_admin, day(9))

    response = await client.delete(f"{URL}/2026-11-09", headers=as_admin)

    assert response.status_code == 204, response.text
    assert await days_of(client, as_admin) == []
    [row] = await rows(db_session)
    assert (row.removed_by, row.removed_by_name) == (admin_a[0].id, admin_a[0].name)
    assert row.removed_at >= row.created_at


async def test_unmark_a_day_that_is_not_marked(client, as_admin):
    """Case 10."""
    never = await client.delete(f"{URL}/2026-11-09", headers=as_admin)
    await mark(client, as_admin, day(9))
    await client.delete(f"{URL}/2026-11-09", headers=as_admin)
    twice = await client.delete(f"{URL}/2026-11-09", headers=as_admin)

    for response in (never, twice):
        assert (response.status_code, error(response)["code"]) == (404, "CLOSED_DAY_NOT_FOUND")


async def test_mark_again_after_unmarking(client, as_admin, db_session):
    """Case 11."""
    await mark(client, as_admin, day(9))
    await client.delete(f"{URL}/2026-11-09", headers=as_admin)

    response = await mark(client, as_admin, day(9))

    assert response.status_code == 201, response.text
    assert [row.removed_at is None for row in await rows(db_session)].count(True) == 1
    assert len(await rows(db_session)) == 2


async def test_the_preview_lists_the_days_it_will_undo(client, as_admin, kitchen, db_session):
    """Case 12 (decision 214)."""
    await mark(client, as_admin, day(11))
    await mark(client, as_admin, day(9))
    body = manual_body(recipe_line(kitchen["pizza"], "1"), start=day(9), end=day(12))

    response = await client.post(f"{POSTINGS}/preview", json=body, headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["closed_days"] == ["2026-11-09", "2026-11-11"]
    assert [row.removed_at for row in await rows(db_session)] == [None, None]


async def test_confirming_undoes_the_marks_of_the_period(client, as_admin, admin_a, admin_password, db_session, sell):
    """Cases 13 and 15: undone by whoever confirms; cancelling does not bring them back."""
    await mark(client, as_admin, day(9))
    await mark(client, as_admin, day(11))
    await mark(client, as_admin, day(15))

    posting = await sell(day(9), day(12), headers=admin_password["headers"])

    assert await days_of(client, as_admin) == ["2026-11-15"]
    undone = [row for row in await rows(db_session) if row.removed_at is not None]
    assert [(row.day, row.removed_by_name) for row in undone] == [(day(9), "Gerente A"), (day(11), "Gerente A")]

    reversal = await client.post(
        f"{POSTINGS}/{posting['id']}/reversal", json={"reason": "Lançado por engano"}, headers=as_admin
    )
    assert reversal.status_code == 200, reversal.text
    assert await days_of(client, as_admin) == ["2026-11-15"]


async def test_a_refused_confirmation_keeps_the_mark(client, as_admin, kitchen, link_recipe, db_session):
    """Case 14: the same file again, on a period with a marked day."""
    await link_recipe("1577", kitchen["pizza"])
    body = file_body(sold("001577", "PIZZA GRANDE", "1"), start=day(8), end=day(8))
    assert (await client.post(POSTINGS, json=body, headers=as_admin)).status_code == 201
    await mark(client, as_admin, day(9))
    again = file_body(sold("001577", "PIZZA GRANDE", "1"), start=day(9), end=day(9))

    response = await client.post(POSTINGS, json=again, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "FILE_ALREADY_POSTED")
    assert await days_of(client, as_admin) == ["2026-11-09"]


async def test_a_failure_after_the_marks_were_undone_brings_them_back(client, as_admin, sell, kitchen, monkeypatch):
    """Case 14, the other half: the undo belongs to the transaction of the confirmation."""
    await mark(client, as_admin, day(9))

    def fail(*args, **kwargs):
        raise errors.nothing_to_post()

    monkeypatch.setattr(planning, "expected_lines", fail)
    body = manual_body(recipe_line(kitchen["pizza"], "1"), start=day(9), end=day(9))

    response = await client.post(POSTINGS, json=body, headers=as_admin)

    assert response.status_code == 422, response.text
    assert await days_of(client, as_admin) == ["2026-11-09"]


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin_touches_the_days(client, headers_of, db_session, role):
    """Case 16."""
    headers = headers_of[role]
    responses = [
        await client.get(URL, params={"start": "2026-11-01", "end": "2026-11-30"}, headers=headers),
        await mark(client, headers, day(9)),
        await client.delete(f"{URL}/2026-11-09", headers=headers),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(403, "FORBIDDEN_ROLE")] * 3
    assert await rows(db_session) == []


async def test_another_company_has_its_own_days(client, as_admin, as_admin_b, company_b, make_item, make_category, make_recipe):
    """Case 17."""
    await mark(client, as_admin, day(9))
    category = await make_category(company_b, name="Secos B")
    flour = await make_item(company=company_b, category=category, name="Farinha B")
    pizza = await make_recipe("Pizza B", company=company_b, lines=[(flour, 300)])

    assert await days_of(client, as_admin_b) == []
    unmarked = await client.delete(f"{URL}/2026-11-09", headers=as_admin_b)
    assert (unmarked.status_code, error(unmarked)["code"]) == (404, "CLOSED_DAY_NOT_FOUND")
    body = manual_body(recipe_line(pizza, "1"), start=day(9), end=day(9))
    confirmed = await client.post(POSTINGS, json=body, headers=as_admin_b)
    assert confirmed.status_code == 201, confirmed.text
    assert (await mark(client, as_admin_b, day(10))).status_code == 201

    assert await days_of(client, as_admin) == ["2026-11-09"]


@pytest.mark.parametrize("hour, minute", [(3, 59), (4, 0), (11, 59), (23, 0)])
async def test_the_day_turns_as_in_the_stock_count(clock, hour, minute):
    """Case 21: the 4 a.m. rule is copied from the stock count, which sales cannot import (D4)."""
    moment = datetime(2026, 11, 20, hour, minute, tzinfo=ZONE)
    clock(moment)

    assert sales_clock.operational_today() == cmv.operational_day(moment)
