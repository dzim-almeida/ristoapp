"""GET /api/v1/dashboard/financial (Dashboard 02 §10, cases 10 to 32). The closings are real (stock count tests);
the ledger is written by hand with dated lines."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import event, select

from src.modules.dashboard.services import financial as financial_service
from src.modules.dashboard.services.variation import make_variation
from src.modules.inventory.database.model import StockDeclaredLoss, StockMovement
from tests.modules.dashboard.conftest import DASHBOARD_URL, at, close_at, put  # noqa: F401
from tests.modules.stock_count.cycle_world import CMV_URL
from tests.modules.stock_count.test_cmv_cycles_api import reverse_line

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/financial"
D = Decimal
EXPIRED = "Validade vencida"


async def financial(client, headers, **params) -> dict:
    response = await client.get(URL, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def ledger(add_movement, stock) -> None:
    """Beef: cycle 1 (days 1 to 8) has a purchase of 400, an expired loss of 50 and a count of 300, so a CMV
    of 350; cycle 2 (days 8 to 15) has a purchase of 200, a loss of 30 and a count of 250, so a CMV of 280."""
    beef = stock["Carne"]
    for kind, value, n, hour, reason in (
        ("purchase", "400.00", 3, 12, None), ("waste", "-50.00", 5, 12, EXPIRED), ("count_consumption", "-300.00", 8, 21, None),
        ("purchase", "200.00", 10, 12, None), ("waste", "-30.00", 12, 12, "Caiu no chão"), ("count_consumption", "-250.00", 15, 21, None),
    ):  # fmt: skip
        await put(add_movement, beef, kind, value, n, hour, cost="0.04", **({"reason": reason} if reason else {}))


async def three_closings(client, as_admin, db_session, add_movement, stock) -> list[dict]:
    await ledger(add_movement, stock)
    return [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8, 15)]


@pytest.fixture
async def stock(make_item, add_movement):
    items = {name: await make_item(name=name) for name in ("Carne", "Queijo", "Sal")}
    await put(add_movement, items["Carne"], "initial_balance", "1000.00", 0, cost="0.04")
    await put(add_movement, items["Queijo"], "initial_balance", "600.00", 0, cost="0.06")
    return items


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, role):
    """Case 10."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_the_admin_reads_everything_without_cache(client, as_admin, db_session, add_movement, stock):
    """Case 10."""
    await three_closings(client, as_admin, db_session, add_movement, stock)

    response = await client.get(URL, headers=as_admin)

    assert response.headers["cache-control"] == "no-store"
    data = response.json()["data"]
    assert data["state"] == "ready"
    assert set(data) == {"generated_at", "state", "top", "cmv", "losses", "incomplete_closing"}
    assert set(data["top"]) == {"cycle", "cmv", "stock_end", "purchases", "losses"}


async def test_without_any_closing(client, as_admin):
    """Case 11."""
    data = await financial(client, as_admin)

    assert (data["state"], data["top"], data["cmv"], data["losses"], data["incomplete_closing"]) == ("no_cycle", None, None, None, None)


async def test_a_single_closing_is_no_cycle(client, as_admin, db_session, stock):
    """Case 12."""
    await close_at(client, as_admin, db_session, stock, 1)

    assert (await financial(client, as_admin))["state"] == "no_cycle"


async def test_two_closings_are_the_first_cycle(client, as_admin, db_session, add_movement, stock):
    """Case 13."""
    await ledger(add_movement, stock)
    first, second = [await close_at(client, as_admin, db_session, stock, n) for n in (1, 8)]

    data = await financial(client, as_admin)

    assert data["top"]["cycle"]["execution_id"] == second["id"]
    for card in ("cmv", "stock_end", "purchases", "losses"):
        assert (data["top"][card]["variation"], data["top"][card]["no_comparison"]) == (None, "first_cycle")
    assert data["cmv"]["no_comparison"] == "first_cycle" and data["cmv"]["previous_value"] is None


async def test_three_closings_compare_the_two_cycles(client, as_admin, db_session, add_movement, stock):
    """Case 14: the variations of the four top cards are `make_variation` over the two cycles."""
    await three_closings(client, as_admin, db_session, add_movement, stock)

    top = (await financial(client, as_admin))["top"]

    assert top["cmv"]["value"] == "280.00" and top["purchases"]["value"] == "200.00" and top["losses"]["value"] == "30.00"
    assert top["cmv"]["variation"] == make_variation(D(280), D(350)).model_dump(mode="json")
    assert top["purchases"]["variation"] == make_variation(D(200), D(400)).model_dump(mode="json")
    assert top["losses"]["variation"] == make_variation(D(30), D(50)).model_dump(mode="json")
    assert top["stock_end"]["variation"]["previous"] == "1650.00" and top["stock_end"]["value"] == "1570.00"
    assert [top[card]["variation"]["change_percent"] for card in ("cmv", "purchases", "losses", "stock_end")] == ["-20.0", "-50.0", "-40.0", "-4.8"]


