"""GET /api/v1/production/orders/summary (Production 03 §10, cases 11 to 14)."""

from datetime import datetime, timedelta, timezone

import pytest

from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio

URL = f"{ORDERS_URL}/summary"
BRASILIA = timezone(timedelta(hours=-3))


def _day(offset_days: int = 0) -> dict[str, str]:
    """Start and end of a local day in −03:00, as the browser sends them (F13)."""
    start = datetime.now(BRASILIA).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=offset_days)
    return {"day_from": start.isoformat(), "day_to": (start + timedelta(days=1)).isoformat()}


async def _summary(client, headers, params) -> dict:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_cards_of_today(client, as_cook, five_orders):
    """Case 11."""
    assert await _summary(client, as_cook, _day()) == {"pending_count": 1, "completed_count": 2, "cancelled_count": 2}


async def test_pending_orders_ignore_the_period(client, as_cook, five_orders):
    """Case 12: yesterday (D2)."""
    assert await _summary(client, as_cook, _day(-1)) == {"pending_count": 1, "completed_count": 0, "cancelled_count": 0}


async def test_an_invalid_period_is_refused(client, as_cook):
    """Case 13."""
    today = _day()
    reversed_period = {"day_from": today["day_to"], "day_to": today["day_from"]}
    same = {"day_from": today["day_from"], "day_to": today["day_from"]}
    naive = {"day_from": "2026-10-29T00:00:00", "day_to": "2026-10-30T00:00:00"}

    for params in (reversed_period, same, naive, {}):
        response = await client.get(URL, params=params, headers=as_cook)
        assert response.status_code == 422, params
    response = await client.get(URL, params=reversed_period, headers=as_cook)
    assert [detail["field"] for detail in response.json()["error"]["details"]] == ["day_to"]


async def test_another_company_counts_nothing(client, as_admin_b, five_orders):
    """Case 14."""
    assert await _summary(client, as_admin_b, _day()) == {"pending_count": 0, "completed_count": 0, "cancelled_count": 0}
