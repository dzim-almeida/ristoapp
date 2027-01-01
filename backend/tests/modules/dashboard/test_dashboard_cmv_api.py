"""GET /dashboard/cmv over a real ledger (Dashboard 02 §10, cases 17 to 29). The days are the ones of
`cycle_world.py`: a complete count on day 1, another on day 8 and the last one on day 15."""

import uuid
from decimal import Decimal as D

import pytest

from src.modules.dashboard.services import cmv as cmv_service
from src.modules.inventory.constants import EXPIRED_LOSS_REASON
from src.modules.stock_count.database import repository
from tests.item_replacement import recorded_statements
from tests.modules.dashboard.conftest import DASHBOARD_URL
from tests.modules.stock_count.cycle_world import cmv_of, confirm_sales_day, day, put, sales_on, switch_sales

pytestmark = pytest.mark.anyio


@pytest.fixture(autouse=True)
def sales_off(monkeypatch):
    switch_sales(monkeypatch, False)


def closes(flow: dict) -> bool:
    value = {name: D(each) for name, each in flow.items() if name.endswith("_value") and each is not None}
    entered = value["opening_value"] + value["purchases_value"] + value["initial_balance_value"] + value["cost_adjustments_value"]
    return entered + value["outside_change_value"] - value["closing_value"] == D(flow["cmv"])


def adds_up(data: dict) -> bool:
    """§9: every row closes, the rows add up to the total and the path to the CMV."""
    path, groups = data["path"], data["groups"]
    parts = sum(D(path[part] or 0) for part in ("sales", "production", "losses", "adjustments", "unexplained"))
    rows = [*groups["rows"], groups["total"]]
    return (
        parts == D(path["total"]) == D(data["summary"]["cmv"]) == D(groups["total"]["cmv"])
        and all(map(closes, rows))
        and sum(D(row["cmv"]) for row in groups["rows"]) == D(groups["total"]["cmv"])
        and data["losses"]["total"] == path["losses"] == data["summary"]["losses_value"]
        and D(data["stock"]["total"]) == D(groups["total"]["closing_value"])
    )


def rows_by_name(data: dict) -> dict:
    return {row["group"]["name"]: row for row in data["groups"]["rows"]}


@pytest.fixture
def two_cycles(write, close):
    """The first cycle has a CMV of R$ 340 and the second, of R$ 230."""

    async def factory(**middle) -> list[dict]:
        await write(
            ("Carne", "start", "2000.00", 0), ("Sal", "start", "100.00", 0), ("Molho", "start", "50.00", 0),
        )  # fmt: skip
        counts = [await close(1)]
        await write(
            ("Carne", "buy", "500.00", 2), ("Detergente", "buy", "80.00", 2), ("Carne", "waste", "-40.00", 3),
            ("Carne", "count", "-300.00", 5), ("Molho", "make", "120.00", 4), ("Molho", "read", "-120.00", 6),
        )  # fmt: skip
        counts.append(await close(8, **middle))
        await write(
            ("Carne", "buy", "400.00", 9), ("Sal", "buy", "60.00", 9), ("Carne", "count", "-200.00", 12), ("Sal", "count", "-20.00", 12),
            ("Molho", "read", "-10.00", 12),
        )  # fmt: skip
        return [*counts, await close(15)]

    return factory


