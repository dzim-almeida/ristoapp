"""GET /api/v1/dashboard/production-count (Dashboard 05 §10, cases 1 to 22). The closings are real (stock count
tests); the production orders are written straight into the database, closed at a chosen instant."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.core.errors import AppError
from src.modules.dashboard.services import production_count as production_count_service
from src.modules.inventory.database.model import InventoryItem
from src.modules.production.database.model import ProductionOrder
from tests.modules.dashboard.conftest import DASHBOARD_URL, at, close_at, put  # noqa: F401
from tests.modules.stock_count.cycle_world import partial_at
from tests.modules.stock_count.test_reversal_api import reverse

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/production-count"
ORDERS = "/api/v1/production/orders"
D = Decimal


async def counted(client, headers) -> dict:
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.fixture
async def sauce(make_recipe):
    return await make_recipe("Molho", recipe_type="sub_recipe")


@pytest.fixture
async def stock(stock, sauce, db_session):
    """The items of the closings, with the semi-prepared item of the sauce (a closing measures every item)."""
    return {**stock, "Molho": await db_session.get(InventoryItem, sauce.inventory_item_id)}


@pytest.fixture
def make_order(db_session, company_a, admin_a, sauce):
    """An order of the sauce, completed (with a variance) or cancelled or pending, closed at `closed_at`."""
    numbers = iter(range(1, 1000))

    async def factory(variance: str | None = "0", *, closed_at: datetime | None = None, status: str = "completed", company=None, recipe=None):
        recipe = recipe or sauce
        values = {
            "company_id": (company or company_a).id, "created_by": admin_a[0].id, "created_by_name": "Admin A", "code_year": 2026,
            "code_number": next(numbers), "recipe_id": recipe.id, "recipe_code": "REC-001", "recipe_name": recipe.name,
            "recipe_normalized_name": recipe.normalized_name, "category_name": "Pratos da Casa", "output_item_id": recipe.inventory_item_id,
            "unit": "kg", "recipe_yield_quantity": D(3), "recipe_yield_base": D(3000), "planned_quantity": D(3), "planned_base": D(3000),
            "status": status,
        }  # fmt: skip
        if status == "completed":
            values |= {"actual_quantity": D(3), "actual_base": D(3000), "yield_variance_percent": D(variance), "real_cost": D("10.00"), "closed_at": closed_at}
        elif status == "cancelled":
            values |= {"cancel_kind": "unused", "justification": "Ajuste de quantidade", "closed_at": closed_at}
        order = ProductionOrder(**values)
        db_session.add(order)
        await db_session.flush()
        return order

    return factory


async def two_closings(client, as_admin, db_session, stock) -> list[dict]:
    """The cycle of days 1 to 8, both at 22:00 local."""
    return [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8)]


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, role):
    """Case 1."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_no_store_and_the_yield_key(client, as_admin):
    """Cases 1 and 18: the block comes under `yield`."""
    response = await client.get(URL, headers=as_admin)

    assert response.headers["cache-control"] == "no-store"
    data = response.json()["data"]
    assert set(data) == {"generated_at", "yield", "reliability"} and "yield_" not in data


async def test_the_three_bands(client, as_admin, db_session, stock, make_order):
    """Case 2."""
    await two_closings(client, as_admin, db_session, stock)
    for variance in ("-30", "-10", "5"):
        await make_order(variance, closed_at=at(5, 12))

    block = (await counted(client, as_admin))["yield"]

    assert (block["state"], block["total"], block["low"], block["slightly_below"], block["on_target"], block["below_planned"]) == ("ready", 3, 1, 1, 1, 2)


@pytest.mark.parametrize(("variance", "band"), [("-20.00", "slightly_below"), ("-20.01", "low"), ("0.00", "on_target")])
async def test_the_edges_of_the_bands(client, as_admin, db_session, stock, make_order, variance, band):
    """Case 3."""
    await two_closings(client, as_admin, db_session, stock)
    await make_order(variance, closed_at=at(5, 12))

    block = (await counted(client, as_admin))["yield"]

    assert block[band] == 1 and block["total"] == 1