async def test_the_cmv_is_the_total_of_the_cycle_route(client, as_admin, db_session, add_movement, stock):
    """Case 15."""
    closings = await three_closings(client, as_admin, db_session, add_movement, stock)

    data = await financial(client, as_admin)

    detail = (await client.get(f"{CMV_URL}/cycles/{closings[2]['id']}", headers=as_admin)).json()["data"]
    assert data["cmv"]["value"] == detail["total"] == "280.00"
    assert data["top"]["stock_end"]["value"] == detail["closing_value"]


async def test_the_calculation_adds_up_with_an_initial_balance(client, as_admin, db_session, add_movement, stock):
    """Case 16: an initial balance inside the cycle is its own term; opening + purchases + initial balances - closing = CMV."""
    await ledger(add_movement, stock)
    await put(add_movement, stock["Sal"], "initial_balance", "50.00", 4, cost="0.001")
    for n in (1, 8, 15):
        await close_at(client, as_admin, db_session, stock, n)

    cmv = (await financial(client, as_admin))["cmv"]
    older = (await financial(client, as_admin, cmv_cycle=(await first_cycle_id(client, as_admin))))["cmv"]

    for block in (cmv, older):
        calc = block["calculation"]
        total = D(calc["opening_value"]) + D(calc["purchases_value"]) + D(calc["initial_balances_value"]) - D(calc["closing_value"])
        assert total == D(block["value"])
    assert (older["calculation"]["purchases_value"], older["calculation"]["initial_balances_value"]) == ("400.00", "50.00")


async def first_cycle_id(client, headers) -> str:
    """The id of the oldest cycle of the menu."""
    data = (await client.get(f"{DASHBOARD_URL}/context", headers=headers)).json()["data"]
    return data["cycles"][-1]["execution_id"]


async def test_the_purchases_are_not_the_initial_balances_nor_a_reversed_purchase(
    client, as_admin, admin_password, db_session, add_movement, stock  # noqa: F811
):
    """Case 17."""
    await ledger(add_movement, stock)
    await put(add_movement, stock["Sal"], "purchase", "100.00", 4, cost="0.001")
    await put(add_movement, stock["Sal"], "initial_balance", "70.00", 4, cost="0.001")
    line = (await db_session.scalars(select(StockMovement).where(StockMovement.item_id == stock["Sal"].id, StockMovement.movement_type == "purchase"))).one()
    assert (await reverse_line(client, admin_password["headers"], line, "Compra errada")).status_code == 201
    for n in (1, 8):
        await close_at(client, as_admin, db_session, stock, n)

    top = (await financial(client, as_admin))["top"]

    assert top["purchases"]["value"] == "400.00"


async def test_the_cmv_card_follows_its_own_cycle(client, as_admin, db_session, add_movement, stock):
    """Case 18: the older cycle in the CMV card changes it, and only it."""
    await three_closings(client, as_admin, db_session, add_movement, stock)
    base = await financial(client, as_admin)

    chosen = await financial(client, as_admin, cmv_cycle=await first_cycle_id(client, as_admin))

    assert chosen["cmv"]["value"] == "350.00" and chosen["cmv"]["is_last_cycle"] is False
    assert chosen["cmv"]["previous_value"] is None and chosen["cmv"]["no_comparison"] == "first_cycle"
    assert chosen["top"] == base["top"] and chosen["losses"] == base["losses"]
    assert base["cmv"]["is_last_cycle"] is True and base["cmv"]["previous_value"] == "350.00"


async def test_the_losses_card_follows_its_own_cycle(client, as_admin, db_session, add_movement, stock):
    """Case 19."""
    await three_closings(client, as_admin, db_session, add_movement, stock)
    base = await financial(client, as_admin)

    chosen = await financial(client, as_admin, losses_cycle=await first_cycle_id(client, as_admin))

    assert chosen["losses"]["total_value"] == "50.00" and chosen["losses"]["is_last_cycle"] is False
    assert chosen["cmv"] == base["cmv"] and chosen["top"] == base["top"]


