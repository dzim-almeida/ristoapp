"""GET /api/v1/dashboard/purchases-pending (Dashboard 06 §10, cases 1 to 24). The closings are real (stock count
tests); the ledger is written by hand with dated lines."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, select

from src.modules.dashboard.services import purchases_pending as purchases_service
from src.modules.inventory.database.model import StockMovement
from tests.modules.dashboard.conftest import DASHBOARD_URL, at, close_at, put  # noqa: F401
from tests.modules.stock_count.test_cmv_cycles_api import reverse_line
from tests.modules.stock_count.test_reversal_api import reverse

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/purchases-pending"
D = Decimal


async def pending(client, headers, **params) -> dict:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.fixture
async def stock(stock, make_item):
    """The three items of the closings and three more, to have six items with purchases."""
    extra = {name: await make_item(name=name) for name in ("Arroz", "Feijão", "Tomate")}
    return stock | extra


async def buy(add_movement, stock, spec: dict[str, list[str]], n: int = 3) -> None:
    for name, values in spec.items():
        for value in values:
            await put(add_movement, stock[name], "purchase", value, n, cost="0.01")


async def cycle(client, as_admin, db_session, stock) -> list[dict]:
    return [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8)]


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, role):
    """Case 1."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_no_store(client, as_admin):
    """Case 1."""
    assert (await client.get(URL, headers=as_admin)).headers["cache-control"] == "no-store"


async def test_the_five_largest_purchases(client, as_admin, db_session, add_movement, stock):
    """Cases 2, 3 and 10: six items, the top has five by value; two purchases of the same item add up; shares have one place."""
    await buy(add_movement, stock, {"Carne": ["400.00", "200.00"], "Queijo": ["500.00"], "Sal": ["400.00"], "Arroz": ["300.00"], "Feijão": ["200.00"], "Tomate": ["100.00"]})
    await cycle(client, as_admin, db_session, stock)

    block = (await pending(client, as_admin))["purchases"]

    assert [(r["rank"], r["name"], r["value"]) for r in block["top"]] == [
        (1, "Carne", "600.00"), (2, "Queijo", "500.00"), (3, "Sal", "400.00"), (4, "Arroz", "300.00"), (5, "Feijão", "200.00"),
    ]  # fmt: skip
    assert block["top"][0]["unit"] == "kg" and block["top"][0]["share_percent"] == "28.6"
    assert (block["state"], block["total_value"], block["items_with_purchases"], block["is_last_cycle"]) == ("ready", "2100.00", 6, True)


async def test_a_reversed_purchase_leaves_the_top(client, as_admin, admin_password, db_session, add_movement, stock):  # noqa: F811
    """Case 4."""
    await buy(add_movement, stock, {"Carne": ["400.00"], "Queijo": ["100.00"]})
    line = (await db_session.scalars(select(StockMovement).where(StockMovement.item_id == stock["Carne"].id, StockMovement.movement_type == "purchase"))).one()
    assert (await reverse_line(client, admin_password["headers"], line, "Compra errada")).status_code == 201
    await cycle(client, as_admin, db_session, stock)

    block = (await pending(client, as_admin))["purchases"]

    assert [r["name"] for r in block["top"]] == ["Queijo"] and block["total_value"] == "100.00"


async def test_the_total_equals_the_cycle_and_the_financial_card(client, as_admin, db_session, add_movement, stock):
    """Cases 6 and 8: initial balances, counts and production never enter; the total is the `purchases_value` of the cycle."""
    await buy(add_movement, stock, {"Carne": ["400.00"], "Queijo": ["250.00"]})
    await put(add_movement, stock["Sal"], "initial_balance", "90.00", 4, cost="0.01")
    await put(add_movement, stock["Carne"], "count_consumption", "-50.00", 5, cost="0.01")
    await put(add_movement, stock["Carne"], "production_output", "30.00", 6, cost="0.01")
    await cycle(client, as_admin, db_session, stock)

    block = (await pending(client, as_admin))["purchases"]

    financial = (await client.get(f"{DASHBOARD_URL}/financial", headers=as_admin)).json()["data"]
    assert block["total_value"] == financial["top"]["purchases"]["value"] == "650.00"
    assert financial["cmv"]["calculation"]["initial_balances_value"] == "90.00"
    assert {r["name"] for r in block["top"]} == {"Carne", "Queijo"}


