"""Fixtures of the inventory module tests: companies A and B, the three roles and factories.

Companies and members come from the team test helpers (imported, not changed).
"""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import Company
from src.modules.inventory.database.model import InventoryAuditLog, InventoryCategory
from src.modules.inventory.normalization import normalize_name
from tests.modules.team.conftest import bearer, create_company, create_member


@pytest.fixture
async def company_a(db_session) -> Company:
    return await create_company(db_session, "Trattoria A")


@pytest.fixture
async def company_b(db_session) -> Company:
    return await create_company(db_session, "Bistro B")


@pytest.fixture
async def admin_a(db_session, company_a):
    return await create_member(db_session, company_a, name="Admin A", role="admin")


@pytest.fixture
async def stockist_a(db_session, company_a):
    return await create_member(db_session, company_a, name="Estoquista A", role="stockist")


@pytest.fixture
async def cook_a(db_session, company_a):
    return await create_member(db_session, company_a, name="Cozinheiro A", role="cook")


@pytest.fixture
async def admin_b(db_session, company_b):
    return await create_member(db_session, company_b, name="Admin B", role="admin")


@pytest.fixture
def as_admin(admin_a, company_a) -> dict[str, str]:
    return bearer(admin_a[0], company_a, "admin")


@pytest.fixture
def as_stockist(stockist_a, company_a) -> dict[str, str]:
    return bearer(stockist_a[0], company_a, "stockist")


@pytest.fixture
def as_cook(cook_a, company_a) -> dict[str, str]:
    return bearer(cook_a[0], company_a, "cook")


@pytest.fixture
def headers_of(as_admin, as_stockist, as_cook) -> dict[str, dict[str, str]]:
    """Headers of company A by role name, for tests parametrized by role."""
    return {"admin": as_admin, "stockist": as_stockist, "cook": as_cook}


@pytest.fixture
def as_admin_b(admin_b, company_b) -> dict[str, str]:
    return bearer(admin_b[0], company_b, "admin")


async def insert_category(
    session: AsyncSession, company: Company, created_by, *, name: str, is_active: bool = True
) -> InventoryCategory:
    category = InventoryCategory(
        company_id=company.id,
        created_by=created_by,
        name=name,
        normalized_name=normalize_name(name),
        is_active=is_active,
    )
    session.add(category)
    await session.flush()
    return category


@pytest.fixture
def make_category(db_session, admin_a, admin_b, company_a):
    """Insert a category straight into the database (company A by default)."""

    async def factory(company: Company | None = None, *, name: str, is_active: bool = True):
        company = company or company_a
        creator = admin_a[0].id if company.id == company_a.id else admin_b[0].id
        return await insert_category(db_session, company, creator, name=name, is_active=is_active)

    return factory


@pytest.fixture
def audit_rows(db_session):
    """Audit log of a company, oldest first."""

    async def read(company: Company) -> list[InventoryAuditLog]:
        result = await db_session.scalars(
            select(InventoryAuditLog)
            .where(InventoryAuditLog.company_id == company.id)
            .order_by(InventoryAuditLog.created_at, InventoryAuditLog.id)
        )
        return list(result)

    return read


def error(response) -> dict:
    return response.json()["error"]
