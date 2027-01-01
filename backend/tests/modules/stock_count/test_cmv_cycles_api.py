"""GET /stock-count/cmv and /cmv/cycles/{id}: the CMV by closed cycle (Stock-Count 30 §10, cases 09 to 24
and 30 to 32). The ledger is written by hand and the closings are real; see `cycle_world.py`."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.sales.conftest import make_posting  # noqa: F401
from tests.modules.stock_count.conftest import error, unit
from tests.modules.stock_count.cycle_world import (
    CMV_URL,
    close_at,
    cmv,
    cmv_of,
    day,
    late_at_book,
    move_cut,
    partial_at,
    put,
)
from tests.modules.stock_count.test_closings_api import start_closing
from tests.modules.stock_count.test_count_labels_api import read
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.test_reversal_api import reverse
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, discard, measured, portion_id, validate

pytestmark = pytest.mark.anyio

BEEF, CHEESE = "0.04", "0.06"  # R$ per gram: R$ 40/kg and R$ 60/kg (planning §12)


@pytest.fixture
async def beef(make_item):
    return await make_item(name="Carne")


@pytest.fixture
async def cheese(make_item):
    return await make_item(name="Queijo")


@pytest.fixture
async def salt(make_item):
    """An item without lines: with it a count of one item is a partial count, not a closing."""
    return await make_item(name="Sal")


def money(value) -> Decimal:
    return Decimal(value)


def composed(composition: dict) -> Decimal:
    """What the composition adds up to: the surpluses lower the CMV (Stock-Count 33)."""
    plus = ("unexplained", "production", "adjustments", "losses", "others")
    return sum(money(composition[name]) for name in plus) - money(composition["surpluses"])


async def beef_ledger(add_movement, beef) -> None:
    """Planning §12.1: R$ 4.000 at the first closing; purchases, a loss, a partial count, a closing count."""
    for kind, value, n, hour in (
        ("initial_balance", "4000.00", 0, 12), ("purchase", "2000.00", 3, 12), ("waste", "-200.00", 5, 12),
        ("count_consumption", "-1000.00", 5, 20), ("purchase", "1600.00", 8, 12), ("count_consumption", "-1200.00", 8, 21),
        ("purchase", "800.00", 10, 12), ("waste", "-160.00", 12, 12), ("count_consumption", "-1440.00", 15, 21),
    ):  # fmt: skip
        await put(add_movement, beef, kind, value, n, hour, cost=BEEF)


@pytest.fixture
async def planned(client, as_admin, db_session, add_movement, beef, salt):
    """Planning §12.1: closings on days 1, 8 and 15, and a partial count on day 5."""
    await beef_ledger(add_movement, beef)
    items = {"Carne": beef, "Sal": salt}
    first = await close_at(client, as_admin, db_session, items, 1)
    partial = await partial_at(client, as_admin, db_session, beef, 5)
    second = await close_at(client, as_admin, db_session, items, 8)
    third = await close_at(client, as_admin, db_session, items, 15)
    return {"items": items, "closings": [first, second, third], "partial": partial}


async def test_planning_12_1_beef(client, as_admin, planned):
    """Case 09 and 14 (T10): the partial count creates no cycle. Spec 33 · case 01."""
    data = await cmv_of(client, as_admin, 1, 15)

    assert [(c["total"], c["partial_counts"], c["revisions"]) for c in data["cycles"]] == [("2400.00", 1, []), ("1600.00", 0, [])]
    assert (data["total"], data["incomplete"]) == ("4000.00", [])
    codes = [planned["closings"][0]["code"], planned["closings"][1]["code"], planned["closings"][2]["code"]]
    assert [(c["start"]["execution"]["code"], c["end"]["execution"]["code"]) for c in data["cycles"]] == [
        (codes[0], codes[1]), (codes[1], codes[2]),
    ]  # the partial count is not an end
    first = data["cycles"][0]
    assert (first["opening_value"], first["entries_value"], first["closing_value"]) == ("4000.00", "3600.00", "5200.00")
    assert (first["parts"]["raw_counted"], first["parts"]["losses"], first["revenue"], first["cmv_percent"]) == ("2200.00", "200.00", None, None)
    assert (first["stock_value"], first["stock_cmv_percent"]) == ("7600.00", "31.6")  # filled with sales off
    composition = first["composition"]
    assert money(composition["unexplained"]) == money(first["parts"]["raw_counted"]) - money(first["parts"]["semi_produced"])
    assert (composition["losses"], composed(composition)) == ("200.00", money(first["total"]))


async def cheese_ledger(add_movement, cheese) -> None:
    """Planning §12.2: the cheese, with the count of the late count dated at the second closing."""
    for kind, value, n, hour in (
        ("initial_balance", "2400.00", 0, 12), ("purchase", "1200.00", 4, 12), ("waste", "-120.00", 7, 12),
        ("count_consumption", "-480.00", 8, 21), ("purchase", "600.00", 12, 12), ("count_consumption", "-840.00", 15, 21),
    ):  # fmt: skip
        await put(add_movement, cheese, kind, value, n, hour, cost=CHEESE)


@pytest.fixture
def both(client, as_admin, db_session, add_movement, beef, cheese, salt):
    """Closings on days 1, 8 and 15; the second one without the cheese. `late`: the cheese gets its
    late count (made before the third closing starts, Stock-Count 29 D3)."""

    async def build(*, late: bool) -> dict:
        await beef_ledger(add_movement, beef)
        await cheese_ledger(add_movement, cheese)
        items = {"Carne": beef, "Queijo": cheese, "Sal": salt}
        first = await close_at(client, as_admin, db_session, items, 1)
        second = await close_at(client, as_admin, db_session, items, 8, exclude=("Queijo",))
        made = await late_at_book(client, as_admin, db_session, items, second, "Queijo") if late else None
        third = await close_at(client, as_admin, db_session, items, 15)
        return {"items": items, "closings": [first, second, third], "late": made}

    return build


async def test_planning_12_2_cheese_before_the_late_count(client, as_admin, both):
    """Case 10: the cycles around the closing without the cheese show no value."""
    await both(late=False)
    data = await cmv_of(client, as_admin, 1, 15)

    assert (data["cycles"], data["total"]) == ([], None)
    assert [row["missing_items"] for row in data["incomplete"]] == [1, 1]
    assert all(set(row) == {"start", "end", "missing_items"} for row in data["incomplete"])


async def test_planning_12_2_and_12_3_after_the_late_count(client, as_admin, both):
    """Cases 11 and 12 (T11): the late count of day 9, dated at day 8, closes both cycles."""
    await both(late=True)

    data = await cmv_of(client, as_admin, 1, 15)
    detail = [(await client.get(f"{CMV_URL}/cycles/{c['end']['execution']['id']}", headers=as_admin)).json()["data"] for c in data["cycles"]]

    assert [c["total"] for c in data["cycles"]] == ["3000.00", "2440.00"] and data["total"] == "5440.00"
    assert data["incomplete"] == []
    cheese_cmv = [next(i for i in d["items"] if i["name"] == "Queijo")["cmv"] for d in detail]
    assert cheese_cmv == ["600.00", "840.00"]
    assert (data["cycles"][0]["opening_value"], data["cycles"][1]["closing_value"]) == ("6400.00", "7160.00")
    assert sum(Decimal(c["entries_value"]) for c in data["cycles"]) == Decimal("6200.00")
    for d in detail:
        assert all(Decimal(i["opening_value"]) + Decimal(i["entries_value"]) - Decimal(i["closing_value"]) == Decimal(i["cmv"]) for i in d["items"])


async def average_cost_world(client, as_admin, db_session, add_movement, make_item, *, partial: bool) -> dict:
    """ADR-003 §3: 10 kg at R$ 5.00/kg (R$ 50.00) at the first closing, a purchase of R$ 80.00 on day 4 and a
    closing on day 8. The values of the lines are the ones the average cost gives in each case; with a
    partial count (day 3) the count of day 8 is smaller because the partial count took R$ 40.00 first."""
    supply, salt = await make_item(name="Insumo"), await make_item(name="Sal")
    cost = "0.005"
    await put(add_movement, supply, "initial_balance", "50.00", 0, cost=cost)
    if partial:
        await put(add_movement, supply, "count_consumption", "-40.00", 3, 20, cost=cost)
    await put(add_movement, supply, "purchase", "80.00", 4, cost=cost)
    await put(add_movement, supply, "count_consumption", "-45.00" if partial else "-91.00", 8, 21, cost=cost)
    items = {"Insumo": supply, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    if partial:
        await partial_at(client, as_admin, db_session, supply, 3)
    await close_at(client, as_admin, db_session, items, 8)
    return await cmv_of(client, as_admin, 1, 8)


async def test_average_cost_with_a_partial_count(client, as_admin, db_session, add_movement, make_item):
    """Case 13 (with the partial count): R$ 85.00 = 50 + 80 - 45, the identity holds. Spec 33 · case 02."""
    data = await average_cost_world(client, as_admin, db_session, add_movement, make_item, partial=True)

    [cycle] = data["cycles"]
    assert (cycle["total"], cycle["partial_counts"]) == ("85.00", 1)
    assert (cycle["opening_value"], cycle["entries_value"], cycle["closing_value"]) == ("50.00", "80.00", "45.00")
    assert (cycle["stock_value"], cycle["stock_cmv_percent"]) == ("130.00", "65.4")


async def test_average_cost_without_a_partial_count(client, as_admin, db_session, add_movement, make_item):
    """Case 13 (the same data, without it): R$ 91.00 = 50 + 80 - 39; the difference is the average cost (ADR-003 §3)."""
    data = await average_cost_world(client, as_admin, db_session, add_movement, make_item, partial=False)

    [cycle] = data["cycles"]
    assert (cycle["total"], cycle["partial_counts"]) == ("91.00", 0)
    assert (cycle["opening_value"], cycle["entries_value"], cycle["closing_value"]) == ("50.00", "80.00", "39.00")
    assert (cycle["stock_value"], cycle["stock_cmv_percent"]) == ("130.00", "70.0")


async def reverse_line(client, headers, line, reason: str = "Perda lançada por engano"):
    return await client.post(
        f"/api/v1/inventory/movements/{line.id}/reversal", json={"password": ADMIN_PASSWORD, "reason": reason}, headers=headers
    )


async def test_a_reversal_dated_today_revises_the_cycle(client, as_admin, admin_password, db_session, add_movement, beef, salt):  # noqa: F811
    """Case 15 (T5/T12): a loss of day 5 reversed after the second closing; the reversal is dated now."""
    await beef_ledger(add_movement, beef)
    waste = (
        await db_session.scalars(
            select(StockMovement).where(StockMovement.item_id == beef.id, StockMovement.movement_type == "waste").order_by(StockMovement.effective_at)
        )
    ).first()
    items = {"Carne": beef, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    await close_at(client, as_admin, db_session, items, 8)
    response = await reverse_line(client, admin_password["headers"], waste)
    assert response.status_code == 201, response.text
    await close_at(client, as_admin, db_session, items, None)  # the third closing is now: the reversal falls in its cycle

    data = await cmv_of(client, as_admin, 1, 40)

    first, second = data["cycles"]
    assert first["total"] == "2400.00"  # the loss stays in the cycle it was dated in
    [revision] = first["revisions"]
    assert (revision["kind"], revision["reason"], revision["movement_type"], revision["value"]) == (
        "reversal", "Perda lançada por engano", "waste", "200.00",
    )  # fmt: skip
    assert revision["item"]["name"] == "Carne"
    assert second["parts"]["losses"] == "-40.00"  # 160 of day 12 less the 200 given back
    assert datetime.fromisoformat(revision["at"]).date() == datetime.now(UTC).date()


async def test_reversing_a_closing_opens_its_cycle_until_the_late_counts(
    client, as_admin, admin_password, db_session, add_movement, beef, salt  # noqa: F811
):
    """Case 16 (T5): the cycle of a reversed closing shows no value; the late counts bring it back, revised,
    and the next closing, made after them, closes the second cycle with the same note."""
    await beef_ledger(add_movement, beef)
    items = {"Carne": beef, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8)
    response = await reverse(client, admin_password["headers"], second)
    assert response.status_code == 200, response.text

    data = await cmv_of(client, as_admin, 1, 15)

    assert (data["cycles"], data["total"]) == ([], None)
    assert [row["missing_items"] for row in data["incomplete"]] == [2]  # Carne and Sal: nobody measures them now
    await late_at_book(client, as_admin, db_session, items, second, "Carne", "Sal")
    await close_at(client, as_admin, db_session, items, 15)

    again = await cmv_of(client, as_admin, 1, 15)

    assert [c["total"] for c in again["cycles"]] == ["2400.00", "1600.00"]
    assert [[r["kind"] for r in c["revisions"]] for c in again["cycles"]] == [["closing_reversed"], ["closing_reversed"]]
    assert again["cycles"][0]["revisions"][0]["reason"] == "Contagem lançada errada"


async def test_the_period_keeps_only_whole_cycles(client, as_admin, planned):
    """Case 18."""
    first_half = await cmv_of(client, as_admin, 1, 8)
    second_half = await cmv_of(client, as_admin, 2, 15)
    cut_in_the_middle = await cmv_of(client, as_admin, 3, 12)

    assert [c["total"] for c in first_half["cycles"]] == ["2400.00"]
    assert [c["total"] for c in second_half["cycles"]] == ["1600.00"]
    assert (cut_in_the_middle["cycles"], cut_in_the_middle["total"]) == ([], None)


async def test_without_two_closings_there_is_no_cycle(client, as_admin, db_session, add_movement, beef, salt):
    """Case 19."""
    none = await cmv_of(client, as_admin, 1, 15)
    await beef_ledger(add_movement, beef)
    await close_at(client, as_admin, db_session, {"Carne": beef, "Sal": salt}, 1)
    one = await cmv_of(client, as_admin, 1, 15)

    for data in (none, one):
        assert (data["cycles"], data["incomplete"], data["total"]) == ([], [], None)


async def test_invalid_periods(client, as_admin):
    """Case 20."""
    inverted = await cmv(client, as_admin, 5, 4)
    too_long = await cmv(client, as_admin, 0, 366)  # 367 days
    in_the_future = await cmv(client, as_admin, 39, 41)

    for response in (inverted, too_long, in_the_future):
        assert (response.status_code, error(response)["code"]) == (422, "CMV_PERIOD_INVALID")
    assert (await cmv(client, as_admin, 35, 40)).status_code == 200


async def test_the_detail_of_a_cycle(client, as_admin, db_session, add_movement, beef, salt, make_item):
    """Case 21: item by item, with a surplus flagged as negative. Spec 33 · case 04."""
    extra = await make_item(name="Cebola")
    await beef_ledger(add_movement, beef)
    await put(add_movement, extra, "initial_balance", "100.00", 0, cost="0.01")
    await put(add_movement, extra, "count_surplus", "30.00", 8, 21, cost="0.01")
    items = {"Carne": beef, "Cebola": extra, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8)

    response = await client.get(f"{CMV_URL}/cycles/{second['id']}", headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert [i["name"] for i in data["items"]] == ["Carne", "Cebola"]  # by name; the salt has nothing in the cycle
    carne, onion = data["items"]
    assert (carne["opening_value"], carne["entries_value"], carne["closing_value"], carne["cmv"], carne["negative"]) == (
        "4000.00", "3600.00", "5200.00", "2400.00", False,
    )  # fmt: skip
    assert (onion["cmv"], onion["negative"], onion["parts"]["surpluses"]) == ("-30.00", True, "30.00")
    assert data["total"] == "2370.00"
    assert data["composition"]["surpluses"] == data["parts"]["surpluses"] == "30.00"
    assert composed(data["composition"]) == money(data["total"])


async def test_the_detail_refusals(client, as_admin, planned):
    """Case 22."""
    first, second, _ = planned["closings"]
    regular = planned["partial"]

    from_first = await client.get(f"{CMV_URL}/cycles/{first['id']}", headers=as_admin)
    from_partial = await client.get(f"{CMV_URL}/cycles/{regular['id']}", headers=as_admin)
    unknown = await client.get(f"{CMV_URL}/cycles/{uuid.uuid4()}", headers=as_admin)

    assert [(r.status_code, error(r)["code"]) for r in (from_first, from_partial, unknown)] == [(404, "CYCLE_NOT_FOUND")] * 3


async def test_the_detail_of_an_incomplete_cycle(client, as_admin, both):
    """Case 22: the cycle that ends at a closing missing the cheese."""
    world = await both(late=False)

    response = await client.get(f"{CMV_URL}/cycles/{world['closings'][1]['id']}", headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "CYCLE_NOT_CLOSED")
    assert error(response)["message"] == "Este ciclo está incompleto: faltam insumos sem medição."


async def test_no_percent_without_the_confirmed_days(client, as_admin, make_posting, planned):  # noqa: F811
    """Case 23, revised by Stock-Count 62: sales posted, and nobody confirmed the days of sales of the closings."""
    await make_posting(period_start=day(2), period_end=day(2))

    data = await cmv_of(client, as_admin, 1, 15)

    assert [(c["revenue"], c["cmv_percent"]) for c in data["cycles"]] == [(None, None), (None, None)]
    assert [c["sales"]["reasons"] for c in data["cycles"]] == [["sales_day_unconfirmed"]] * 2


async def test_only_the_admin_and_only_the_company(client, as_admin, as_stockist, as_cook, as_admin_b, planned):
    """Case 24. Spec 33 · case 05."""
    refused = [await cmv(client, headers, 1, 15) for headers in (as_stockist, as_cook)]
    detail = [await client.get(f"{CMV_URL}/cycles/{planned['closings'][1]['id']}", headers=headers) for headers in (as_stockist, as_cook)]
    other = await cmv_of(client, as_admin_b, 1, 15)
    other_detail = await client.get(f"{CMV_URL}/cycles/{planned['closings'][1]['id']}", headers=as_admin_b)

    assert [r.status_code for r in (*refused, *detail)] == [403] * 4
    assert (other["cycles"], other["total"]) == ([], None)
    assert (other_detail.status_code, error(other_detail)["code"]) == (404, "CYCLE_NOT_FOUND")


async def test_semi_prepared_cycle_has_no_estimate(client, as_admin, db_session, add_movement, beef, salt, make_item):
    """Spec 33 · case 03. Case 17 (T9): the estimate of an order is not in the ledger; the semi enters by its Entrada and
    leaves by the readings, so what the cycle shows is the raw counted and the semi's parts that net out."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    await beef_ledger(add_movement, beef)
    await put(add_movement, sauce, "production_output", "300.00", 4, cost="0.01")
    await put(add_movement, sauce, "label_use", "-300.00", 6, cost="0.01")
    items = {"Carne": beef, "Molho": sauce, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8)

    data = await cmv_of(client, as_admin, 1, 15)
    detail = (await client.get(f"{CMV_URL}/cycles/{second['id']}", headers=as_admin)).json()["data"]

    [cycle] = data["cycles"]
    molho = next(i for i in detail["items"] if i["name"] == "Molho")
    assert (molho["cmv"], molho["parts"]["semi_produced"], molho["parts"]["semi_out"]) == ("0.00", "300.00", "300.00")
    assert cycle["total"] == "2400.00"  # the raw counted of the beef; the semi adds nothing
    assert cycle["parts"]["semi_produced"] == "300.00" and cycle["parts"]["semi_out"] == "300.00"
    composition = cycle["composition"]
    assert composition["production"] == cycle["parts"]["semi_out"] == "300.00"
    assert money(composition["unexplained"]) == money(cycle["parts"]["raw_counted"]) - money("300.00")