async def test_a_cycle_outside_the_menu_is_a_404_on_the_right_field(client, as_admin, as_admin_b, db_session, add_movement, stock):
    """Case 20: also a cycle asked for by a company that has none."""
    closings = await three_closings(client, as_admin, db_session, add_movement, stock)

    for field in ("cmv_cycle", "losses_cycle"):
        for wanted, headers in ((str(uuid.uuid4()), as_admin), (closings[1]["id"], as_admin_b)):
            response = await client.get(URL, params={field: wanted}, headers=headers)
            assert response.status_code == 404, response.text
            assert (response.json()["error"]["code"], response.json()["error"]["field"]) == ("DASHBOARD_CYCLE_NOT_FOUND", field)
    assert (await client.get(URL, params={"cmv_cycle": "nope"}, headers=as_admin)).status_code == 422
    assert (await client.get(URL, params={"unknown": "x"}, headers=as_admin)).status_code == 422  # case 32


async def test_an_incomplete_closing_in_between_gives_not_adjacent(client, as_admin, db_session, add_movement, stock):
    """Case 21: closings A, B, C (incomplete), D, E: the newest cycle has no neighbour."""
    await ledger(add_movement, stock)
    for n in (1, 8):
        await close_at(client, as_admin, db_session, stock, n)
    await close_at(client, as_admin, db_session, stock, 15, exclude=("Queijo", "Sal"))
    for n in (22, 29):
        await close_at(client, as_admin, db_session, stock, n)

    data = await financial(client, as_admin)

    assert data["cmv"]["previous_value"] is None and data["cmv"]["no_comparison"] == "not_adjacent"
    assert data["top"]["cmv"]["no_comparison"] == "not_adjacent"


async def test_revisions_after_the_closing(client, as_admin, admin_password, db_session, add_movement, stock):  # noqa: F811
    """Cases 22 and 25: two losses of cycle 1 reversed now (after the third closing) revise that cycle and, dated now, take the
    category down in the cycle where they fell; the original cycle keeps its value."""
    await ledger(add_movement, stock)
    await put(add_movement, stock["Carne"], "waste", "-10.00", 6, cost="0.04", reason="Caiu no chão")
    await put(add_movement, stock["Carne"], "waste", "-20.00", 7, cost="0.04", reason="Caiu no chão")
    for n in (1, 8, 15):
        await close_at(client, as_admin, db_session, stock, n)
    typed = list(
        await db_session.scalars(
            select(StockMovement).where(
                StockMovement.item_id == stock["Carne"].id, StockMovement.movement_type == "waste", StockMovement.effective_at < at(8)
            ).order_by(StockMovement.effective_at)
        )
    )[1:]  # the expired discard of day 5 cannot be reversed
    for line in typed:
        assert (await reverse_line(client, admin_password["headers"], line)).status_code == 201
    await close_at(client, as_admin, db_session, stock, None)
    ids = [c["execution_id"] for c in (await client.get(f"{DASHBOARD_URL}/context", headers=as_admin)).json()["data"]["cycles"]]
    newest, middle, oldest = ids[0], ids[1], ids[2]

    first = await financial(client, as_admin, cmv_cycle=oldest, losses_cycle=oldest)
    second = await financial(client, as_admin, cmv_cycle=middle)
    latest = await financial(client, as_admin, losses_cycle=newest)

    assert first["cmv"]["revision"]["count"] == 2 and first["cmv"]["revision"]["reason"] == "Perda lançada por engano"
    assert first["losses"]["total_value"] == "80.00"  # 50 + 10 + 20, as dated
    assert second["cmv"]["revision"] is None
    assert latest["losses"]["total_value"] == "-30.00"
    assert {row["category"]: row["value"] for row in latest["losses"]["by_category"]} == {"other": "-30.00"}


async def test_the_losses_by_category(client, as_admin, db_session, add_movement, stock):
    """Case 23: total equal to the losses part of the cycle and the inventory's order; a category without lines is absent."""
    closings = await three_closings(client, as_admin, db_session, add_movement, stock)

    losses = (await financial(client, as_admin, losses_cycle=await first_cycle_id(client, as_admin)))["losses"]

    detail = (await client.get(f"{CMV_URL}/cycles/{closings[1]['id']}", headers=as_admin)).json()["data"]
    assert losses["total_value"] == detail["parts"]["losses"] == "50.00"
    assert [(row["category"], row["value"], row["lines"]) for row in losses["by_category"]] == [("expired", "50.00", 1)]


