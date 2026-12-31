"""Fixtures of the dashboard tests: everything comes from the tests of the modules it reads (imported by name,
which registers the fixtures in this folder too)."""

import pytest

from src.modules.inventory.database.model import StockDeclaredLoss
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
from tests.modules.stock_count.cycle_world import close_at, put

DASHBOARD_URL = "/api/v1/dashboard"
COST = "0.01"  # R$ 10,00/kg
KINDS = {"start": "initial_balance", "buy": "purchase", "count": "count_consumption", "make": "production_output", "read": "label_use"}


@pytest.fixture
async def items(make_item, make_item_group):
    """Two raw items of two groups, a preparation and an item of a group out of the CMV, which no complete
    count requires. The days are the ones of `cycle_world.py`."""
    cleaning = await make_item_group(name="Limpeza")
    cleaning.counts_in_cmv = False
    return {
        "Carne": await make_item(name="Carne", group=await make_item_group(name="Carnes")),
        "Sal": await make_item(name="Sal"),  # group "Mercearia"
        "Molho": await make_item(name="Molho", kind="semi_prepared", group=await make_item_group(name="Preparos", is_system=True)),
        "Detergente": await make_item(name="Detergente", group=cleaning),
    }


@pytest.fixture
def write(add_movement, items):
    """Lines of (item, kind, R$ signed, day)."""

    async def factory(*lines) -> None:
        for name, kind, value, n in lines:
            await put(add_movement, items[name], KINDS.get(kind, kind), value, n, cost=COST)

    return factory


@pytest.fixture
def close(client, as_admin, db_session, items):
    """A complete count at the book, on day n."""

    async def factory(n: int, **kwargs) -> dict:
        return await close_at(client, as_admin, db_session, items, n, **kwargs)

    return factory


@pytest.fixture
def get(client, as_admin):
    """A route of the dashboard, by the admin."""

    async def factory(path: str, **params) -> dict:
        response = await client.get(f"{DASHBOARD_URL}{path}", params=params, headers=as_admin)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    return factory


@pytest.fixture
def lose(db_session, add_movement, items):
    """A loss of R$ `value` of an item on day n, with the cause a person declared."""

    async def factory(name: str, value: str, n: int, cause: str) -> None:
        line = await put(add_movement, items[name], "waste", f"-{value}", n, cost=COST)
        db_session.add(
            StockDeclaredLoss(
                company_id=line.company_id, created_by=line.created_by, item_id=line.item_id, movement_id=line.id, cause=cause,
                quantity=1000, input_quantity=1, input_unit="kg", occurred_at=line.effective_at, actor_name="Admin",
            )  # fmt: skip
        )
        await db_session.flush()

    return factory