async def test_two_cycles_without_the_sales(client, as_admin, get, two_cycles):
    """Case 17, and the same CMV of the count screen."""
    counts = await two_cycles()

    data = await get("/cmv", period="last_3_cycles")

    assert data["summary"] == {"cmv": "570.00", "stock_value": "2540.00", "purchases_value": "960.00", "losses_value": "40.00"}
    assert data["stock"]["count"] == {"id": counts[2]["id"], "code": counts[2]["code"], "day": day(15).isoformat()}
    assert [(row["group"]["name"], row["value"], row["percent"]) for row in data["stock"]["groups"]] == [
        ("Carnes", "2360.00", "92.9"), ("Mercearia", "140.00", "5.5"), ("Preparos", "40.00", "1.6"),
    ]  # fmt: skip
    assert data["path"] == {
        "sales": None, "production": "130.00", "losses": "40.00", "adjustments": "0.00", "unexplained": "400.00", "total": "570.00",
    }  # fmt: skip
    assert (data["sales"]["status"], data["sales"]["cycles"], data["sales"]["reasons"]) == ("off", 2, [])
    results = data["results"]
    assert (results["chart_by"], results["chart_unit"]) == ("cycle", "money")
    assert [(cycle["cmv"], cycle["days"], cycle["stock_value"], cycle["sales"]) for cycle in results["cycles"]] == [
        ("340.00", 7, "2310.00", None), ("230.00", 7, "2540.00", None),
    ]  # fmt: skip
    assert adds_up(data)
    shown = await cmv_of(client, as_admin, 1, 15)
    assert [cycle["total"] for cycle in shown["cycles"]] == [cycle["cmv"] for cycle in results["cycles"]]


async def test_the_groups(get, two_cycles):
    """The largest CMV first and the preparations last, with what was made and what left."""
    await two_cycles()

    groups = (await get("/cmv", period="last_3_cycles"))["groups"]

    assert [(row["group"]["name"], row["cmv"], row["cmv_percent"], row["items"], row["in_block"]) for row in groups["rows"]] == [
        ("Carnes", "540.00", "94.7", 1, True), ("Mercearia", "20.00", "3.5", 1, True), ("Preparos", "10.00", "1.8", 1, True),
    ]  # fmt: skip
    sauce = groups["rows"][-1]
    assert (sauce["group"]["kind"], sauce["opening_value"], sauce["produced_value"], sauce["left_value"], sauce["closing_value"]) == (
        "preparations", "50.00", "120.00", "130.00", "40.00",
    )  # fmt: skip
    assert (groups["others"], groups["total"]["cmv_percent"]) == (None, "100.0")


async def test_a_group_out_of_the_cmv(add_movement, items, write, get, two_cycles):
    """Case 23: only its purchases, and only in `outside`."""
    await write(("Detergente", "start", "20.00", 0))
    await put(add_movement, items["Detergente"], "waste", "-7.00", 1, 23, cost="0.01")
    await two_cycles()

    data = await get("/cmv", period="last_3_cycles")

    [cleaning] = data["groups"]["outside"]
    assert (cleaning["group"]["name"], cleaning["counts_in_cmv"], cleaning["purchases_value"]) == ("Limpeza", False, "80.00")
    assert (data["groups"]["outside_purchases_value"], data["summary"]["purchases_value"]) == ("80.00", "960.00")
    assert "Limpeza" not in {*rows_by_name(data), *(row["group"]["name"] for row in data["stock"]["groups"])}
    assert adds_up(data)


async def test_an_incomplete_count_in_the_middle(get, two_cycles, write, close):
    """Case 22: the cycles around it are left out, with what they lack, and the account still closes."""
    counts = await two_cycles(exclude=("Sal",))
    await write(("Carne", "count", "-100.00", 18))
    await close(22)
    params = {"period": "custom", "first_count_id": counts[0]["id"], "last_count_id": counts[2]["id"]}

    nothing = await get("/cmv", **params)
    one = await get("/cmv", period="last_cycle")
    await write(("Carne", "count", "-50.00", 25))
    last = await close(29)

    assert (nothing["summary"]["cmv"], nothing["results"]) == (None, None)
    assert (one["summary"]["cmv"], len(one["results"]["cycles"])) == ("100.00", 1)
    whole = await get("/cmv", period="custom", first_count_id=counts[0]["id"], last_count_id=last["id"])
    assert [(cycle["excluded"], cycle["cmv"], cycle["stock_value"]) for cycle in whole["results"]["cycles"]] == [
        (True, None, None), (True, None, "2540.00"), (False, "100.00", "2440.00"), (False, "50.00", "2390.00"),
    ]  # fmt: skip
    missing = whole["results"]["cycles"][0]["missing_at"]
    assert (missing["code"], missing["missing_items"]) == (counts[1]["code"], 1)
    assert (whole["summary"]["cmv"], whole["results"]["total"]["cycles"]) == ("150.00", 2)
    assert adds_up(whole)


