"""Fixtures of the dashboard tests: companies A and B, the three roles, complete counts on fixed
days and sales postings. Reused from the inventory, stock count and sales tests (imported by name)."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.stock_count.public import operational_day
from tests.modules.inventory.conftest import (  # noqa: F401
    add_balance,
    add_movement,
    admin_a,
    admin_b,
    as_admin,
    as_admin_b,
    as_cook,
    as_stockist,
    category_a,
    company_a,
    company_b,
    cook_a,
    error,
    headers_of,
    make_category,
    make_conservation_mode,
    make_item,
    make_lot,
    stockist_a,
    with_cost,
)
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.conftest import completed, make_execution  # noqa: F401

DASHBOARD_URL = "/api/v1/dashboard"
ZONE = ZoneInfo("America/Sao_Paulo")


def today() -> date:
    return operational_day(datetime.now(UTC))


def local(day: date, hour: int = 22) -> datetime:
    """A local instant of an operational day (22:00 is inside the day)."""
    return datetime.combine(day, time(hour), tzinfo=ZONE)


@pytest.fixture
def ctx_a(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def complete_count(make_execution, admin_a):
    """A complete count validated, cut at 22:00 local of the given day (company A by default);
    `closing_day` declared when given."""

    async def factory(day: date, *, company=None, closing_day: date | None = None, **columns):
        cut = local(day)
        values = completed(admin_a) | {
            "cut_at": cut, "submitted_at": cut, "completeness": "complete", "missing_items": 0, "closing_day": closing_day,
        }  # fmt: skip
        return await make_execution(company, **(values | columns))

    return factory


def days_ago(days: int) -> date:
    return today() - timedelta(days=days)