async def test_the_edges_of_the_cycle(client, as_admin, db_session, add_movement, stock):
    """Cases 5 and 7: a line at the end cut is in; at the start cut, out (date of the fact)."""
    await put(add_movement, stock["Carne"], "purchase", "100.00", 1, 22, cost="0.01")  # the start cut: out
    await put(add_movement, stock["Queijo"], "purchase", "70.00", 8, 22, cost="0.01")  # the end cut: in
    await put(add_movement, stock["Sal"], "purchase", "55.00", 3, cost="0.01")  # received in the cycle, posted later: in
    await cycle(client, as_admin, db_session, stock)

    block = (await pending(client, as_admin))["purchases"]

    assert {r["name"]: r["value"] for r in block["top"]} == {"Queijo": "70.00", "Sal": "55.00"}


async def test_a_reversal_of_another_cycle_is_negative_and_outside_the_top(client, as_admin, admin_password, db_session, add_movement, stock):  # noqa: F811
    """Case 9: the reversal dated now falls in the newest cycle; the item is negative there, out of the top, inside the total."""
    await buy(add_movement, stock, {"Carne": ["400.00"]})
    await buy(add_movement, stock, {"Queijo": ["50.00"]}, n=10)
    closings = [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8, 15)]
    line = (await db_session.scalars(select(StockMovement).where(StockMovement.item_id == stock["Carne"].id, StockMovement.movement_type == "purchase"))).one()
    assert (await reverse_line(client, admin_password["headers"], line, "Compra errada")).status_code == 201
    newest = await close_at(client, as_admin, db_session, stock, None)

    block = (await pending(client, as_admin, cycle=newest["id"]))["purchases"]

    assert block["top"] == [] and block["total_value"] == "-400.00" and block["state"] == "no_purchases"
    older = (await pending(client, as_admin, cycle=closings[2]["id"]))["purchases"]
    assert [r["name"] for r in older["top"]] == ["Queijo"] and older["total_value"] == "50.00"


async def test_no_purchases_in_the_cycle(client, as_admin, db_session, stock):
    """Case 11."""
    await cycle(client, as_admin, db_session, stock)

    block = (await pending(client, as_admin))["purchases"]

    assert (block["state"], block["top"], block["total_value"], block["items_with_purchases"]) == ("no_purchases", [], "0.00", 0)


async def test_without_a_closed_cycle_the_pendings_stay(client, as_admin, stock):
    """Case 12."""
    data = await pending(client, as_admin)

    assert (data["purchases"]["state"], data["purchases"]["cycle"], data["purchases"]["top"]) == ("no_cycle", None, [])
    assert "as_of" in data["pendings"]


async def test_an_older_cycle_changes_the_card_only(client, as_admin, as_admin_b, db_session, add_movement, stock):
    """Cases 13 and 20: the menu changes the purchases, not the pendings; outside the menu, of another company or unknown is a 404."""
    await buy(add_movement, stock, {"Carne": ["400.00"]})
    await buy(add_movement, stock, {"Queijo": ["90.00"]}, n=10)
    closings = [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8, 15)]
    base = await pending(client, as_admin)

    older = await pending(client, as_admin, cycle=closings[1]["id"])

    assert older["purchases"]["is_last_cycle"] is False and older["purchases"]["top"][0]["name"] == "Carne"
    assert base["purchases"]["top"][0]["name"] == "Queijo"
    assert older["pendings"] == base["pendings"] | {"as_of": older["pendings"]["as_of"]}
    for wanted, headers in ((str(uuid.uuid4()), as_admin), (closings[1]["id"], as_admin_b)):
        response = await client.get(URL, params={"cycle": wanted}, headers=headers)
        assert (response.status_code, response.json()["error"]["field"]) == (404, "cycle")
    assert (await client.get(URL, params={"unknown": "x"}, headers=as_admin)).status_code == 422


async def test_the_count_pendings_equal_the_overview(client, as_admin, make_routine, make_execution):
    """Case 14."""
    await make_routine("Atrasada", starts_on=datetime.now(UTC).date() - timedelta(days=3))
    await make_execution(status="awaiting_validation", submitted_at=datetime.now(UTC))

    pendings = (await pending(client, as_admin))["pendings"]

    overview = (await client.get("/api/v1/stock-count/overview", headers=as_admin)).json()["data"]
    assert (pendings["counts_awaiting_validation"], pendings["counts_overdue"]) == (overview["awaiting_validation"], overview["overdue"]) == (1, 1)


