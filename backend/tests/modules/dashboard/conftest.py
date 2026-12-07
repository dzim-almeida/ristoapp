"""Fixtures of the dashboard tests: companies A and B, the three roles and a ledger with real closings on
fixed days (the closings of the stock count tests, see `tests/modules/stock_count/cycle_world.py`)."""

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from tests.modules.inventory.conftest import (  # noqa: F401
    ADMIN_PASSWORD,
    add_balance,
    add_movement,
    admin_a,
    admin_b,
    admin_password,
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
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.conftest import completed, make_execution  # noqa: F401
from tests.modules.stock_count.cycle_world import at, close_at, put  # noqa: F401

DASHBOARD_URL = "/api/v1/dashboard"


@pytest.fixture
def ctx_a(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
async def stock(make_item, add_movement):
    """Beef, cheese and salt with a few dated lines, so that a closing measures something."""
    items = {name: await make_item(name=name) for name in ("Carne", "Queijo", "Sal")}
    await put(add_movement, items["Carne"], "initial_balance", "1000.00", 0, cost="0.04")
    await put(add_movement, items["Carne"], "purchase", "400.00", 3, cost="0.04")
    await put(add_movement, items["Queijo"], "initial_balance", "600.00", 0, cost="0.06")
    return items
