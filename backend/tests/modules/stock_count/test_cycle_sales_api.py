"""The sales next to the CMV of the closed cycles (Stock-Count 60 §10, cases 05 to 27; sales decisions 206
to 227). Two closings on days 1 and 8 of the world (`cycle_world.py`) leave a CMV of R$ 300; the last day of
sales of each is the one the system suggests, unless the case says another.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import update

from src.modules.sales.database.model import SaleClosedDay
from src.modules.stock_count import public
from src.modules.stock_count.database.model import StockCountExecution
from src.modules.stock_count.services import cmv, report
from src.modules.stock_count.services.executions import reading
from tests.item_replacement import recorded_statements, replace
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.sales.conftest import SALES_URL, make_posting  # noqa: F401
from tests.modules.stock_count.conftest import error
from tests.modules.stock_count.cycle_world import (
    CMV_URL,
    at,
    close_at,
    cmv_of,
    confirm_sales_day,
    day,
    late_at_book,
    move_cut,
    put,
    sales_on,
    switch_sales,
)
from tests.modules.stock_count.test_item_replacement_cmv import _close, _new
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL

pytestmark = pytest.mark.anyio

COST = "0.04"  # R$ per gram


@pytest.fixture(autouse=True)
def reading_on(monkeypatch):
    for module in (cmv, report, reading):
        monkeypatch.setattr(module, "SALES_COMPARISON_ENABLED", True)


@pytest.fixture
async def beef(make_item):
    return await make_item(name="Carne")


@pytest.fixture
async def salt(make_item):
    """An item without lines: with it a count of one item is a partial count, not a closing."""
    return await make_item(name="Sal")


@pytest.fixture
def items(beef, salt):
    return {"Carne": beef, "Sal": salt}


async def ledger(add_movement, beef, *spent: tuple[int, str]) -> None:
    """R$ 2.000 before the first closing; each (day, value) leaves by the count of that day."""
    await put(add_movement, beef, "initial_balance", "2000.00", 0, cost=COST)
    for n, value in spent:
        await put(add_movement, beef, "count_consumption", f"-{value}", n, 12, cost=COST)


class World:
    """Closings of the two items, with the hour of their measurements."""

    def __init__(self, client, headers, db_session, items):
        self.client, self.headers, self.db_session, self.items = client, headers, db_session, items

    async def close(self, n: int, *, cut: int = 22, confirm: bool = True) -> dict:
        """A closing on day n, measured one hour before `cut`, with the suggested day confirmed."""
        closing = await close_at(self.client, self.headers, self.db_session, self.items, None)
        await move_cut(self.db_session, closing, n, cut)
        if confirm:
            await confirm_sales_day(self.client, self.headers, closing)
        return closing

    async def cycle(self, closing: dict) -> dict:
        response = await self.client.get(f"{CMV_URL}/cycles/{closing['id']}", headers=self.headers)
        assert response.status_code == 200, response.text
        return response.json()["data"]


@pytest.fixture
def world(client, as_admin, db_session, items):
    return World(client, as_admin, db_session, items)


@pytest.fixture
async def two(world, add_movement, beef):
    """Closings of days 1 and 8, both counted at 21 h: CMV R$ 300, window 2 to 8."""
    await ledger(add_movement, beef, (8, "300.00"))
    first = await world.close(1)
    return first, await world.close(8)


@pytest.fixture
def sell(db_session, make_posting):
    async def factory(first: int, last: int, revenue: str | None = "1000.00", **kwargs):
        return await sales_on(db_session, make_posting, first, last, revenue, **kwargs)

    return factory


def money(value) -> Decimal:
    return Decimal(value)


def composed(composition: dict) -> Decimal:
    plus = ("unexplained", "sales", "production", "adjustments", "losses", "others")
    return sum(money(composition[name] or 0) for name in plus) - money(composition["surpluses"])


def codes(refs: list[dict]) -> list[str]:
    return [ref["code"] for ref in refs]


def figures(cycle: dict) -> tuple:
    return cycle["cmv_percent"], cycle["revenue"], cycle["sales"]["reasons"]


# --- the eight scenarios of the agreement (§1.3) --------------------------------------------------


async def test_counted_and_finalized_at_night(world, two, sell):
    """Case 05."""
    await sell(2, 8)

    data = await world.cycle(two[1])

    assert figures(data) == ("30.00", "1000.00", [])
    assert (data["sales"]["start"], data["sales"]["end"]) == (day(2).isoformat(), day(8).isoformat())
    assert data["sales"]["covered_percent"] == "100.0"


async def test_counted_before_opening(world, add_movement, beef, sell):
    """Case 06: the last day of sales is the day before."""
    await ledger(add_movement, beef, (7, "300.00"))
    await world.close(1, cut=9)
    final = await world.close(8, cut=9)
    await sell(1, 7)

    data = await world.cycle(final)

    assert figures(data) == ("30.00", "1000.00", [])
    assert (data["sales"]["start"], data["sales"]["end"]) == (day(1).isoformat(), day(7).isoformat())


async def test_counted_before_opening_with_daily_postings(world, add_movement, beef, sell):
    """Case 07: the sales of the day of the count stay out."""
    await ledger(add_movement, beef, (7, "300.00"))
    await world.close(1, cut=9)
    final = await world.close(8, cut=9)
    for n in range(1, 8):
        await sell(n, n, "400.00")
    await sell(8, 8, "1100.00")

    assert figures(await world.cycle(final)) == ("10.71", "2800.00", [])


async def test_finalized_the_next_morning(world, db_session, add_movement, beef, sell):
    """Case 08: counted at 22 h, finalized at 10 h of the next day."""
    await ledger(add_movement, beef, (8, "300.00"))
    closings = []
    for n in (1, 8):
        closing = await world.close(n, cut=23, confirm=False)
        await db_session.execute(
            update(StockCountExecution)
            .where(StockCountExecution.id == closing["id"])
            .values(cut_at=at(n + 1, 10), submitted_at=at(n + 1, 10))
        )
        await confirm_sales_day(world.client, world.headers, closing)
        closings.append(closing)
    for n in range(1, 9):
        await sell(n, n, "500.00")
    await sell(9, 9, "1200.00")

    data = await world.cycle(closings[1])

    assert figures(data) == ("8.57", "3500.00", [])
    assert (data["sales"]["start"], data["sales"]["end"]) == (day(2).isoformat(), day(8).isoformat())


async def test_a_closed_day(client, as_admin, world, two, sell):
    """Case 09: missing until the admin marks it."""
    await sell(2, 4, "500.00")
    await sell(6, 8, "500.00")

    before = await world.cycle(two[1])
    marked = await client.post(
        f"{SALES_URL}/closed-days", json={"start": day(5).isoformat(), "end": day(5).isoformat()}, headers=as_admin
    )
    assert marked.status_code == 201, marked.text
    after = await world.cycle(two[1])

    assert figures(before) == (None, None, ["missing_days"])
    assert before["sales"]["missing_days"] == [{"start": day(5).isoformat(), "end": day(5).isoformat()}]
    assert figures(after) == ("30.00", "1000.00", [])


async def test_a_posting_without_value(world, two, beef, sell):
    """Case 10: no percent, but the expected consumption still counts."""
    await sell(2, 7)
    blank = await sell(8, 8, None, lines={beef: ("1000", "40.00")})

    data = await world.cycle(two[1])

    assert figures(data) == (None, None, ["missing_value"])
    assert codes(data["sales"]["postings_without_value"]) == [blank.code]
    assert data["composition"]["sales"] == "40.00"


async def test_the_same_week_twice(client, as_admin, world, two, sell):
    """Case 11 (decision 216)."""
    first = await sell(2, 8)
    second = await sell(2, 8)

    pending = await world.cycle(two[1])
    declared = await client.post(
        f"{SALES_URL}/postings/{first.id}/overlap-confirmation",
        json={"posting_ids": [str(second.id)]}, headers=as_admin,
    )  # fmt: skip
    assert declared.status_code == 200, declared.text
    both = await world.cycle(two[1])
    cancelled = await client.post(
        f"{SALES_URL}/postings/{second.id}/reversal", json={"reason": "Lançada duas vezes"}, headers=as_admin
    )
    assert cancelled.status_code == 200, cancelled.text
    one = await world.cycle(two[1])

    assert figures(pending) == (None, None, ["unconfirmed_overlap"])
    [pair] = pending["sales"]["overlaps"]
    assert {pair["first"]["code"], pair["second"]["code"]} == {first.code, second.code}
    assert figures(both) == ("15.00", "2000.00", [])
    assert figures(one) == ("30.00", "1000.00", [])


async def test_an_item_whose_unit_changed_in_the_cycle(
    db_session, count_ctx, world, add_movement, beef, sell
):
    """Case 12: the expected of the old item and of the new one are one in R$."""
    await ledger(add_movement, beef, (8, "300.00"))
    await world.close(1)
    await sell(2, 4, lines={beef: ("1000", "40.00")})
    replaced = await replace(db_session, count_ctx, beef, "un", 1000, 5, handlers=[public.stock_count_replacement])
    new = await _new(db_session, replaced)
    final = await _close(world.client, world.headers, db_session, 8)  # measured in the unit of each item
    await confirm_sales_day(world.client, world.headers, final)
    await sell(5, 8, lines={new: ("5", "20.00")})

    data = await world.cycle(final)

    assert data["composition"]["sales"] == "60.00"
    assert composed(data["composition"]) == money(data["total"])


# --- the other cases ------------------------------------------------------------------------------


async def test_an_old_closing_gets_its_percent_when_the_days_are_confirmed(
    client, as_admin, world, add_movement, beef, sell
):
    """Case 13."""
    await ledger(add_movement, beef, (8, "300.00"))
    first = await world.close(1, confirm=False)
    final = await world.close(8, confirm=False)
    await sell(2, 8)

    before = await world.cycle(final)
    for closing in (first, final):
        await confirm_sales_day(client, as_admin, closing)
    after = await world.cycle(final)

    assert figures(before) == (None, None, ["sales_day_unconfirmed"])
    assert codes(before["sales"]["unconfirmed_closings"]) == [first["code"], final["code"]]
    assert (before["sales"]["start"], before["sales"]["end"]) == (None, None)
    assert figures(after) == ("30.00", "1000.00", [])


async def test_a_posting_that_crosses_the_closing(world, two, sell):
    """Case 14."""
    crossing = await sell(5, 10)
    await sell(2, 4)

    data = await world.cycle(two[1])

    assert "crossing_posting" in data["sales"]["reasons"]
    assert codes(data["sales"]["crossing_postings"]) == [crossing.code]
    assert data["composition"]["sales"] is None


async def test_two_closings_with_the_same_day_of_sales(world, add_movement, beef):
    """Case 15: counted at night, and again before opening the next morning."""
    await ledger(add_movement, beef, (2, "300.00"))
    await world.close(1)
    final = await world.close(2, cut=9)

    data = await world.cycle(final)

    assert figures(data) == (None, None, ["empty_window"])


async def test_a_cycle_of_closed_days_only(client, as_admin, world, two):
    """Case 16 (D2): reliable, and equal to zero."""
    marked = await client.post(
        f"{SALES_URL}/closed-days", json={"start": day(2).isoformat(), "end": day(8).isoformat()}, headers=as_admin
    )
    assert marked.status_code == 201, marked.text

    data = await world.cycle(two[1])

    assert figures(data) == (None, "0.00", ["no_revenue"])
    assert data["sales"]["covered_percent"] is None


@pytest.mark.parametrize("sold", ["40.00", "900.00"], ids=["part of it", "more than it left"])
async def test_the_composition_with_sales_adds_up(world, add_movement, beef, sell, sold):
    """Case 17 (decision 224)."""
    await ledger(add_movement, beef, (8, "300.00"))
    await put(add_movement, beef, "waste", "-100.00", 4, cost=COST)
    await put(add_movement, beef, "production_output", "80.00", 5, cost=COST)
    await world.close(1)
    final = await world.close(8)
    await sell(2, 8, lines={beef: ("1000", sold)})

    composition = (await world.cycle(final))["composition"]
    total = (await world.cycle(final))["total"]

    assert composition["sales"] == sold
    assert composed(composition) == money(total)
    assert money(composition["unexplained"]) == money("300.00") - money("80.00") - money(sold)
    assert (money(composition["unexplained"]) < 0) == (sold == "900.00")


async def test_what_is_not_raw_or_not_of_the_cmv_stays_out(
    world, add_movement, beef, make_item, make_item_group, sell, db_session
):
    """Case 18: a semi sold directly already leaves as production; an item out of the CMV is in no cycle."""
    await ledger(add_movement, beef, (8, "300.00"))
    semi = await make_item(name="Molho", kind="semi_prepared")
    outside_group = await make_item_group(name="Limpeza")
    outside_group.counts_in_cmv = False
    await db_session.flush()
    soap = await make_item(name="Sabão", group=outside_group)
    world.items |= {"Molho": semi}
    await world.close(1)
    final = await world.close(8)
    await sell(2, 8, lines={beef: ("1000", "40.00"), semi: ("500", "10.00"), soap: ("100", "3.00")})

    data = await world.cycle(final)

    assert data["composition"]["sales"] == "40.00"


async def test_ignored_products_lower_the_covered_part(world, two, sell):
    """Case 19 (decision 221)."""
    await sell(2, 8, covered="920.00")

    data = await world.cycle(two[1])

    assert figures(data) == ("30.00", "1000.00", [])
    assert data["sales"]["covered_percent"] == "92.0"


async def test_cancelling_a_posting_of_the_window(client, as_admin, world, two, beef, sell):
    """Case 20: the CMV in R$ does not move."""
    posting = await sell(2, 8, lines={beef: ("1000", "40.00")})
    before = await world.cycle(two[1])

    cancelled = await client.post(
        f"{SALES_URL}/postings/{posting.id}/reversal", json={"reason": "Arquivo errado"}, headers=as_admin
    )
    assert cancelled.status_code == 200, cancelled.text
    after = await world.cycle(two[1])

    assert after["sales"]["reasons"] == ["missing_days"]
    assert (after["total"], after["parts"]) == (before["total"], before["parts"])
    assert after["composition"]["sales"] is None


async def test_a_reversed_closing_keeps_its_day(
    client, as_admin, admin_password, db_session, world, two, items, sell
):
    """Case 21: the cycle leaves the closed ones and comes back with the late count, with the day of the closing."""
    await sell(2, 8)
    reversal = await client.post(
        f"{EXECUTIONS_URL}/{two[1]['id']}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Lançada errada"}, headers=admin_password["headers"],
    )  # fmt: skip
    assert reversal.status_code == 200, reversal.text
    assert (await cmv_of(client, as_admin, 0, 20))["cycles"] == []

    await late_at_book(client, as_admin, db_session, items, two[1], "Carne", "Sal")

    data = await world.cycle(two[1])
    assert data["sales"]["end"] == day(8).isoformat()
    assert data["sales"]["reasons"] == []


async def test_the_sales_queries_do_not_grow_with_the_cycles(client, as_admin, world, add_movement, beef, sell):
    """Case 22 (decision 226)."""
    await ledger(add_movement, beef, *[(n, "50.00") for n in (4, 7, 10, 13, 16)])
    closings = [await world.close(n) for n in (1, 4, 7, 10, 13, 16)]
    for n in range(2, 17):
        await sell(n, n, "100.00", lines={beef: ("100", "4.00")})

    with recorded_statements() as one:
        single = await world.cycle(closings[1])
    with recorded_statements() as five:
        period = await cmv_of(client, as_admin, 0, 20)

    def of_sales(statements):
        return [statement for statement in statements if "sale_" in statement]

    assert single["sales"]["reasons"] == [] and len(period["cycles"]) == 5
    assert [cycle["sales"]["reasons"] for cycle in period["cycles"]] == [[]] * 5
    assert len(of_sales(five)) == len(of_sales(one)) <= 4


async def test_the_period(client, as_admin, world, add_movement, beef, sell, db_session):
    """Case 23 (decision 222): only the reliable cycles, the same ones in every sum."""
    await ledger(add_movement, beef, (8, "300.00"), (15, "400.00"), (22, "500.00"))
    closings = [await world.close(n) for n in (1, 8, 15, 22)]
    for first, last, revenue in ((2, 8, "1000.00"), (9, 15, "2000.00"), (16, 22, "2500.00")):
        await sell(first, last, revenue)

    async def period() -> tuple:
        data = await cmv_of(client, as_admin, 0, 30)
        sales = data["sales"]
        return data["total"], sales["cycles_used"], sales["cmv"], sales["revenue"], sales["cmv_percent"]

    assert await period() == ("1200.00", 3, "1200.00", "5500.00", "21.82")

    async def forget(*numbers) -> None:
        for number in numbers:
            await db_session.execute(
                update(StockCountExecution)
                .where(StockCountExecution.id == closings[number]["id"])
                .values(last_sales_day=None)
            )

    await forget(3)
    assert await period() == ("1200.00", 2, "700.00", "3000.00", "23.33")
    await forget(0, 1, 2)
    assert await period() == ("1200.00", 0, None, None, None)


async def test_a_cycle_of_closed_days_enters_the_period(client, as_admin, world, add_movement, beef, sell):
    """Case 23, the cycle of closed days only: its CMV enters, with a revenue of zero."""
    await ledger(add_movement, beef, (8, "300.00"), (15, "400.00"))
    for n in (1, 8, 15):
        await world.close(n)
    await sell(2, 8)
    marked = await client.post(
        f"{SALES_URL}/closed-days", json={"start": day(9).isoformat(), "end": day(15).isoformat()}, headers=as_admin
    )
    assert marked.status_code == 201, marked.text

    sales = (await cmv_of(client, as_admin, 0, 20))["sales"]

    assert (sales["cycles_used"], sales["cmv"], sales["revenue"], sales["cmv_percent"]) == (
        2, "700.00", "1000.00", "70.00",
    )  # fmt: skip


async def test_the_list_the_cycle_and_the_report_agree(client, as_admin, world, two, sell):
    """Case 24."""
    await sell(2, 8, covered="900.00")

    [listed] = (await cmv_of(client, as_admin, 0, 20))["cycles"]
    single = await world.cycle(two[1])
    reported = await client.get(f"{EXECUTIONS_URL}/{two[1]['id']}/report", headers=as_admin)
    assert reported.status_code == 200, reported.text
    cycle = reported.json()["data"]["cycle"]

    for name in ("sales", "revenue", "cmv_percent", "composition"):
        assert listed[name] == single[name] == cycle[name], name


async def test_only_the_admin_reads(client, as_stockist, as_cook, two):
    """Case 25."""
    for headers in (as_stockist, as_cook):
        listed = await client.get(CMV_URL, params={"start": day(0).isoformat(), "end": day(20).isoformat()}, headers=headers)
        single = await client.get(f"{CMV_URL}/cycles/{two[1]['id']}", headers=headers)
        assert [(r.status_code, error(r)["code"]) for r in (listed, single)] == [(403, "FORBIDDEN_ROLE")] * 2


async def test_another_company_never_enters(
    client, as_admin, as_admin_b, company_b, admin_b, db_session, world, two, sell, make_posting
):
    """Case 26."""
    for n in (1, 2):
        await make_posting(
            company_b, created_by=admin_b[0].id, period_start=day(2), period_end=day(8),
            total_revenue=Decimal("9999.00"), covered_revenue=Decimal("9999.00"),
        )  # fmt: skip
    for n in range(2, 9):
        db_session.add(SaleClosedDay(company_id=company_b.id, created_by=admin_b[0].id, created_by_name="B", day=day(n)))
    await db_session.flush()

    data = await world.cycle(two[1])
    other = await client.get(f"{CMV_URL}/cycles/{two[1]['id']}", headers=as_admin_b)

    assert data["sales"]["reasons"] == ["missing_days"]
    assert data["sales"]["missing_days"] == [{"start": day(2).isoformat(), "end": day(8).isoformat()}]
    assert (other.status_code, error(other)["code"]) == (404, "CYCLE_NOT_FOUND")


async def test_with_the_reading_off(client, as_admin, world, two, sell, monkeypatch):
    """Case 27: as before, with the new fields empty."""
    await sell(2, 8)
    with_sales = await world.cycle(two[1])
    for module in (cmv, report, reading):
        monkeypatch.setattr(module, "SALES_COMPARISON_ENABLED", False)

    data = await world.cycle(two[1])
    period = await cmv_of(client, as_admin, 0, 20)

    assert (data["sales"], data["revenue"], data["cmv_percent"], data["composition"]["sales"]) == (None, None, None, None)
    assert period["sales"] is None
    assert (data["total"], data["parts"]) == (with_sales["total"], with_sales["parts"])
    assert composed(data["composition"]) == money(data["total"])


async def test_as_it_goes_live(client, as_admin, world, two, sell, monkeypatch):
    """Stock-Count 62 · cases 36 and 37: with the constant as it is, the percent shows in the list, in the cycle and in
    the report; switched off, the CMV and its items are the same."""
    monkeypatch.undo()  # the constant, not the one `reading_on` fixes
    await sell(2, 8)

    async def read() -> tuple[dict, dict, dict]:
        [listed] = (await cmv_of(client, as_admin, 0, 20))["cycles"]
        reported = await client.get(f"{EXECUTIONS_URL}/{two[1]['id']}/report", headers=as_admin)
        return listed, await world.cycle(two[1]), reported.json()["data"]["cycle"]

    on = await read()
    switch_sales(monkeypatch, False)
    off = await read()

    assert [cycle["cmv_percent"] for cycle in on] == ["30.00"] * 3
    assert [(cycle["cmv_percent"], cycle["revenue"], cycle["sales"]) for cycle in off] == [(None, None, None)] * 3
    for before, after in zip(on, off, strict=True):
        assert (before["total"], before["parts"], before.get("items")) == (after["total"], after["parts"], after.get("items"))


# --- revenue to be confirmed (Stock-Count 68 §10; sales decision 239) ---------------------------


def pending() -> dict:
    """A file posting with one product without value that nobody confirmed."""
    return {
        "source": "file", "file_name": "v.csv", "file_size": 1, "file_hash": uuid.uuid4().hex * 2,
        "uploaded_at": datetime.now(UTC), "missing_value_products": 1,
    }  # fmt: skip


async def test_a_revenue_to_be_confirmed_hides_the_percent(world, two, sell):
    """Stock-Count 68 · case 01."""
    posting = await sell(2, 8, **pending())

    data = await world.cycle(two[1])

    assert figures(data) == (None, None, ["incomplete_value"])
    assert codes(data["sales"]["postings_incomplete_value"]) == [posting.code]
    assert data["sales"]["postings_without_value"] == []


async def test_confirming_the_revenue_brings_the_percent(client, as_admin, world, two, beef, sell):
    """Stock-Count 68 · case 02: the CMV in R$ does not move."""
    posting = await sell(2, 8, lines={beef: ("1000", "40.00")}, **pending())
    before = await world.cycle(two[1])

    confirmed = await client.post(f"{SALES_URL}/postings/{posting.id}/value-confirmation", headers=as_admin)
    assert confirmed.status_code == 200, confirmed.text
    after = await world.cycle(two[1])

    assert figures(after) == ("30.00", "1000.00", [])
    assert after["sales"]["postings_incomplete_value"] == []
    assert (after["total"], after["parts"]) == (before["total"], before["parts"])
    assert after["composition"] == before["composition"]


async def test_without_value_and_to_be_confirmed_together(world, two, sell):
    """Stock-Count 68 · case 03."""
    blank = await sell(2, 4, None)
    posting = await sell(5, 8, **pending())

    data = await world.cycle(two[1])

    assert figures(data) == (None, None, ["missing_value", "incomplete_value"])
    assert codes(data["sales"]["postings_without_value"]) == [blank.code]
    assert codes(data["sales"]["postings_incomplete_value"]) == [posting.code]


async def test_the_period_uses_only_the_reliable_cycle(client, as_admin, world, add_movement, beef, sell):
    """Stock-Count 68 · case 04."""
    await ledger(add_movement, beef, (8, "300.00"), (15, "400.00"))
    for n in (1, 8, 15):
        await world.close(n)
    await sell(2, 8)
    await sell(9, 15, "2000.00", **pending())

    sales = (await cmv_of(client, as_admin, 0, 20))["sales"]

    assert (sales["cycles_used"], sales["cmv"], sales["revenue"]) == (1, "300.00", "1000.00")


async def test_a_cancelled_posting_to_be_confirmed_leaves_the_days_missing(client, as_admin, world, two, sell):
    """Stock-Count 68 · case 05."""
    posting = await sell(2, 8, **pending())

    cancelled = await client.post(
        f"{SALES_URL}/postings/{posting.id}/reversal", json={"reason": "Arquivo errado"}, headers=as_admin
    )
    assert cancelled.status_code == 200, cancelled.text
    data = await world.cycle(two[1])

    assert data["sales"]["reasons"] == ["missing_days"]
    assert data["sales"]["postings_incomplete_value"] == []


async def test_a_pending_posting_of_another_company_never_enters(
    world, two, sell, make_posting, company_b, admin_b
):
    """Stock-Count 68 · case 06."""
    await sell(2, 8)
    await make_posting(
        company_b, created_by=admin_b[0].id, period_start=day(2), period_end=day(8),
        total_revenue=Decimal("10.00"), covered_revenue=Decimal("10.00"), **pending(),
    )  # fmt: skip

    data = await world.cycle(two[1])

    assert figures(data) == ("30.00", "1000.00", [])
    assert data["sales"]["postings_incomplete_value"] == []


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_only_the_admin_sees_the_reason(client, headers_of, two, sell, role):
    """Stock-Count 68 · case 07."""
    await sell(2, 8, **pending())

    response = await client.get(f"{CMV_URL}/cycles/{two[1]['id']}", headers=headers_of[role])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_with_the_reading_off_a_pending_posting_says_nothing(world, two, sell, monkeypatch):
    """Stock-Count 68 · case 08."""
    await sell(2, 8, **pending())
    for module in (cmv, report, reading):
        monkeypatch.setattr(module, "SALES_COMPARISON_ENABLED", False)

    data = await world.cycle(two[1])

    assert (data["sales"], data["revenue"], data["cmv_percent"]) == (None, None, None)