async def cheese_cycle_world(client, as_admin, db_session, add_movement, beef, cheese, salt, *, minus=None) -> dict:
    """The cheese misses the second closing and gets its late count before the third one; `minus` kilos
    less than the book in that late count write a line of the count (dated at the closing)."""
    await beef_ledger(add_movement, beef)
    for kind, value, n, hour in (("initial_balance", "2400.00", 0, 12), ("purchase", "1200.00", 4, 12), ("waste", "-120.00", 7, 12)):
        await put(add_movement, cheese, kind, value, n, hour, cost=CHEESE)
    items = {"Carne": beef, "Queijo": cheese, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8, exclude=("Queijo",))
    await late_at_book(client, as_admin, db_session, items, second, "Queijo", minus=minus)
    await close_at(client, as_admin, db_session, items, 15)
    return items


async def test_a_line_written_after_the_validation_marks_only_its_item(client, as_admin, db_session, add_movement, beef, cheese, salt):
    """Case 30 (Q2A): a waste of the cheese, dated in the cycle, written directly in the ledger afterwards."""
    await cheese_cycle_world(client, as_admin, db_session, add_movement, beef, cheese, salt)
    before = await cmv_of(client, as_admin, 1, 15)
    assert [c["revisions"] for c in before["cycles"]] == [[], []]
    await put(add_movement, cheese, "waste", "-90.00", 5, cost=CHEESE, reason="Queijo caiu no chão")

    data = await cmv_of(client, as_admin, 1, 15)

    first = data["cycles"][0]
    [revision] = first["revisions"]
    assert (revision["kind"], revision["item"]["name"], revision["value"], revision["reason"]) == (
        "changed_since_validation", "Queijo", "90.00", "Queijo caiu no chão",
    )  # fmt: skip
    assert revision["movement_type"] == "waste" and datetime.fromisoformat(revision["at"]).date() == datetime.now(UTC).date()
    assert first["total"] == str(Decimal(before["cycles"][0]["total"]) + Decimal("90.00"))
    assert data["cycles"][1]["revisions"] == []  # the beef, and the next cycle, are as they were


