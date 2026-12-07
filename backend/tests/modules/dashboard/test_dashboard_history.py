"""GET /api/v1/dashboard/count-history (Dashboard 13 §10, cases 1 to 13). The closings are real (stock count tests)."""

from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, select

from src.modules.dashboard.services.variation import make_variation
from src.modules.inventory.database.model import StockMovement
from tests.modules.dashboard.conftest import DASHBOARD_URL, at, close_at, put  # noqa: F401
from tests.modules.stock_count.cycle_world import CMV_URL
from tests.modules.stock_count.test_cmv_cycles_api import reverse_line

pytestmark = pytest.mark.anyio

URL = f"{DASHBOARD_URL}/count-history"
D = Decimal


async def history(client, headers) -> dict:
    response = await client.get(URL, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.fixture
async def stock(make_item, add_movement):
    items = {name: await make_item(name=name) for name in ("Carne", "Sal")}
    await put(add_movement, items["Carne"], "initial_balance", "1000.00", 0, cost="0.04")
    return items


async def consumption(add_movement, stock, per_cycle: list[str], *, first: int = 8, step: int = 7) -> None:
    """One count line per cycle (weekly closings on days 1, 8, 15...; daily ones with first=2, step=1): the CMV of the cycle is the value."""
    for number, value in enumerate(per_cycle):
        await put(add_movement, stock["Carne"], "count_consumption", f"-{value}", first + step * number, 21, cost="0.04")


async def close_days(client, as_admin, db_session, stock, days) -> list[dict]:
    return [await close_at(client, as_admin, db_session, stock, n) for n in days]


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin(client, headers_of, role):
    """Case 1."""
    response = await client.get(URL, headers=headers_of[role])

    assert (response.status_code, response.json()["error"]["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(URL)).status_code == 401


async def test_the_admin_reads_it_without_cache(client, as_admin):
    """Case 1."""
    response = await client.get(URL, headers=as_admin)

    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"


async def test_no_cycle_with_none_or_one_closing(client, as_admin, db_session, stock):
    """Case 2."""
    assert (await history(client, as_admin))["cycles"] == []
    await close_at(client, as_admin, db_session, stock, 1)

    assert (await history(client, as_admin))["cycles"] == []


async def test_oldest_first_and_only_the_newest_is_the_last(client, as_admin, db_session, add_movement, stock):
    """Case 3."""
    await consumption(add_movement, stock, ["300.00", "200.00"])
    closings = await close_days(client, as_admin, db_session, stock, (1, 8, 15))

    cycles = (await history(client, as_admin))["cycles"]

    assert [c["cycle"]["execution_id"] for c in cycles] == [closings[1]["id"], closings[2]["id"]]
    assert [c["is_last_cycle"] for c in cycles] == [False, True]


async def test_only_the_eight_newest_and_the_oldest_compares_with_the_ninth(client, as_admin, db_session, add_movement, stock):
    """Case 4 and 5: ten cycles; the values are the totals of the cycle route."""
    await consumption(add_movement, stock, [f"{100 + 10 * n}.00" for n in range(10)], first=2, step=1)
    closings = await close_days(client, as_admin, db_session, stock, range(1, 12))

    cycles = (await history(client, as_admin))["cycles"]

    assert len(cycles) == 8
    assert [c["cycle"]["execution_id"] for c in cycles] == [c["id"] for c in closings[3:]]
    assert cycles[0]["value"] == "120.00" and cycles[0]["variation"] == make_variation(D(120), D(110)).model_dump(mode="json")
    for cycle in cycles[::3]:
        detail = (await client.get(f"{CMV_URL}/cycles/{cycle['cycle']['execution_id']}", headers=as_admin)).json()["data"]
        assert cycle["value"] == detail["total"]


async def test_the_variation_and_the_zero_base(client, as_admin, db_session, add_movement, stock):
    """Case 6: 120 over 100 is +20.0; a zero base gives the difference in R$."""
    await consumption(add_movement, stock, ["100.00", "120.00", "0.00"][:2])
    await put(add_movement, stock["Carne"], "count_consumption", "-50.00", 29, 21, cost="0.04")  # cycle 4: 50 over a zero cycle 3
    await close_days(client, as_admin, db_session, stock, (1, 8, 15, 22, 29))

    cycles = (await history(client, as_admin))["cycles"]

    assert [c["value"] for c in cycles] == ["100.00", "120.00", "0.00", "50.00"]
    assert (cycles[1]["variation"]["change_percent"], cycles[1]["variation"]["direction"]) == ("20.0", "up")
    assert (cycles[3]["variation"]["change_percent"], cycles[3]["variation"]["difference"]) == (None, "50.00")


async def test_an_incomplete_closing_leaves_a_gap(client, as_admin, db_session, add_movement, stock):
    """Case 7: A, B, C (incomplete), D, E: the cycles around C are not bars; the one after the gap has no neighbour."""
    await consumption(add_movement, stock, ["100.00", "110.00", "120.00", "130.00"])
    await close_days(client, as_admin, db_session, stock, (1, 8))
    await close_at(client, as_admin, db_session, stock, 15, exclude=("Sal",))
    await close_days(client, as_admin, db_session, stock, (22, 29))

    cycles = (await history(client, as_admin))["cycles"]

    assert len(cycles) == 2
    assert (cycles[0]["variation"], cycles[0]["no_comparison"]) == (None, "first_cycle")
    assert (cycles[1]["variation"], cycles[1]["no_comparison"]) == (None, "not_adjacent")


async def test_a_reversal_after_the_closing_marks_the_cycle(client, as_admin, admin_password, db_session, add_movement, stock):  # noqa: F811
    """Cases 8 and 9: the original cycle keeps its value and gets the badge; one without a revision has none."""
    await put(add_movement, stock["Carne"], "waste", "-40.00", 5, cost="0.04", reason="Caiu no chão")
    closings = await close_days(client, as_admin, db_session, stock, (1, 8, 15))
    waste = (await db_session.scalars(select(StockMovement).where(StockMovement.movement_type == "waste"))).one()
    before = await history(client, as_admin)
    assert (await reverse_line(client, admin_password["headers"], waste)).status_code == 201
    await close_at(client, as_admin, db_session, stock, None)

    cycles = (await history(client, as_admin))["cycles"]

    revised = next(c for c in cycles if c["cycle"]["execution_id"] == closings[1]["id"])
    assert revised["value"] == before["cycles"][0]["value"] == "40.00"
    assert (revised["revision"]["count"], revised["revision"]["reason"]) == (1, "Perda lançada por engano")
    assert revised["cycle"]["revised_at"] == revised["revision"]["at"]
    untouched = next(c for c in cycles if c["cycle"]["execution_id"] == closings[2]["id"])
    assert (untouched["revision"], untouched["cycle"]["revised_at"]) == (None, None)


async def test_a_negative_cmv_comes_as_it_is(client, as_admin, db_session, add_movement, stock):
    """Case 10: a surplus bigger than the consumption; the variation uses the absolute previous value."""
    await put(add_movement, stock["Carne"], "count_surplus", "100.00", 5, 21, cost="0.04")
    await put(add_movement, stock["Carne"], "count_surplus", "50.00", 12, 21, cost="0.04")
    await close_days(client, as_admin, db_session, stock, (1, 8, 15))

    cycles = (await history(client, as_admin))["cycles"]

    assert [c["value"] for c in cycles] == ["-100.00", "-50.00"]
    assert (cycles[1]["variation"]["change_percent"], cycles[1]["variation"]["direction"]) == ("50.0", "up")


async def test_the_reference_of_each_bar(client, as_admin, db_session, add_movement, stock):
    """Case 11."""
    await consumption(add_movement, stock, ["100.00"])
    closings = await close_days(client, as_admin, db_session, stock, (1, 8))

    [cycle] = (await history(client, as_admin))["cycles"]

    ref = cycle["cycle"]
    assert ref["execution_id"] == closings[1]["id"] and ref["code"] == closings[1]["code"]
    assert datetime.fromisoformat(ref["from_at"]) == datetime.fromisoformat(ref["start_cut_at"]) + timedelta(microseconds=1)
    assert datetime.fromisoformat(ref["to_at"]) == datetime.fromisoformat(ref["end_cut_at"]) + timedelta(microseconds=1)


async def test_another_company_is_not_seen(client, as_admin, as_admin_b, db_session, add_movement, stock):
    """Case 12."""
    await close_days(client, as_admin, db_session, stock, (1, 8))

    assert (await history(client, as_admin_b))["cycles"] == []


async def test_the_cost_does_not_grow_with_the_cycles_and_nothing_is_written(client, as_admin, db_session, db_engine, add_movement, stock):
    """Case 13: the reads of the contract only, and no writes."""
    await consumption(add_movement, stock, ["100.00"] * 4)
    await close_days(client, as_admin, db_session, stock, range(1, 6))
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await history(client, as_admin)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert not [s for s in statements if s.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]
    assert len(statements) <= 40
