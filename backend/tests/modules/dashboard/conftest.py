"""Fixtures of the dashboard tests: everything comes from the tests of the modules it reads (imported by name,
which registers the fixtures in this folder too)."""

from tests.modules.inventory.conftest import (  # noqa: F401
    ADMIN_PASSWORD,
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
    count_ctx,
    error,
    group_a,
    group_b,
    headers_of,
    link_group_category,
    make_category,
    make_conservation_mode,
    make_item,
    make_item_group,
    make_supplier,
    replace_item,
    stockist_a,
    with_cost,
)
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.conftest import make_execution  # noqa: F401

DASHBOARD_URL = "/api/v1/dashboard"