async def test_a_retroactive_entry_changes_the_values_but_not_the_cmv(client, as_admin, db_session, add_movement, planned):
    """Case 31 (Q2A): a purchase received on day 3, entered after the closing of day 8."""
    before = (await cmv_of(client, as_admin, 1, 15))["cycles"][0]
    await put(add_movement, planned["items"]["Carne"], "purchase", "500.00", 3, cost=BEEF)

    after = (await cmv_of(client, as_admin, 1, 15))["cycles"][0]

    assert (after["entries_value"], after["closing_value"]) == ("4100.00", "5700.00")
    assert (after["total"], after["revisions"]) == (before["total"], [])


async def test_the_late_count_sets_the_marker_of_its_item(client, as_admin, db_session, add_movement, beef, cheese, salt):
    """Case 32 (Q2A): the line of the late count itself (8 kg, R$ 480.00 at the closing) does not mark the cycle."""
    await cheese_cycle_world(client, as_admin, db_session, add_movement, beef, cheese, salt, minus={"Queijo": 8})

    data = await cmv_of(client, as_admin, 1, 15)

    first = data["cycles"][0]
    assert first["revisions"] == []
    cheese_cmv = Decimal("120.00") + Decimal("480.00")  # the loss of day 7 and the count of the late count
    first_detail = (await client.get(f"{CMV_URL}/cycles/{first['end']['execution']['id']}", headers=as_admin)).json()["data"]
    assert next(i for i in first_detail["items"] if i["name"] == "Queijo")["cmv"] == str(cheese_cmv)


