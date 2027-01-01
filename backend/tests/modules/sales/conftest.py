"""Fixtures of the sales module tests (Sales 01 §6.9).

Companies, roles, headers, items and recipes come from the inventory and recipes tests
(imported by name, which registers them in this folder too).
"""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import delete

from src.modules.sales.database.model import (
    SaleClosedDay,
    SaleColumnProfile,
    SaleOverlapConfirmation,
    SalePosting,
    SalePostingCounter,
    SalePostingLine,
    SalePostingProduct,
    SaleProductLink,
    SaleSettings,
)
from src.modules.sales.services import clock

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
    count_ctx,
    cook_a,
    error,
    headers_of,
    make_category,
    make_conservation_mode,
    group_a,
    group_b,
    link_group_category,
    make_item_group,
    make_item,
    make_lot,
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
    await session.execute(delete(SaleClosedDay).where(SaleClosedDay.company_id == company_id))
    await session.execute(delete(SaleOverlapConfirmation).where(SaleOverlapConfirmation.company_id == company_id))
    await session.execute(delete(SalePostingLine).where(SalePostingLine.company_id == company_id))
    await session.execute(delete(SalePostingProduct).where(SalePostingProduct.company_id == company_id))
    await session.execute(delete(SalePosting).where(SalePosting.company_id == company_id))
    await session.execute(delete(SaleProductLink).where(SaleProductLink.company_id == company_id))
    await session.execute(delete(SaleColumnProfile).where(SaleColumnProfile.company_id == company_id))
    await session.execute(delete(SalePostingCounter).where(SalePostingCounter.company_id == company_id))
    await session.execute(delete(SaleSettings).where(SaleSettings.company_id == company_id))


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
        today = clock.operational_today()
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


# --- the kitchen of the posting specs (Sales 05 §10) ------------------------------------------


@pytest.fixture
async def kitchen(make_item, with_cost, make_lot, make_recipe):
    """Pizza Grande (final dish, yield 1 un): Farinha 300 g, Queijo 200 g, Molho Base 80 ml;
    1/2 Pizza Grande: 150 g, 100 g, 40 ml; Pizza antiga (yield_base 2, which no math uses: Sales 24): Farinha 600 g; Coca Lata
    (resale, un). Farinha 6000 g at 0.010; Queijo 10000 g at 0.030; Molho Base 2000 ml expired
    (OP-2026-079) and 3000 ml valid (OP-2026-080); Coca 40 un at 4.00. Minimum 5000 / 30000."""
    farinha = await make_item(name="Farinha")
    queijo = await make_item(name="Queijo")
    molho = await make_item(name="Molho Base", kind="semi_prepared", base_unit="ml", unit="l")
    coca = await make_item(name="Coca Lata", base_unit="un", unit="un", min_stock=Decimal(10), max_stock=Decimal(100), is_resale=True)
    await with_cost(farinha, 6000, "0.010")
    await with_cost(queijo, 10000, "0.030")
    await with_cost(coca, 40, "4.00")
    expired = await make_lot(molho, code="OP-2026-079", quantity=2000, expires_in=-2, produced_ago=80)
    valid = await make_lot(molho, code="OP-2026-080", quantity=3000, expires_in=48)
    pizza = await make_recipe("Pizza Grande", lines=[(farinha, 300), (queijo, 200), (molho, 80)])
    half = await make_recipe("1/2 Pizza Grande", lines=[(farinha, 150), (queijo, 100), (molho, 40)])
    old = await make_recipe("Pizza antiga", lines=[(farinha, 600)], yield_base=Decimal(2))
    return {
        "farinha": farinha, "queijo": queijo, "molho": molho, "coca": coca,
        "expired": expired, "valid": valid, "pizza": pizza, "half": half, "old": old,
    }  # fmt: skip


SAMPLE_SHA = "b" * 64


def file_body(*rows: dict, sha: str = SAMPLE_SHA, start: date | None = None, end: date | None = None) -> dict:
    """A PostingRequest of a file: rows as the import returned them."""
    today = clock.operational_today()
    return {
        "source": "file",
        "period_start": (start or today).isoformat(),
        "period_end": (end or today).isoformat(),
        "file": {"name": "vendas.csv", "size": 1234, "sha256": sha, "uploaded_at": datetime.now(UTC).isoformat()},
        "rows": list(rows),
    }


def manual_body(*lines: dict, start: date | None = None, end: date | None = None, revenue: str | None = None) -> dict:
    today = clock.operational_today()
    body = {
        "source": "manual",
        "period_start": (start or today).isoformat(),
        "period_end": (end or today).isoformat(),
        "lines": list(lines),
    }
    if revenue is not None:
        body["revenue"] = revenue
    return body


def sold(code: str, name: str, quantity: str, revenue: str | None = "10.00", unit_price: str | None = None) -> dict:
    return {"code": code, "name": name, "quantity": quantity, "revenue": revenue, "unit_price": unit_price}


def recipe_line(recipe, quantity: str) -> dict:
    return {"target_kind": "recipe", "recipe_id": str(recipe.id), "quantity": quantity}


def resale_line(item, quantity: str) -> dict:
    return {"target_kind": "resale_item", "item_id": str(item.id), "quantity": quantity}


@pytest.fixture
def link_recipe(make_link):
    async def link(code: str, recipe, name: str | None = None):
        return await make_link(key=code.lstrip("0") or "0", code=code, name=name or recipe.name.upper(), target_kind="recipe", recipe_id=recipe.id)

    return link


@pytest.fixture
def make_link_committed():
    """A link committed in the company of committed_sales_company (concurrency tests)."""

    async def link(company_data, code: str, recipe):
        from src.modules.sales.database.model import SaleProductLink

        async with company_data["factory"]() as session:
            session.add(
                SaleProductLink(
                    company_id=company_data["company"].id, created_by=company_data["admin_id"], product_key=code,
                    product_code=code, product_name=recipe.name.upper(), target_kind="recipe", recipe_id=recipe.id,
                )  # fmt: skip
            )
            await session.commit()

    return link


async def committed_raw_item(company_data, name: str, grams: int = 50000):
    """A raw item with balance, committed in the company of committed_sales_company."""
    from src.modules.inventory.database.model import InventoryItem, StockMovement
    from src.modules.inventory.public import normalize_name

    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        item = InventoryItem(
            company_id=company.id, created_by=admin_id, category_id=company_data["category"].id, group_id=company_data["group"].id, name=name,
            normalized_name=normalize_name(name), base_unit="g", unit="kg", min_stock=Decimal(5000), max_stock=Decimal(60000),
        )  # fmt: skip
        session.add(item)
        await session.flush()
        session.add(
            StockMovement(
                company_id=company.id, created_by=admin_id, item_id=item.id, movement_type="initial_balance",
                input_quantity=Decimal(grams), input_unit="g", applied_factor=Decimal(1), quantity=Decimal(grams),
                total_value=(Decimal(grams) * Decimal("0.01")).quantize(Decimal("0.01")), unit_cost=Decimal("0.01"),
                average_cost_after=Decimal("0.01"), actor_name="Admin C", balance_after=Decimal(grams),
            )  # fmt: skip
        )
        await session.commit()
    return item