async def test_a_skipped_cycle_between_two_chosen_ones(get, write, close):
    """Case 22, the skipped one in the middle: what the stock changed there is `outside_change`."""
    await write(("Carne", "start", "1000.00", 0), ("Sal", "start", "100.00", 0))
    counts = [await close(1)]
    for n, broken in ((5, False), (9, True), (13, False), (17, False)):
        await write(("Carne", "buy", "50.00", n - 1), ("Carne", "count", "-80.00", n - 1))
        counts.append(await close(n, exclude=("Sal",) if broken else ()))

    data = await get("/cmv", period="custom", first_count_id=counts[0]["id"], last_count_id=counts[4]["id"])

    meats = rows_by_name(data)["Carnes"]
    assert (meats["opening_value"], meats["purchases_value"], meats["outside_change_value"]) == ("1000.00", "100.00", "-60.00")
    assert (meats["closing_value"], meats["cmv"], data["summary"]["purchases_value"]) == ("880.00", "160.00", "100.00")
    assert adds_up(data)


async def test_the_losses_by_cause(add_movement, items, get, write, close, lose):
    """Case 24: the largest first, the expired ones as a cause of their own, and none with zero."""
    await write(("Carne", "start", "1000.00", 0))
    await close(1)
    for value, cause in (("10.00", "dropped"), ("30.00", "spoiled"), ("5.00", "spoiled")):
        await lose("Carne", value, 3, cause)
    await put(add_movement, items["Carne"], "waste", "-20.00", 4, cost="0.01", reason=EXPIRED_LOSS_REASON)
    await write(("Carne", "waste", "-8.00", 5))
    await close(8)

    data = await get("/cmv")

    assert [(row["cause"], row["value"]) for row in data["losses"]["causes"]] == [
        ("spoiled", "35.00"), ("expired", "20.00"), ("dropped", "10.00"), ("unknown", "8.00"),
    ]  # fmt: skip
    assert data["losses"]["total"] == "73.00" and adds_up(data)


async def test_an_item_that_was_left_over(get, write, close):
    """Case 26."""
    await write(("Carne", "start", "100.00", 0), ("Sal", "start", "10.00", 0))
    await close(1)
    await write(("Carne", "count_surplus", "15.00", 7), ("Sal", "count", "-2.00", 7))
    await close(8)

    data = await get("/cmv")

    assert (rows_by_name(data)["Carnes"]["cmv"], data["summary"]["cmv"]) == ("-15.00", "-13.00")
    assert rows_by_name(data)["Mercearia"]["cmv_percent"] is None
    assert data["path"]["adjustments"] == "-15.00" and adds_up(data)


async def test_an_item_registered_with_stock_in_the_cycle(get, write, close):
    """Case 27."""
    await write(("Carne", "start", "100.00", 0))
    await close(1)
    await write(("Sal", "start", "70.00", 3), ("Sal", "buy", "30.00", 4), ("Sal", "count", "-20.00", 5))
    await close(8)

    data = await get("/cmv")

    salt = rows_by_name(data)["Mercearia"]
    assert (salt["initial_balance_value"], salt["purchases_value"], salt["cmv"]) == ("70.00", "30.00", "20.00")
    assert data["summary"]["purchases_value"] == "30.00" and adds_up(data)


async def test_without_a_complete_cycle(get, write, close):
    """Case 25: no count, the first one, and a month without a cycle."""
    await write(("Carne", "start", "1000.00", 0), ("Carne", "buy", "50.00", 0), ("Detergente", "buy", "9.00", 0), ("Carne", "waste", "-4.00", 0))
    none = await get("/cmv")
    await close(1)
    await write(("Carne", "buy", "70.00", 3), ("Detergente", "buy", "9.00", 3), ("Carne", "waste", "-5.00", 4))
    first = await get("/cmv")
    empty = await get("/cmv", period="month", month="2020-01")

    assert none["summary"] == {"cmv": None, "stock_value": None, "purchases_value": "50.00", "losses_value": "4.00"}
    assert first["summary"] == {"cmv": None, "stock_value": "1046.00", "purchases_value": "70.00", "losses_value": "5.00"}
    assert empty["summary"] == {"cmv": None, "stock_value": None, "purchases_value": None, "losses_value": None}
    assert (none["stock"], [row["group"]["name"] for row in first["stock"]["groups"]][0], empty["losses"]) == (None, "Carnes", None)
    for data in (none, first, empty):
        assert [data[block] for block in ("path", "groups", "sales", "results")] == [None] * 4


