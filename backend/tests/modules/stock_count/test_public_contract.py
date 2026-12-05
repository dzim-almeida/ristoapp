"""The public contract of the stock count for the dashboard (Stock-Count 29 §10)."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.stock_count import public as stock_count
from src.modules.stock_count.services.closing_day import operational_day
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, completed
from tests.modules.stock_count.test_cmv_api import at, cuts, day, line, salt  # noqa: F401
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.stock_count.test_reversal_api import counted, reverse

pytestmark = pytest.mark.anyio

NOW = datetime.now(UTC)


@pytest.fixture
def ctx_a(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def validated(make_execution, admin_a):
    """A completed count with its cut `days` ago (company A by default)."""

    async def factory(days: float, completeness: str | None = "complete", company=None, **columns):
        cut = NOW - timedelta(days=days)
        extra = {"completeness": completeness, "missing_items": 0 if completeness == "complete" else 2} if completeness else {}
        return await make_execution(company, **(completed(admin_a) | {"cut_at": cut, "submitted_at": cut} | extra | columns))

    return factory


async def test_the_most_recent_first(db_session, ctx_a, validated):
    """Case 01."""
    made = [await validated(days) for days in (5, 1, 4, 2, 3)]

    found = await stock_count.get_recent_counts(db_session, ctx_a, limit=3)

    assert [ref.execution_id for ref in found] == [made[1].id, made[3].id, made[4].id]
    assert found[0].code == made[1].code and found[0].cut_at == made[1].cut_at


async def test_only_completed_counts_not_reversed(db_session, ctx_a, validated, make_execution, admin_a):
    """Case 02."""
    kept = await validated(1)
    now = datetime.now(UTC)
    await validated(2, reversed_at=now, reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Estorno de teste")
    await make_execution()  # in progress
    await make_execution(status="awaiting_validation", submitted_at=now, cut_at=now)

    found = await stock_count.get_recent_counts(db_session, ctx_a, limit=10)

    assert [ref.execution_id for ref in found] == [kept.id]


async def test_complete_only_and_counts_from_before_the_series(db_session, ctx_a, validated):
    """Case 03."""
    complete = await validated(1)
    partial = await validated(2, "partial")
    old = await validated(3, None)

    every = await stock_count.get_recent_counts(db_session, ctx_a, limit=10)
    only = await stock_count.get_recent_counts(db_session, ctx_a, limit=10, complete_only=True)

    assert [(ref.execution_id, ref.completeness, ref.missing_items) for ref in every] == [
        (complete.id, "complete", 0), (partial.id, "partial", 2), (old.id, "partial", 0),
    ]  # fmt: skip
    assert [ref.execution_id for ref in only] == [complete.id]


async def test_the_same_cut_ties_by_code(db_session, ctx_a, validated):
    """Case 04."""
    first = await validated(1)
    second = await validated(1, cut_at=first.cut_at)

    found = await stock_count.get_recent_counts(db_session, ctx_a, limit=2)

    assert [ref.execution_id for ref in found] == [second.id, first.id]


@pytest.mark.parametrize("limit", [0, 51])
async def test_the_limit(db_session, ctx_a, limit):
    """Case 05."""
    with pytest.raises(ValueError):
        await stock_count.get_recent_counts(db_session, ctx_a, limit=limit)


async def test_the_pendings_are_the_overview(client, as_admin, db_session, ctx_a, validated, make_execution, make_routine):
    """Case 06."""
    await validated(2)
    await make_execution(status="awaiting_validation", submitted_at=NOW, cut_at=NOW)
    await make_routine("Atrasada", starts_on=(NOW - timedelta(days=3)).date())

    pendings = await stock_count.get_count_pendings(db_session, ctx_a)
    overview = (await client.get(f"{STOCK_COUNT_URL}/overview", headers=as_admin)).json()["data"]

    assert (pendings.awaiting_validation, pendings.overdue) == (overview["awaiting_validation"], overview["overdue"])
    assert pendings.last_complete_count_at.isoformat().replace("+00:00", "Z") == overview["last_complete_count_at"].replace("+00:00", "Z")
    assert pendings.awaiting_validation == 1


async def test_without_any_count(db_session, ctx_a):
    """Case 07."""
    assert await stock_count.get_recent_counts(db_session, ctx_a, limit=3) == []
    assert (await stock_count.get_count_pendings(db_session, ctx_a)).last_complete_count_at is None


async def test_the_cmv_equals_the_route(client, as_admin, db_session, ctx_a, cuts, line):  # noqa: F811
    """Case 08."""
    await cuts(at(0), at(7))
    await line("waste", "-32.00", at(3, 12))
    query = stock_count.CmvQuery(start=day(1), end=day(7))

    read = await stock_count.get_period_cmv(db_session, ctx_a, query)
    route = await client.get(f"{STOCK_COUNT_URL}/cmv", params={"start": day(1).isoformat(), "end": day(7).isoformat()}, headers=as_admin)

    assert read.model_dump(mode="json") == route.json()["data"]


async def test_the_report_equals_the_route(client, as_admin, db_session, ctx_a, make_item, with_cost, admin_password):  # noqa: F811
    """Case 09."""
    from src.core.errors import AppError

    tomato = await make_item(name="Tomate")
    await with_cost(tomato, 10000, "0.02")
    await counted(client, as_admin, tomato, "10")
    execution, _ = await counted(client, as_admin, tomato, "9")

    read = await stock_count.get_count_report(db_session, ctx_a, uuid.UUID(execution["id"]))
    route = await client.get(f"{STOCK_COUNT_URL}/executions/{execution['id']}/report", headers=as_admin)

    assert read.model_dump(mode="json") == route.json()["data"]
    assert (await reverse(client, admin_password["headers"], execution)).status_code == 200
    with pytest.raises(AppError) as raised:
        await stock_count.get_count_report(db_session, ctx_a, uuid.UUID(execution["id"]))
    assert raised.value.code == "COUNT_REVERSED"


async def test_another_company_is_apart(db_session, ctx_a, validated, company_b, make_execution):
    """Case 10."""
    await validated(1, company=company_b)
    await make_execution(company_b, status="awaiting_validation", submitted_at=NOW, cut_at=NOW)

    assert await stock_count.get_recent_counts(db_session, ctx_a, limit=3) == []
    pendings = await stock_count.get_count_pendings(db_session, ctx_a)
    assert (pendings.awaiting_validation, pendings.last_complete_count_at) == (0, None)


async def test_the_closing_day_of_a_ref(db_session, ctx_a, validated):
    """Case 10a."""
    declared = await validated(1, closing_day=operational_day(NOW - timedelta(days=1)) - timedelta(days=1))
    plain = await validated(2)

    found = {ref.execution_id: ref.closing_day for ref in await stock_count.get_recent_counts(db_session, ctx_a, limit=5)}

    assert found == {declared.id: declared.closing_day, plain.id: operational_day(plain.cut_at)}


def test_the_calendar_rules():
    """Case 12."""
    from zoneinfo import ZoneInfo

    zone = ZoneInfo(stock_count.DEFAULT_TIMEZONE)
    assert stock_count.operational_day(datetime(2026, 12, 7, 3, 59, tzinfo=zone)) == date(2026, 12, 6)
    assert stock_count.operational_day(datetime(2026, 12, 7, 4, 0, tzinfo=zone)) == date(2026, 12, 7)
    assert (stock_count.OPERATIONAL_DAY_START_HOUR, stock_count.DEFAULT_TIMEZONE, stock_count.CMV_PERIOD_MAX_DAYS) == (
        4, "America/Sao_Paulo", 366,
    )  # fmt: skip
