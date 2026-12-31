""""Produção" without the semi-prepared item used in another one, in the CMV screens of the count
(Stock-Count 72 §10). The example is the one of Production 27 §6.4."""

import uuid
from decimal import Decimal as D

import pytest

from src.modules.inventory.database.model import InventoryItem
from src.modules.stock_count import public
from tests.item_replacement import recorded_statements
from tests.modules.production.test_nested_semi_use import make_order  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.cycle_world import (
    CMV_URL,
    at,
    close_at,
    cmv_of,
    confirm_sales_day,
    move_cut,
    put,
    sales_on,
    switch_sales,
)
from tests.modules.stock_count.test_cycle_sales_api import composed
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL

pytestmark = pytest.mark.anyio

COST = "0.01"


class Kitchen:
    """Beef, stock and sauce; each `cook` makes R$ 100 of stock and uses R$ 40 of it in R$ 100 of sauce."""

    def __init__(self, client, headers, session, add_movement, make_order, items) -> None:
        self.client, self.headers, self.session = client, headers, session
        self.add_movement, self.make_order, self.items = add_movement, make_order, items

    async def line(self, name: str, kind: str, value: str, n: int) -> None:
        await put(self.add_movement, self.items[name], kind, value, n, cost=COST)

    async def cook(self, n: int, *, ordered: bool = True) -> None:
        await self.line("Carne", "count_consumption", "-160.00", n)
        await self.line("Caldo", "production_output", "100.00", n)
        await self.line("Caldo", "label_use", "-40.00", n)
        await self.line("Molho", "production_output", "100.00", n)
        await self.line("Molho", "label_use", "-80.00", n)
        if ordered:
            order = await self.make_order([(self.items["Caldo"], "40.00"), (self.items["Carne"], "60.00")], at=at(n))
            self.items["Molho da casa"] = await self.session.get(InventoryItem, order.output_item_id)

    async def close(self, n: int) -> dict:
        closing = await close_at(self.client, self.headers, self.session, self.items, None)
        await move_cut(self.session, closing, n)
        return closing

    async def cycle(self, closing: dict) -> dict:
        response = await self.client.get(f"{CMV_URL}/cycles/{closing['id']}", headers=self.headers)
        assert response.status_code == 200, response.text
        return response.json()["data"]


@pytest.fixture
async def cooking(client, as_admin, db_session, add_movement, make_item, make_order):  # noqa: F811
    items = {
        "Carne": await make_item(name="Carne"),
        "Caldo": await make_item(name="Caldo", kind="semi_prepared"),
        "Molho": await make_item(name="Molho", kind="semi_prepared"),
    }
    world = Kitchen(client, as_admin, db_session, add_movement, make_order, items)
    await world.line("Carne", "initial_balance", "2000.00", 0)
    return world


def split(composition: dict) -> tuple[D, D]:
    return D(composition["production"]), D(composition["unexplained"])


async def test_the_stock_inside_the_sauce_counts_once(client, as_admin, cooking):
    """Cases 01 and 03: the list, the cycle and the report of the count agree."""
    await cooking.close(1)
    await cooking.cook(3)
    final = await cooking.close(8)

    cycle = await cooking.cycle(final)
    [listed] = (await cmv_of(client, as_admin, 1, 8))["cycles"]
    report = (await client.get(f"{EXECUTIONS_URL}/{final['id']}/report", headers=as_admin)).json()["data"]["cycle"]

    assert split(cycle["composition"]) == (80, 0)
    assert cycle["composition"] == listed["composition"] == report["composition"]
    assert composed(cycle["composition"]) == D(cycle["total"]) == 80
    assert D(cycle["parts"]["semi_out"]) == 120  # the lines of the ledger do not change (D1)


async def test_without_a_preparation_inside_another(cooking):
    """Case 02."""
    await cooking.close(1)
    await cooking.cook(3, ordered=False)

    cycle = await cooking.cycle(await cooking.close(8))

    assert split(cycle["composition"]) == (120, -40)
    assert composed(cycle["composition"]) == D(cycle["total"])


async def test_with_the_sales(client, as_admin, db_session, monkeypatch, cooking, make_posting):  # noqa: F811
    """Case 04: they come out of the unexplained part; the sum still closes."""
    switch_sales(monkeypatch, True)
    first = await cooking.close(1)
    await cooking.cook(3)
    final = await cooking.close(8)
    for closing, n in ((first, 1), (final, 8)):
        await confirm_sales_day(client, as_admin, closing, n)
    await sales_on(db_session, make_posting, 2, 8, lines={cooking.items["Carne"]: ("1000", "25.00")})

    cycle = await cooking.cycle(final)

    assert (split(cycle["composition"]), cycle["composition"]["sales"]) == ((80, -25), "25.00")
    assert composed(cycle["composition"]) == D(cycle["total"])


async def test_each_cycle_takes_out_its_own_orders(client, as_admin, db_session, count_ctx, cooking):
    """Case 05, and the same numbers as the dashboard."""
    await cooking.close(1)
    await cooking.cook(3)
    second = await cooking.close(8)
    await cooking.cook(10, ordered=False)
    third = await cooking.close(15)

    cycles = (await cmv_of(client, as_admin, 1, 15))["cycles"]
    read = await public.get_cmv_reading(db_session, count_ctx, cycles=[uuid.UUID(second["id"]), uuid.UUID(third["id"])])

    assert [split(cycle["composition"]) for cycle in cycles] == [(80, 0), (120, -40)]
    for cycle in cycles:
        path = read.cycles[uuid.UUID(cycle["end"]["execution"]["id"])].path
        assert split(cycle["composition"]) == (path.production, path.unexplained)


async def test_the_reading_of_the_orders_does_not_grow(client, as_admin, cooking):
    """Case 06: one reading, whatever the cycles."""

    async def order_reads() -> int:
        with recorded_statements() as statements:
            await cmv_of(client, as_admin, 1, 30)
        return sum("production_order_items" in statement for statement in statements)

    await cooking.close(1)
    await cooking.cook(2)
    await cooking.close(4)
    one = await order_reads()
    for n in (7, 10, 13):
        await cooking.close(n)

    assert (one, await order_reads()) == (1, 1)