async def test_the_open_cycle(get, two_cycles, write):
    """Case 25: since the last complete count, whatever the cycles before it."""
    await two_cycles()
    await write(("Carne", "buy", "33.00", 18), ("Carne", "waste", "-3.00", 18))

    data = await get("/cmv", period="open")

    assert data["summary"] == {"cmv": None, "stock_value": "2540.00", "purchases_value": "33.00", "losses_value": "3.00"}


# --- the sales ------------------------------------------------------------------------------------


@pytest.fixture
def sold(client, as_admin, db_session, make_posting, monkeypatch, items, two_cycles):
    """The two cycles with their days of sales confirmed and the postings given: (first, last, options)."""

    async def factory(*postings) -> list[dict]:
        switch_sales(monkeypatch, True)
        counts = await two_cycles()
        for count, n in zip(counts, (1, 8, 15), strict=True):
            await confirm_sales_day(client, as_admin, count, n)
        for first, last, options in postings:
            lines = {items["Carne"]: ("1000", "60.00"), items["Molho"]: ("500", "40.00")}
            await sales_on(db_session, make_posting, first, last, **({"lines": lines} | options))
        return counts

    return factory


async def test_with_the_sales_whole(get, sold, monkeypatch):
    """Case 18: the same answer with the switch off, but for what comes from the sales."""
    await sold((2, 8, {}), (9, 15, {}))

    data = await get("/cmv", period="last_3_cycles")
    switch_sales(monkeypatch, False)
    off = await get("/cmv", period="last_3_cycles")

    assert (data["sales"]["status"], data["sales"]["cycles_with_revenue"], data["sales"]["cycles_with_quantities"]) == ("complete", 2, 2)
    assert (data["path"]["sales"], data["path"]["unexplained"]) == ("120.00", "280.00")
    total = data["results"]["total"]
    assert (total["cmv_percent"], total["forecast_percent"], total["above_forecast_percent"]) == ("28.5", "10.0", "64.9")
    assert data["results"]["chart_unit"] == "percent"
    assert adds_up(data)
    for block in ("summary", "stock", "losses", "groups"):
        assert off[block] == data[block]
    assert off["path"] == data["path"] | {"sales": None, "unexplained": "400.00"}
    assert [cycle["cmv"] for cycle in off["results"]["cycles"]] == [cycle["cmv"] for cycle in data["results"]["cycles"]]


async def test_days_missing_in_one_cycle(get, sold):
    """Case 19: the other cycle keeps its percent, and the path has no sales."""
    await sold((2, 4, {}), (9, 15, {}))

    data = await get("/cmv", period="last_3_cycles")

    sales = data["sales"]
    assert (sales["status"], sales["reasons"], sales["missing_days_count"]) == ("incomplete", ["missing_days"], 4)
    assert sales["missing_days"] == [{"start": day(5).isoformat(), "end": day(8).isoformat()}]
    assert (sales["cycles_with_revenue"], data["path"]["sales"], data["path"]["unexplained"]) == (1, None, "400.00")
    assert [cycle["cmv_percent"] for cycle in data["results"]["cycles"]] == [None, "23.0"]
    assert data["results"]["cycles"][0]["sales"]["reasons"] == ["missing_days"]
    assert (data["results"]["total"]["cmv_percent"], data["results"]["total"]["cmv"]) == ("23.0", "570.00")


async def test_a_posting_across_a_count(get, sold):
    """Case 20: once in the period, though it breaks both cycles."""
    await sold((2, 6, {}), (7, 10, {}), (11, 15, {}))

    sales = (await get("/cmv", period="last_3_cycles"))["sales"]

    [crossing] = sales["crossing_postings"]
    assert (sales["status"], crossing["period_start"], crossing["period_end"]) == ("incomplete", day(7).isoformat(), day(10).isoformat())