async def test_only_completed_orders_inside_the_cycle_count(client, as_admin, db_session, stock, make_order):
    """Case 4."""
    await two_closings(client, as_admin, db_session, stock)
    await make_order("-5", closed_at=at(5, 12))
    await make_order("-5", closed_at=at(5, 12), status="cancelled")
    await make_order(status="pending")
    await make_order("-5", closed_at=at(12, 12))  # after the cycle
    await make_order("-5", closed_at=at(-3, 12))  # before it

    assert (await counted(client, as_admin))["yield"]["total"] == 1


async def test_no_orders_and_the_cycle_reference(client, as_admin, db_session, stock):
    """Case 5."""
    closings = await two_closings(client, as_admin, db_session, stock)

    block = (await counted(client, as_admin))["yield"]

    assert (block["state"], block["total"]) == ("no_orders", 0)
    assert block["cycle"]["execution_id"] == closings[1]["id"] and block["cycle"]["from_at"] and block["cycle"]["to_at"]


async def test_the_orders_list_opens_the_same_population(client, as_admin, db_session, stock, make_order):
    """Case 6: with the shortcut filters, the table has the counters' totals."""
    await two_closings(client, as_admin, db_session, stock)
    for variance in ("-30", "-10", "5", "-25"):
        await make_order(variance, closed_at=at(5, 12))
    cycle = (await counted(client, as_admin))["yield"]["cycle"]
    window = {"closed_from": cycle["from_at"], "closed_to": cycle["to_at"], "status": "completed"}

    block = (await counted(client, as_admin))["yield"]
    below = await client.get(ORDERS, params=window | {"yield": "below_planned"}, headers=as_admin)
    low = await client.get(ORDERS, params=window | {"yield": "low"}, headers=as_admin)

    assert below.json()["meta"]["total_items"] == block["below_planned"] == 3
    assert low.json()["meta"]["total_items"] == block["low"] == 2


async def test_the_edges_of_the_window(client, as_admin, db_session, stock, make_order):
    """Case 7: an order closed exactly at the end cut is in; exactly at the start cut, out."""
    await two_closings(client, as_admin, db_session, stock)
    await make_order("-5", closed_at=at(8, 22))
    await make_order("-5", closed_at=at(1, 22))

    assert (await counted(client, as_admin))["yield"]["total"] == 1


async def test_without_a_cycle_the_production_is_not_read(monkeypatch, client, as_admin, db_session, stock, make_order):
    """Case 8."""
    await close_at(client, as_admin, db_session, stock, 1)  # one closing is no cycle
    await make_order("-5", closed_at=at(5, 12))

    async def never(*args, **kwargs):
        raise AssertionError("the production was read")

    monkeypatch.setattr(production_count_service, "get_yield_summary", never)

    block = (await counted(client, as_admin))["yield"]

    assert (block["state"], block["cycle"], block["total"]) == ("no_cycle", None, 0)


async def test_without_any_closing(client, as_admin):
    """Case 9."""
    reliability = (await counted(client, as_admin))["reliability"]

    assert reliability == {"state": "no_closing", "closing": None, "surplus_value": None, "counted_items": 0, "cost_missing_items": 0}


async def test_a_complete_closing(client, as_admin, db_session, stock):
    """Case 10 and 15: one closing is no cycle, so no surplus."""
    closing = await close_at(client, as_admin, db_session, stock, 1)

    reliability = (await counted(client, as_admin))["reliability"]

    assert reliability["state"] == "ready" and reliability["surplus_value"] is None
    assert reliability["closing"]["execution_id"] == closing["id"] and reliability["closing"]["code"] == closing["code"]
    assert reliability["closing"]["day"] and reliability["counted_items"] == 4  # beef, cheese, salt and the sauce


