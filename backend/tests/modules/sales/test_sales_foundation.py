"""The skeleton of the sales module (Sales 01 §10, cases 13 to 16)."""

import pytest

from src.core.database.base import Base
from src.modules.sales import public
from src.modules.sales.router import router as sales_router
from tests.modules.sales.conftest import SALES_URL

pytestmark = pytest.mark.anyio

TABLES = {
    "sale_postings",
    "sale_posting_products",
    "sale_posting_lines",
    "sale_product_links",
    "sale_column_profiles",
    "sale_posting_counters",
}


async def test_sales_responses_are_never_cached(client, as_admin):
    """Case 13."""
    from src.main import NO_STORE_PREFIXES

    response = await client.get(f"{SALES_URL}/qualquer", headers=as_admin)

    assert "/api/v1/sales" in NO_STORE_PREFIXES
    assert response.status_code == 404
    assert response.headers["cache-control"] == "no-store"


def test_the_router_is_the_admin_s():
    """Case 14."""
    [dependency] = sales_router.dependencies

    assert sales_router.prefix == "/api/v1/sales"
    assert dependency.dependency.__qualname__.startswith("require_roles")
    assert [cell.cell_contents for cell in dependency.dependency.__closure__] == [frozenset({"admin"})]


def test_the_public_contract_exposes_no_model():
    """Case 15; Sales 20: the readings of the stock count (the list is in test_architecture)."""
    assert public.__all__
    assert not [value for value in vars(public).values() if isinstance(value, type) and issubclass(value, Base)]


def test_the_tables_are_registered():
    """Case 16."""
    import src.modules.sales.database.model  # noqa: F401

    assert TABLES <= set(Base.metadata.tables)
    assert "sale_shortfall_resolutions" not in Base.metadata.tables  # Sales 20
