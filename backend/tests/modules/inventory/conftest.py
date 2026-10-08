"""Fixtures of the inventory module tests: companies A and B, the three roles and factories.

Companies and members come from the team test helpers (imported, not changed).
"""

from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database.model import Company
from src.modules.inventory.database.model import (
    InventoryAuditLog,
    InventoryCategory,
    InventoryItem,
    InventoryItemPackage,
    StockMovement,
)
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


@pytest.fixture
async def category_a(make_category) -> InventoryCategory:
    """Active category of company A used by the item tests."""
    return await make_category(name="Secos")


def _creator_of(company: Company, company_a: Company, admin_a, admin_b):
    return admin_a[0].id if company.id == company_a.id else admin_b[0].id


@pytest.fixture
def make_item(db_session, company_a, admin_a, admin_b, category_a):
    """Insert an item straight into the database (company A, base g shown in kg by default).
    min_stock and max_stock are in the base unit."""

    async def factory(company: Company | None = None, category: InventoryCategory | None = None, **overrides):
        company = company or company_a
        name = overrides.pop("name", "Milho em conserva")
        sku = overrides.pop("sku", None)
        values = {
            "company_id": company.id,
            "created_by": _creator_of(company, company_a, admin_a, admin_b),
            "category_id": (category or category_a).id,
            "name": name,
            "normalized_name": normalize_name(name),
            "sku": sku,
            "normalized_sku": sku.casefold() if sku else None,
            "base_unit": "g",
            "unit": "kg",
            "valuation_method": "moving_average",
            "min_stock": Decimal(5000),
            "max_stock": Decimal(30000),
        }
        item = InventoryItem(**(values | overrides))
        db_session.add(item)
        await db_session.flush()
        return item

    return factory


@pytest.fixture
def make_package(db_session, company_a, admin_a, admin_b):
    async def factory(item: InventoryItem, *, name: str = "Lata", factor: str = "1200", is_active: bool = True):
        package = InventoryItemPackage(
            company_id=item.company_id,
            created_by=item.created_by,
            item_id=item.id,
            name=name,
            normalized_name=normalize_name(name),
            factor=Decimal(factor),
            is_active=is_active,
        )
        db_session.add(package)
        await db_session.flush()
        return package

    return factory


@pytest.fixture
def add_movement(db_session):
    """Insert a ledger line straight into the database (quantities in the base unit)."""

    async def factory(item: InventoryItem, **fields) -> StockMovement:
        quantity = Decimal(str(fields.pop("quantity", "1000")))
        values = {
            "company_id": item.company_id,
            "created_by": item.created_by,
            "item_id": item.id,
            "movement_type": "initial_balance",
            "input_quantity": quantity,
            "input_unit": "g",
            "applied_factor": Decimal(1),
            "quantity": quantity,
        }
        movement = StockMovement(**(values | fields))
        db_session.add(movement)
        await db_session.flush()
        return movement

    return factory


@pytest.fixture
def item_payload(category_a):
    """The body of Inventory 02 §4.2 with an active category of company A."""

    def build(**overrides) -> dict:
        body = {
            "name": "Milho em conserva",
            "sku": "PRD-00124",
            "category_id": str(category_a.id),
            "description": "Peso drenado. Marca preferida: Exemplo.",
            "unit": "kg",
            "valuation_method": "moving_average",
            "min_stock": "5",
            "max_stock": "30",
            "packages": [
                {"name": "Lata", "factor": {"quantity": "1.2", "unit": "kg"}},
                {"name": "Caixa", "factor": {"quantity": "14.4", "unit": "kg"}},
            ],
            "initial_stock": {"quantity": "10", "package_index": 0},
            "initial_cost": {"total_value": "129.00"},
        }
        return body | overrides

    return build


def error(response) -> dict:
    return response.json()["error"]


# Inventory 03 §10: one item per stock level (minimum 5,000 g, maximum 30,000 g), cost R$ 0.01/g
LEVEL_SCENARIO = [
    ("Açúcar", 0, True),
    ("Batata", 1500, True),
    ("Cebola", 2500, True),
    ("Damasco", 4000, True),
    ("Ervilha", 10000, True),
    ("Farinha", 40000, True),
    ("Gengibre", 1000, False),
]
SCENARIO_COST = Decimal("0.01")


@pytest.fixture
def add_balance(add_movement):
    """Initial balance in grams at R$ 0.01/g (no line for a zero balance)."""

    async def factory(item: InventoryItem, grams: int, cost: Decimal = SCENARIO_COST):
        if grams == 0:
            return None
        return await add_movement(
            item,
            quantity=str(grams),
            total_value=(Decimal(grams) * cost).quantize(Decimal("0.01")),
            unit_cost=cost,
            average_cost_after=cost,
        )

    return factory


@pytest.fixture
async def level_scenario(make_item, add_balance) -> dict[str, InventoryItem]:
    items = {}
    for name, grams, is_active in LEVEL_SCENARIO:
        item = await make_item(name=name, is_active=is_active)
        await add_balance(item, grams)
        items[name] = item
    return items
