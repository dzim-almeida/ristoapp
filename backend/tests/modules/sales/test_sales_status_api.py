"""Sales status and posting rhythm (Sales 09 §10, cases 01 to 22). today is fixed on 2026-11-18."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.modules.sales.database.model import SaleSettings
from src.modules.sales.services import clock
from tests.modules.operational.conftest import API as DEVICE_API
from tests.modules.operational.conftest import device_cookie, make_device  # noqa: F401
from tests.modules.sales.conftest import SALES_URL

pytestmark = pytest.mark.anyio

STATUS, SETTINGS = f"{SALES_URL}/status", f"{SALES_URL}/settings"
TODAY = date(2026, 11, 18)


def error(response) -> dict:
    return response.json()["error"]


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    noon = datetime(TODAY.year, TODAY.month, TODAY.day, 15, tzinfo=UTC)  # noon in São Paulo
    monkeypatch.setattr(clock, "now_utc", lambda: noon)


async def _status(client, headers) -> dict:
    response = await client.get(STATUS, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def _rhythm(client, headers, rhythm: str):
    return await client.patch(SETTINGS, json={"rhythm": rhythm}, headers=headers)


def _reversed(admin_a) -> dict:
    return {"status": "reversed", "reversed_at": datetime.now(UTC), "reversed_by": admin_a[0].id, "reversed_by_name": "Admin A", "reversal_reason": "Arquivo errado"}


async def test_without_postings(client, as_admin):
    """Case 01."""
    data = await _status(client, as_admin)

    assert (data["posted_until"], data["days_behind"], data["overdue"], data["rhythm"], data["today"]) == (None, None, False, "weekly", "2026-11-18")


@pytest.mark.parametrize(("end", "days", "overdue"), [(date(2026, 11, 9), 9, False), (date(2026, 11, 8), 10, True)])
async def test_weekly_overdue_is_strict(client, as_admin, make_posting, end, days, overdue):
    """Cases 02 and 03."""
    await make_posting(period_start=end - timedelta(days=6), period_end=end)

    data = await _status(client, as_admin)

    assert (data["posted_until"], data["days_behind"], data["overdue"]) == (end.isoformat(), days, overdue)


@pytest.mark.parametrize(("rhythm", "days", "overdue"), [("daily", 2, False), ("daily", 3, True), ("monthly", 35, False), ("monthly", 36, True)])
async def test_daily_and_monthly(client, as_admin, make_posting, rhythm, days, overdue):
    """Cases 04 and 05."""
    await _rhythm(client, as_admin, rhythm)
    end = TODAY - timedelta(days=days)
    await make_posting(period_start=end, period_end=end)

    assert (await _status(client, as_admin))["overdue"] is overdue


async def test_the_latest_figures(client, as_admin, make_posting):
    """Case 06: the largest period end and confirmation, not the last row inserted."""
    late = datetime(2026, 11, 17, 12, tzinfo=UTC)
    await make_posting(period_start=date(2026, 11, 10), period_end=date(2026, 11, 16), confirmed_at=late)
    await make_posting(period_start=date(2026, 11, 1), period_end=date(2026, 11, 7), confirmed_at=late - timedelta(days=5))

    data = await _status(client, as_admin)

    assert (data["posted_until"], datetime.fromisoformat(data["last_confirmed_at"])) == ("2026-11-16", late)


async def test_reversals_move_the_status_back(client, as_admin, make_posting, admin_a, db_session):
    """Cases 07 and 08."""
    older = await make_posting(period_start=date(2026, 11, 1), period_end=date(2026, 11, 7))
    last = await make_posting(period_start=date(2026, 11, 8), period_end=date(2026, 11, 14))
    for column, value in _reversed(admin_a).items():
        setattr(last, column, value)
    await db_session.flush()

    back = await _status(client, as_admin)
    for column, value in _reversed(admin_a).items():
        setattr(older, column, value)
    await db_session.flush()
    none = await _status(client, as_admin)

    assert back["posted_until"] == "2026-11-07"
    assert (none["posted_until"], none["overdue"]) == (None, False)


async def test_a_period_ending_tomorrow(client, as_admin, make_posting):
    """Case 09."""
    await make_posting(period_start=TODAY, period_end=TODAY + timedelta(days=1))

    data = await _status(client, as_admin)

    assert (data["days_behind"], data["overdue"]) == (0, False)


async def test_another_company_does_not_count(client, as_admin, make_posting, company_b, admin_b):
    """Case 10."""
    await make_posting(company_b, created_by=admin_b[0].id, period_start=TODAY, period_end=TODAY)

    assert (await _status(client, as_admin))["posted_until"] is None


async def test_roles(client, as_stockist, as_cook):
    """Cases 11 to 14."""
    assert (await client.get(STATUS, headers=as_stockist)).status_code == 200
    calls = [("get", STATUS, None), ("get", SETTINGS, None), ("patch", SETTINGS, {"rhythm": "daily"})]
    for method, url, body in calls:
        response = await client.request(method, url, json=body, headers=as_cook)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE"), url
        assert (await client.request(method, url, json=body)).status_code == 401
    for method, url, body in calls[1:]:
        response = await client.request(method, url, json=body, headers=as_stockist)
        assert response.status_code == 403, url


async def test_settings(client, as_admin, db_session, admin_a):
    """Cases 15, 16 and 17."""
    default = (await client.get(SETTINGS, headers=as_admin)).json()["data"]
    first = await _rhythm(client, as_admin, "monthly")
    row = await db_session.scalar(select(SaleSettings))
    first_update = row.updated_at
    await _rhythm(client, as_admin, "daily")
    current = (await client.get(SETTINGS, headers=as_admin)).json()["data"]

    assert (default, first.status_code, first.json()["data"]) == ({"rhythm": "weekly"}, 200, {"rhythm": "monthly"})
    assert current == {"rhythm": "daily"}
    assert await db_session.scalar(select(func.count()).select_from(SaleSettings)) == 1
    row = await db_session.scalar(select(SaleSettings).execution_options(populate_existing=True))
    assert (row.updated_by, row.updated_at >= first_update) == (admin_a[0].id, True)


@pytest.mark.parametrize("body", [{"rhythm": "yearly"}, {}, {"rhythm": "daily", "other": 1}])
async def test_invalid_settings(client, as_admin, body):
    """Case 18."""
    response = await client.patch(SETTINGS, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_the_rhythm_is_per_company(client, as_admin, as_admin_b):
    """Case 19."""
    await _rhythm(client, as_admin, "monthly")

    assert (await client.get(SETTINGS, headers=as_admin_b)).json()["data"] == {"rhythm": "weekly"}


async def test_no_cache(client, as_admin):
    """Case 20."""
    for method, url, body in (("get", STATUS, None), ("get", SETTINGS, None), ("patch", SETTINGS, {"rhythm": "weekly"})):
        assert (await client.request(method, url, json=body, headers=as_admin)).headers["cache-control"] == "no-store"


async def test_the_kitchen_device_never_reaches_sales(client, make_device):
    """Case 21."""
    _, token = await make_device()
    for method, url, body in (("get", STATUS, None), ("get", SETTINGS, None), ("patch", SETTINGS, {"rhythm": "daily"})):
        response = await client.request(method, url, json=body, headers=device_cookie(token))
        assert response.status_code in (401, 403), url
    assert (await client.get(f"{DEVICE_API}/sales/status", headers=device_cookie(token))).status_code == 404


def test_operational_never_imports_sales():
    """Case 21 (architecture)."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[3] / "src" / "modules" / "operational"
    assert not [path for path in root.rglob("*.py") if "src.modules.sales" in path.read_text()]


async def test_the_rhythm_check(db_session, company_a):
    """Case 22."""
    with pytest.raises(IntegrityError) as raised:
        async with db_session.begin_nested():
            db_session.add(SaleSettings(company_id=company_a.id, rhythm="yearly"))
            await db_session.flush()

    assert raised.value.orig.diag.constraint_name == "ck_sales_settings_rhythm_valid"
