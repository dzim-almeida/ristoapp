"""The skeleton of the stock count module (Stock-Count 01 §10, cases 15 to 18)."""

import pytest
from fastapi import APIRouter

from src.core.database.base import Base
from src.modules.stock_count import dependencies, public
from src.modules.auth.public import CompanyRole
from tests.modules.stock_count.conftest import STOCK_COUNT_URL

pytestmark = pytest.mark.anyio

TABLES = {
    "stock_count_groups",
    "stock_count_group_items",
    "stock_count_routines",
    "stock_count_routine_groups",
    "stock_count_executions",
    "stock_count_execution_groups",
    "stock_count_items",
    "stock_count_execution_group_items",
    "stock_count_rounds",
    "stock_count_labels",
    "stock_count_measurements",
    "stock_count_events",
    "stock_count_counters",
}


async def test_stock_count_responses_are_never_cached(client, as_admin):
    """Case 15."""
    from src.main import NO_STORE_PREFIXES

    response = await client.get(f"{STOCK_COUNT_URL}/qualquer", headers=as_admin)

    assert "/api/v1/stock-count" in NO_STORE_PREFIXES
    assert response.status_code == 404
    assert response.headers["cache-control"] == "no-store"


async def test_the_member_dependency_lets_admin_and_stockist_in(client, headers_of):
    """Case 16."""
    from src.main import app

    router = APIRouter(prefix="/test-stock-count-member", dependencies=[dependencies.member_dependency])

    @router.get("/ping")
    async def ping() -> dict:
        return {"ok": True}

    app.include_router(router)
    try:
        answers = {role: (await client.get("/test-stock-count-member/ping", headers=headers)) for role, headers in headers_of.items()}
    finally:
        app.router.routes[:] = [route for route in app.router.routes if not getattr(route, "path", "").startswith("/test-stock-count-member")]

    assert dependencies.MEMBER_ROLES == (CompanyRole.ADMIN, CompanyRole.STOCKIST)
    assert answers["admin"].status_code == answers["stockist"].status_code == 200
    assert answers["cook"].status_code == 403
    assert answers["cook"].json()["error"]["code"] == "FORBIDDEN_ROLE"


def test_the_public_contract_exposes_no_model():
    """Case 17 (Stock-Count 39: the contract is no longer empty, it holds the consumption read; Stock-Count 44: and the handler main.py registers)."""
    assert public.__all__ == ["ItemConsumption", "get_item_consumption", "stock_count_replacement"]
    assert not [value for value in vars(public).values() if isinstance(value, type) and issubclass(value, Base)]


def test_the_fifteen_tables_are_registered():
    """Case 18."""
    import src.modules.stock_count.database.model  # noqa: F401

    assert TABLES <= set(Base.metadata.tables)
    assert len([name for name in Base.metadata.tables if name.startswith("stock_count_")]) == 15  # + closing items (Stock-Count 29) and review drafts (Stock-Count 64)