async def test_no_posting_ever(get, sold):
    """Case 21: the form without sales, with no reason in the cycles either."""
    await sold()

    data = await get("/cmv", period="last_3_cycles")

    assert (data["sales"]["status"], data["sales"]["reasons"], data["sales"]["missing_days_count"]) == ("never_posted", [], 0)
    assert (data["path"]["sales"], data["results"]["chart_unit"], data["results"]["cycles"][0]["sales"]) == (None, "money", None)


# --- the previous period, who reads and the cost --------------------------------------------------


async def test_the_previous_cycle_in_the_chart(get, two_cycles):
    await two_cycles()

    results = (await get("/cmv"))["results"]

    assert [(cycle["previous"], cycle["cmv"]) for cycle in results["cycles"]] == [(True, "340.00"), (False, "230.00")]
    assert (results["total"]["cycles"], results["total"]["cmv"]) == (1, "230.00")


async def test_only_the_admin_of_the_company(client, as_stockist, as_cook, as_admin_b, two_cycles):
    """Case 28."""
    counts = await two_cycles()
    url = f"{DASHBOARD_URL}/cmv"

    assert [(await client.get(url, headers=headers)).status_code for headers in (as_stockist, as_cook)] == [403, 403]
    theirs = (await client.get(url, headers=as_admin_b)).json()["data"]
    assert (theirs["summary"]["purchases_value"], theirs["stock"]) == ("0.00", None)
    params = {"period": "custom", "first_count_id": counts[0]["id"], "last_count_id": counts[2]["id"]}
    assert (await client.get(url, params=params, headers=as_admin_b)).status_code == 404


async def test_the_queries_do_not_grow(client, as_admin, get, sold, write, close, monkeypatch):
    """Case 29: one and four cycles, the sales on. Nothing is locked."""

    async def cost(**params) -> list[str]:
        with recorded_statements() as statements:
            await get("/cmv", **params)
        return statements

    counts = await sold((2, 8, {}), (9, 15, {}))
    few = await cost(period="custom", first_count_id=counts[0]["id"], last_count_id=counts[1]["id"])
    for n in (18, 21):
        await write(("Carne", "count", "-10.00", n - 1))
        counts.append(await close(n))
        await confirm_sales_day(client, as_admin, counts[-1], n)

    many = await cost(period="custom", first_count_id=counts[0]["id"], last_count_id=counts[-1]["id"])

    assert len(many) == len(few)
    assert not [statement for statement in many if "FOR UPDATE" in statement.upper()]


@pytest.mark.parametrize("path", ["/cmv", "/items"])
async def test_a_count_reversed_during_the_request(client, as_admin, db_session, company_a, two_cycles, monkeypatch, path):
    """Between the reading of the periods and the one of the cycles, the last count loses its measurements: the answer
    is the one of a request made after it, never an error."""
    counts = await two_cycles()
    read, calls = cmv_service.get_cmv_reading, []

    async def reversed_meanwhile(session, ctx, **asked):
        calls.append(asked)
        if len(calls) == 1:
            await repository.clear_measured_by(session, company_id=company_a.id, execution_id=uuid.UUID(counts[2]["id"]))
        return await read(session, ctx, **asked)

    monkeypatch.setattr(cmv_service, "get_cmv_reading", reversed_meanwhile)

    during = await client.get(f"{DASHBOARD_URL}{path}", headers=as_admin)
    after = await client.get(f"{DASHBOARD_URL}{path}", headers=as_admin)

    assert (during.status_code, len(calls)) == (200, 3)  # read again, and once more by the second request
    assert during.json() == after.json()


async def test_an_unknown_count(client, as_admin):
    params = {"period": "custom", "first_count_id": str(uuid.uuid4()), "last_count_id": str(uuid.uuid4())}

    assert (await client.get(f"{DASHBOARD_URL}/cmv", params=params, headers=as_admin)).status_code == 404