async def test_the_counters_open_the_population_of_their_lists(client, as_admin, make_item, add_balance, add_movement, make_lot):
    """Cases 15, 16 and 17: zeroed with a minimum (not without), expired lots and items without cost."""
    await make_item(name="Zerado")  # no balance, with a minimum
    await make_item(name="Sem mínimo", min_stock=D(0))
    await add_movement(await make_item(name="Sem custo"), quantity="500")
    semi = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await make_lot(semi, code="OP-2026-801", expires_in=-2, produced_ago=80)

    pendings = (await pending(client, as_admin))["pendings"]

    items, lots = "/api/v1/inventory/items", "/api/v1/inventory/lots"
    for key, url, params in (
        ("items_out_of_stock", items, {"stock_level": "below_minimum_out_of_stock"}),
        ("lots_expired", lots, {"status": "expired"}),
        ("items_without_cost", items, {"without_cost": "true"}),
    ):
        response = await client.get(url, params=params | {"page_size": 1}, headers=as_admin)
        assert pendings[key] == response.json()["meta"]["total_items"], key
    assert pendings["items_out_of_stock"] >= 1 and pendings["lots_expired"] == 1 and pendings["items_without_cost"] >= 1


async def test_an_incomplete_newest_closing(client, as_admin, admin_password, db_session, stock):  # noqa: F811
    """Cases 18 and 19: only the newest closing, incomplete and not reversed; it counts as one pending."""
    await close_at(client, as_admin, db_session, stock, 1)
    assert (await pending(client, as_admin))["pendings"]["incomplete_closing"] is None
    second = await close_at(client, as_admin, db_session, stock, 8, exclude=("Sal", "Arroz"))

    pendings = (await pending(client, as_admin))["pendings"]

    assert pendings["incomplete_closing"] == {"execution_id": second["id"], "code": second["code"], "missing_items": 2}
    assert pendings["total"] == sum(
        1 for key in ("items_out_of_stock", "lots_expired", "counts_awaiting_validation", "counts_overdue", "items_without_cost") if pendings[key] > 0
    ) + 1
    third = await close_at(client, as_admin, db_session, stock, 15)  # a complete one after it resolves it
    assert (await pending(client, as_admin))["pendings"]["incomplete_closing"] is None
    assert (await reverse(client, admin_password["headers"], third)).status_code == 200
    assert (await pending(client, as_admin))["pendings"]["incomplete_closing"] is None  # the newest closing is a reversed one: nothing to warn


async def test_everything_zero_is_total_zero(client, as_admin):
    """Case 19."""
    pendings = (await pending(client, as_admin))["pendings"]

    assert (pendings["total"], pendings["incomplete_closing"]) == (0, None)


async def test_an_item_gone_between_the_reads_leaves_the_list(monkeypatch, client, as_admin, db_session, add_movement, stock):
    """Case 21."""
    await buy(add_movement, stock, {"Carne": ["400.00"], "Queijo": ["100.00"]})
    await cycle(client, as_admin, db_session, stock)

    async def gone(session, ctx, item_ids):
        return {}

    monkeypatch.setattr(purchases_service, "get_stock_items", gone)

    block = (await pending(client, as_admin))["purchases"]

    assert block["top"] == [] and block["total_value"] == "500.00"


async def test_another_company_is_not_seen(client, as_admin, as_admin_b, db_session, add_movement, stock):
    """Case 22."""
    await buy(add_movement, stock, {"Carne": ["400.00"]})
    await cycle(client, as_admin, db_session, stock)

    data = await pending(client, as_admin_b)

    assert (data["purchases"]["state"], data["pendings"]["total"]) == ("no_cycle", 0)


async def test_the_cost_in_queries_and_no_writes(client, as_admin, db_session, db_engine, add_movement, stock):
    """Cases 23 and 24."""
    await buy(add_movement, stock, {"Carne": ["400.00"], "Queijo": ["100.00"], "Sal": ["50.00"]})
    await cycle(client, as_admin, db_session, stock)
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        data = await pending(client, as_admin)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert not [s for s in statements if s.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
    assert len(statements) <= 50
    assert datetime.fromisoformat(data["pendings"]["as_of"]).tzinfo is not None