async def test_an_incomplete_newer_closing_and_a_partial_count_do_not_change_it(client, as_admin, db_session, stock):
    """Cases 11 and 12."""
    first = await close_at(client, as_admin, db_session, stock, 1)
    await partial_at(client, as_admin, db_session, stock["Carne"], 4)
    await close_at(client, as_admin, db_session, stock, 8, exclude=("Sal",))  # incomplete

    assert (await counted(client, as_admin))["reliability"]["closing"]["execution_id"] == first["id"]


async def test_a_reversed_closing_gives_way(client, as_admin, admin_password, db_session, stock):  # noqa: F811
    """Case 13."""
    first = await close_at(client, as_admin, db_session, stock, 1)
    second = await close_at(client, as_admin, db_session, stock, 8)
    assert (await counted(client, as_admin))["reliability"]["closing"]["execution_id"] == second["id"]
    assert (await reverse(client, admin_password["headers"], second)).status_code == 200
    assert (await counted(client, as_admin))["reliability"]["closing"]["execution_id"] == first["id"]
    assert (await reverse(client, admin_password["headers"], first)).status_code == 200

    assert (await counted(client, as_admin))["reliability"]["state"] == "no_closing"


async def test_the_surplus_is_the_one_of_the_cycle(client, as_admin, db_session, add_movement, stock):
    """Case 14: `parts.surpluses` of the cycle that the closing ends."""
    await put(add_movement, stock["Carne"], "count_surplus", "40.00", 5, 21, cost="0.04")
    await two_closings(client, as_admin, db_session, stock)

    assert (await counted(client, as_admin))["reliability"]["surplus_value"] == "40.00"


async def test_items_without_a_cost_are_counted(client, as_admin, db_session, make_item, add_movement, stock):
    """Case 16: the item is worth zero and only shows in the counter."""
    stock["Sem custo"] = await make_item(name="Sem custo")
    await add_movement(stock["Sem custo"], quantity="500")
    await close_at(client, as_admin, db_session, stock, 1)

    reliability = (await counted(client, as_admin))["reliability"]

    assert (reliability["counted_items"], reliability["cost_missing_items"]) == (5, 3)  # the new item, the salt and the sauce never had a cost


async def test_a_count_in_progress_is_not_used(client, as_admin, stock):
    """Case 17."""
    from tests.modules.stock_count.test_closings_api import start_closing

    await start_closing(client, as_admin)

    assert (await counted(client, as_admin))["reliability"]["state"] == "no_closing"


async def test_a_reversal_between_the_reads_fails_the_section(monkeypatch, client, as_admin, db_session, stock):
    """Case 19 (D3): the report refuses a reversed count and the route answers 409."""
    await close_at(client, as_admin, db_session, stock, 1)

    async def reversed_meanwhile(*args, **kwargs):
        raise AppError(409, "COUNT_REVERSED", "A contagem foi estornada.")

    monkeypatch.setattr(production_count_service, "get_count_report", reversed_meanwhile)

    response = await client.get(URL, headers=as_admin)

    assert (response.status_code, response.json()["error"]["code"]) == (409, "COUNT_REVERSED")


async def test_another_company_is_not_seen(client, as_admin, as_admin_b, db_session, stock, make_order):
    """Case 20."""
    await two_closings(client, as_admin, db_session, stock)
    await make_order("-5", closed_at=at(5, 12))

    data = await counted(client, as_admin_b)

    assert data["yield"]["state"] == "no_cycle" and data["reliability"]["state"] == "no_closing"


async def test_the_cost_in_queries_and_no_writes(client, as_admin, db_session, db_engine, stock, make_order):
    """Cases 21 and 22."""
    await two_closings(client, as_admin, db_session, stock)
    for variance in ("-30", "-10", "5"):
        await make_order(variance, closed_at=at(5, 12))
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await counted(client, as_admin)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert not [s for s in statements if s.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
    assert len(statements) <= 50