async def test_a_discarded_pot_is_a_loss_and_not_a_way_out(client, as_admin, db_session, make_item, make_lot):
    """Stock-Count 63: the CMV shows what is left of the pot under the losses only."""
    sauce = await make_item(name="Molho", kind="semi_prepared")
    pot = await make_lot(sauce, code="OP-2026-085", quantity=5000, cost="0.0128")
    first, [row] = await start_closing(client, as_admin)
    await read(client, as_admin, first, row, pot, weight="5", weight_unit="kg")
    row = (await client.get(f"{EXECUTIONS_URL}/{first['id']}/items", headers=as_admin)).json()["data"][0]
    await measured(client, as_admin, first, row, unit("0", "kg"))
    await submit(client, as_admin, first)
    assert (await validate(client, as_admin, first)).status_code == 200
    await move_cut(db_session, first, 1)
    second, [row] = await start_closing(client, as_admin)
    await measured(client, as_admin, second, row, unit("0", "kg"))
    await submit(client, as_admin, second)
    response = await validate(client, as_admin, second, discards=[discard(await portion_id(db_session, pot, 1))])
    assert response.status_code == 200, response.text

    [cycle] = (await cmv_of(client, as_admin, 1, 40))["cycles"]

    assert (cycle["parts"]["losses"], cycle["parts"]["semi_out"]) == ("64.00", "0")