async def test_an_old_loss_without_value_is_left_out(client, as_admin, db_session, add_movement, stock, admin_a):
    """Case 24."""
    await three_closings(client, as_admin, db_session, add_movement, stock)
    db_session.add(
        StockDeclaredLoss(
            company_id=stock["Carne"].company_id, created_by=admin_a[0].id, item_id=stock["Carne"].id, quantity=D(500), input_quantity=D("0.5"),
            input_unit="kg", cause="spoiled", occurred_at=at(10), actor_name="Cozinheiro A",
        )  # fmt: skip
    )
    await db_session.commit()

    data = await financial(client, as_admin)

    assert (data["losses"]["total_value"], data["losses"]["without_value_count"]) == ("30.00", 1)
    assert [(row["category"], row["without_value_count"]) for row in data["losses"]["by_category"]] == [("other", 0), ("spoiled", 1)]
    assert (data["top"]["losses"]["variation"], data["top"]["losses"]["no_comparison"], data["top"]["losses"]["without_value_count"]) == (None, "without_value", 1)


async def test_an_incomplete_newest_closing_is_told_apart(client, as_admin, admin_password, db_session, add_movement, stock):  # noqa: F811
    """Cases 26 and 27: the numbers stay on the last closed cycle; complete or reversed gives nothing."""
    await ledger(add_movement, stock)
    for n in (1, 8):
        await close_at(client, as_admin, db_session, stock, n)
    assert (await financial(client, as_admin))["incomplete_closing"] is None
    third = await close_at(client, as_admin, db_session, stock, 15, exclude=("Queijo", "Sal"))

    data = await financial(client, as_admin)

    assert data["incomplete_closing"] == {"execution_id": third["id"], "missing_items": 2}
    assert data["top"]["cycle"]["end_day"] != data["top"]["cycle"]["start_day"] and data["state"] == "ready"
    from tests.modules.stock_count.test_reversal_api import reverse

    assert (await reverse(client, admin_password["headers"], third)).status_code == 200
    assert (await financial(client, as_admin))["incomplete_closing"] is None


async def test_the_incomplete_closing_comes_in_the_empty_state_too(client, as_admin, db_session, stock):
    """Case 27."""
    closing = await close_at(client, as_admin, db_session, stock, 1, exclude=("Sal",))

    data = await financial(client, as_admin)

    assert data["state"] == "no_cycle" and data["incomplete_closing"] == {"execution_id": closing["id"], "missing_items": 1}


async def test_another_company_is_not_seen(client, as_admin, as_admin_b, db_session, add_movement, stock):
    """Case 28."""
    await three_closings(client, as_admin, db_session, add_movement, stock)

    theirs = await financial(client, as_admin_b)

    assert (theirs["state"], theirs["top"], theirs["incomplete_closing"]) == ("no_cycle", None, None)


async def test_the_cost_in_queries_and_no_writes(client, as_admin, db_session, db_engine, add_movement, stock):
    """Cases 29 and 31: a bounded number of statements and none of them writes."""
    await three_closings(client, as_admin, db_session, add_movement, stock)
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await financial(client, as_admin, losses_cycle=await first_cycle_id(client, as_admin))
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert not [s for s in statements if s.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
    assert len(statements) <= 40


@pytest.mark.parametrize(("losses_pick", "reads"), [("last", 2), ("middle", 2), ("oldest", 3)])
async def test_the_losses_are_read_once_per_distinct_cycle(monkeypatch, client, as_admin, db_session, add_movement, stock, losses_pick, reads):
    """Case 30."""
    await three_closings(client, as_admin, db_session, add_movement, stock)
    await close_at(client, as_admin, db_session, stock, 22)  # four closings, three cycles
    ids = [c["execution_id"] for c in (await client.get(f"{DASHBOARD_URL}/context", headers=as_admin)).json()["data"]["cycles"]]
    calls = []
    real = financial_service.get_loss_totals

    async def spy(session, ctx, *, after, until):
        calls.append((after, until))
        return await real(session, ctx, after=after, until=until)

    monkeypatch.setattr(financial_service, "get_loss_totals", spy)
    wanted = {"last": ids[0], "middle": ids[1], "oldest": ids[2]}[losses_pick]

    await financial(client, as_admin, losses_cycle=wanted, cmv_cycle=wanted)

    assert len(calls) == reads and len(set(calls)) == reads
