"""Fixtures of the sales module tests (Sales 01 §6.9).

Companies, roles, headers, items and recipes come from the inventory and recipes tests
(imported by name, which registers them in this folder too).
"""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import delete, select

from src.modules.sales.database.model import (
    SaleColumnProfile,
    SalePosting,
    SalePostingCounter,
    SalePostingLine,
    SalePostingProduct,
    SaleProductLink,
    SaleShortfallResolution,
)

# Fixtures of the inventory and recipes tests reused here
from tests.modules.inventory.conftest import (  # noqa: F401
    add_balance,
    add_movement,
    add_unlotted,
    admin_a,
    admin_b,
    admin_password,
    as_admin,
    as_admin_b,
    as_cook,
    as_stockist,
    audit_rows,
    category_a,
    committed_company,
    company_a,
    company_b,
    cook_a,
    error,
    headers_of,
    make_category,
    make_conservation_mode,
    make_item,
    make_lot,
    make_reservation,
    make_separation,
    stockist_a,
    usage_checks,
    with_cost,
)
from tests.modules.recipes.conftest import (  # noqa: F401
    ctx,
    make_recipe,
    make_recipe_category,
    purge_recipes,
    security_ctx,
)

SALES_URL = "/api/v1/sales"


async def purge_sales(session, company_id) -> None:
    """Remove the sales data of a company committed by a test, before the inventory's
    purge_company (the sales tables hold RESTRICT foreign keys to items and recipes)."""
    lines = select(SalePostingLine.id).where(SalePostingLine.company_id == company_id)
    await session.execute(delete(SaleShortfallResolution).where(SaleShortfallResolution.posting_line_id.in_(lines)))
    await session.execute(delete(SalePostingLine).where(SalePostingLine.company_id == company_id))
    await session.execute(delete(SalePostingProduct).where(SalePostingProduct.company_id == company_id))
    await session.execute(delete(SalePosting).where(SalePosting.company_id == company_id))
    await session.execute(delete(SaleProductLink).where(SaleProductLink.company_id == company_id))
    await session.execute(delete(SaleColumnProfile).where(SaleColumnProfile.company_id == company_id))
    await session.execute(delete(SalePostingCounter).where(SalePostingCounter.company_id == company_id))


@pytest.fixture
async def committed_sales_company(committed_company):
    """The inventory's committed_company, with the sales data and the recipes removed before its
    own cleanup."""
    yield committed_company
    async with committed_company["factory"]() as session:
        await purge_sales(session, committed_company["company"].id)
        await purge_recipes(session, committed_company["company"].id)
        await session.commit()


@pytest.fixture
def make_posting(db_session, company_a, admin_a):
    """Insert a minimal SalePosting (confirmed, manual, today, company A, by admin A); columns
    given override the defaults."""
    numbers: dict = {}

    async def factory(company=None, **columns) -> SalePosting:
        company = company or company_a
        today = datetime.now(UTC).date()
        numbers[company.id] = numbers.get(company.id, 0) + 1
        values = {
            "company_id": company.id,
            "created_by": columns.pop("created_by", admin_a[0].id),
            "code_year": today.year,
            "code_number": numbers[company.id],
            "status": "confirmed",
            "source": "manual",
            "period_start": today,
            "period_end": today,
            "created_by_name": "Admin A",
            "total_units": Decimal("0"),
            "covered_units": Decimal("0"),
        }
        posting = SalePosting(**(values | columns))
        db_session.add(posting)
        await db_session.flush()
        return posting

    return factory


@pytest.fixture
def make_link(db_session, company_a, admin_a):
    """Insert a SaleProductLink (company A by default)."""

    async def factory(company=None, *, key: str = "1577", code: str | None = None, name: str = "Pizza Grande", **columns):
        company = company or company_a
        link = SaleProductLink(
            company_id=company.id,
            created_by=columns.pop("created_by", admin_a[0].id),
            product_key=key,
            product_code=code or key,
            product_name=name,
            **({"target_kind": "ignore"} | columns),
        )
        db_session.add(link)
        await db_session.flush()
        return link

    return factory


def a_date(day: int) -> date:
    return date(2026, 11, day)
