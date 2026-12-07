"""The public contract of the stock count for the dashboard (Stock-Count 33 §10, cases 01 to 16).

The ledger is written by hand and the closings are real (see `cycle_world.py`); the contract is called
directly with a SecurityContext, and its answers are compared with the ones of the routes.
"""

import uuid
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select, update

from src.core.errors import AppError
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockMovement
from src.modules.stock_count import public
from src.modules.stock_count.database.model import StockCountExecution
from src.modules.stock_count.schemas.cmv import CycleEndOut
from src.modules.stock_count.schemas.common import CodeRefOut
from src.modules.stock_count.services import cmv
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL
from tests.modules.stock_count.cycle_world import close_at, cmv_of, day, late_at_book, put
from tests.modules.stock_count.test_cmv_cycles_api import (  # noqa: F401
    beef,
    beef_ledger,
    both,
    cheese,
    cheese_ledger,
    planned,
    reverse_line,
    salt,
)
from tests.modules.stock_count.test_reversal_api import reverse
from tests.modules.stock_count.test_write_off_api import EXECUTIONS_URL

pytestmark = pytest.mark.anyio

ZONE = ZoneInfo("America/Sao_Paulo")


def as_json(summary: "public.CycleSummary") -> dict:
    return summary.cycle.model_dump(mode="json")


async def cycles_world(client, as_admin, db_session, add_movement, beef, cheese, salt) -> dict:
    """Closings on days 1, 8, 15 and 22 (the beef of the planning §12.1), the third one the newest cut."""
    await beef_ledger(add_movement, beef)
    items = {"Carne": beef, "Queijo": cheese, "Sal": salt}
    closings = [await close_at(client, as_admin, db_session, items, n) for n in (1, 8, 15, 22)]
    return {"items": items, "closings": closings}


# --- get_recent_cycles ------------------------------------------------------------------------


async def test_the_newest_cycles_come_first(client, as_admin, db_session, add_movement, count_ctx, beef, cheese, salt):
    """Case 01."""
    world = await cycles_world(client, as_admin, db_session, add_movement, beef, cheese, salt)

    recent = await public.get_recent_cycles(db_session, count_ctx, limit=2)

    ends = [summary.cycle.end.execution.code for summary in recent]
    assert ends == [world["closings"][3]["code"], world["closings"][2]["code"]]
    assert recent[0].cycle.start.execution.code == world["closings"][2]["code"]


async def test_each_cycle_equals_the_one_of_the_route(client, as_admin, db_session, add_movement, count_ctx, beef, cheese, salt):
    """Case 02: field by field, revisions, partial counts, revenue and cmv_percent included."""
    await cycles_world(client, as_admin, db_session, add_movement, beef, cheese, salt)
    routed = (await cmv_of(client, as_admin, 1, 22))["cycles"]

    recent = await public.get_recent_cycles(db_session, count_ctx, limit=10)

    assert [as_json(summary) for summary in reversed(recent)] == routed
    assert len(recent) == 3


async def test_an_incomplete_closing_takes_its_two_cycles_out(client, as_admin, db_session, add_movement, count_ctx, beef, cheese, salt):
    """Case 03: closings A, B ok, C without the cheese, D and E ok. The returned cycles are not neighbours."""
    await beef_ledger(add_movement, beef)
    await cheese_ledger(add_movement, cheese)
    items = {"Carne": beef, "Queijo": cheese, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8)
    await close_at(client, as_admin, db_session, items, 15, exclude=("Queijo",))
    await close_at(client, as_admin, db_session, items, 22)
    fifth = await close_at(client, as_admin, db_session, items, 29)

    recent = await public.get_recent_cycles(db_session, count_ctx, limit=10)

    assert [(s.cycle.start.execution.code, s.cycle.end.execution.code) for s in recent][0][1] == fifth["code"]
    assert len(recent) == 2
    assert recent[0].cycle.start.execution.id != recent[1].cycle.end.execution.id
    assert recent[1].cycle.end.execution.code == second["code"]


async def purchase_world(client, as_admin, db_session, add_movement, make_item) -> dict:
    """A purchase of R$ 100.00 on day 3 and an initial balance of R$ 50.00 on day 4, in the cycle of day 1 to 8."""
    supply, salt_ = await make_item(name="Insumo"), await make_item(name="Sal")
    await put(add_movement, supply, "purchase", "100.00", 3, cost="0.1")
    await put(add_movement, supply, "initial_balance", "50.00", 4, cost="0.0005")
    return {"Insumo": supply, "Sal": salt_}


async def test_purchases_and_initial_balances_are_split(client, as_admin, db_session, add_movement, count_ctx, make_item):
    """Case 04: purchases_value + initial_balances_value == entries_value."""
    items = await purchase_world(client, as_admin, db_session, add_movement, make_item)
    await close_at(client, as_admin, db_session, items, 1)
    await close_at(client, as_admin, db_session, items, 8)

    [summary] = await public.get_recent_cycles(db_session, count_ctx, limit=5)

    assert (summary.purchases_value, summary.initial_balances_value) == (Decimal("100.00"), Decimal("50.00"))
    assert summary.purchases_value + summary.initial_balances_value == summary.cycle.entries_value == Decimal("150.00")


async def test_a_purchase_reversed_inside_the_cycle_counts_nothing(
    client, as_admin, admin_password, db_session, add_movement, count_ctx, make_item  # noqa: F811
):
    """Case 05: the reversal carries the type of the purchase and takes it back."""
    items = await purchase_world(client, as_admin, db_session, add_movement, make_item)
    purchase = (
        await db_session.scalars(select(StockMovement).where(StockMovement.item_id == items["Insumo"].id, StockMovement.movement_type == "purchase"))
    ).one()
    response = await reverse_line(client, admin_password["headers"], purchase, "Compra lançada por engano")
    assert response.status_code == 201, response.text
    await close_at(client, as_admin, db_session, items, 1)
    await close_at(client, as_admin, db_session, items, 8)

    [summary] = await public.get_recent_cycles(db_session, count_ctx, limit=5)

    assert summary.purchases_value == Decimal("0.00")
    assert summary.purchases_value + summary.initial_balances_value == summary.cycle.entries_value


async def test_a_purchase_reversed_after_the_closing_revises_the_cycle(
    client, as_admin, admin_password, db_session, add_movement, count_ctx, make_item  # noqa: F811
):
    """Case 06 (decision 148): the first cycle keeps its value and gets a `reversal` revision; the reversal,
    dated now, enters the purchases of the cycle where it fell."""
    items = await purchase_world(client, as_admin, db_session, add_movement, make_item)
    await close_at(client, as_admin, db_session, items, 1)
    await close_at(client, as_admin, db_session, items, 8)
    purchase = (
        await db_session.scalars(select(StockMovement).where(StockMovement.item_id == items["Insumo"].id, StockMovement.movement_type == "purchase"))
    ).one()
    response = await reverse_line(client, admin_password["headers"], purchase, "Compra lançada por engano")
    assert response.status_code == 201, response.text
    await close_at(client, as_admin, db_session, items, None)

    newest, first = await public.get_recent_cycles(db_session, count_ctx, limit=5)

    assert (first.purchases_value, [r.kind for r in first.cycle.revisions]) == (Decimal("100.00"), ["reversal"])
    assert newest.purchases_value == Decimal("-100.00")


async def test_fewer_than_two_closings_give_no_cycle(client, as_admin, db_session, add_movement, count_ctx, beef, salt):
    """Case 07."""
    assert await public.get_recent_cycles(db_session, count_ctx, limit=3) == []
    await beef_ledger(add_movement, beef)
    await close_at(client, as_admin, db_session, {"Carne": beef, "Sal": salt}, 1)

    assert await public.get_recent_cycles(db_session, count_ctx, limit=3) == []


@pytest.mark.parametrize("limit", [0, 51, -1])
async def test_the_limit_is_checked(db_session, count_ctx, limit):
    """Case 08, on both lists."""
    with pytest.raises(ValueError):
        await public.get_recent_cycles(db_session, count_ctx, limit=limit)
    with pytest.raises(ValueError):
        await public.get_closings(db_session, count_ctx, limit=limit)


# --- get_closings -----------------------------------------------------------------------------


async def test_the_closings_come_newest_first_and_a_tie_goes_to_the_higher_code(
    client, as_admin, db_session, add_movement, count_ctx, beef, salt
):
    """Case 09."""
    await beef_ledger(add_movement, beef)
    items = {"Carne": beef, "Sal": salt}
    first = await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8)
    third = await close_at(client, as_admin, db_session, items, 8)  # the same cut as the second

    closings = await public.get_closings(db_session, count_ctx, limit=10)

    assert [closing.code for closing in closings] == [third["code"], second["code"], first["code"]]
    assert closings[0].cut_at == closings[1].cut_at
    assert all(closing.reversed is False and closing.complete and closing.missing_items == 0 for closing in closings)


async def test_an_incomplete_closing_says_how_many_items_are_missing(client, as_admin, db_session, add_movement, count_ctx, beef, cheese, salt):
    """Case 10: two items without measurement; the late counts bring them to zero."""
    await beef_ledger(add_movement, beef)
    await cheese_ledger(add_movement, cheese)
    items = {"Carne": beef, "Queijo": cheese, "Sal": salt}
    closing = await close_at(client, as_admin, db_session, items, 1, exclude=("Queijo", "Carne"))

    [ref] = await public.get_closings(db_session, count_ctx, limit=5)

    assert (str(ref.execution_id), ref.complete, ref.missing_items) == (closing["id"], False, 2)
    await late_at_book(client, as_admin, db_session, items, closing, "Carne", "Queijo")

    [ref] = await public.get_closings(db_session, count_ctx, limit=5)

    assert (ref.complete, ref.missing_items) == (True, 0)


async def test_a_reversed_closing_is_marked(client, as_admin, admin_password, db_session, add_movement, count_ctx, beef, salt):  # noqa: F811
    """Case 11."""
    await beef_ledger(add_movement, beef)
    items = {"Carne": beef, "Sal": salt}
    await close_at(client, as_admin, db_session, items, 1)
    second = await close_at(client, as_admin, db_session, items, 8)
    response = await reverse(client, admin_password["headers"], second)
    assert response.status_code == 200, response.text

    newest, oldest = await public.get_closings(db_session, count_ctx, limit=5)

    assert (newest.code, newest.reversed, oldest.reversed) == (second["code"], True, False)


async def test_the_day_of_a_closing_turns_at_four_in_the_morning(client, as_admin, db_session, add_movement, count_ctx, beef, salt):
    """Case 12: 03:59 local is the day before; 04:00 is the day itself."""
    await beef_ledger(add_movement, beef)
    items = {"Carne": beef, "Sal": salt}
    for n, hour, minute in ((5, 3, 59), (7, 4, 0)):
        execution = await close_at(client, as_admin, db_session, items, None)
        cut = datetime.combine(day(n), time(hour, minute), tzinfo=ZONE)
        await db_session.execute(update(StockCountExecution).where(StockCountExecution.id == execution["id"]).values(cut_at=cut))
        await db_session.commit()

    later, earlier = await public.get_closings(db_session, count_ctx, limit=5)

    assert (earlier.day, later.day) == (day(4), day(7))


# --- the losses of a cycle (Inventory 45, case 15) -------------------------------------------


async def test_the_loss_totals_equal_the_losses_of_each_cycle(
    client, as_admin, admin_password, db_session, add_movement, count_ctx, beef, salt  # noqa: F811
):
    """Inventory 45 case 15: the same number as `parts.losses` of the CMV, with a reversal dated after a closing."""
    from src.modules.inventory.public import get_loss_totals

    await beef_ledger(add_movement, beef)
    waste = (
        await db_session.scalars(select(StockMovement).where(StockMovement.item_id == beef.id, StockMovement.movement_type == "waste").order_by(StockMovement.effective_at))
    ).first()
    items = {"Carne": beef, "Sal": salt}
    for n in (1, 8, 15):
        await close_at(client, as_admin, db_session, items, n)
    response = await reverse_line(client, admin_password["headers"], waste)
    assert response.status_code == 201, response.text
    await close_at(client, as_admin, db_session, items, None)  # the reversal falls in the newest cycle

    recent = await public.get_recent_cycles(db_session, count_ctx, limit=10)

    assert len(recent) == 3
    for summary in recent:
        cycle = summary.cycle
        losses = await get_loss_totals(db_session, count_ctx, after=cycle.start.cut_at, until=cycle.end.cut_at)
        assert losses.total_value == cycle.parts.losses
    assert [summary.cycle.parts.losses for summary in recent] == [Decimal("-200.00"), Decimal("160.00"), Decimal("200.00")]


# --- sales_window_of --------------------------------------------------------------------------


def cycle_end(moment: datetime) -> CycleEndOut:
    return CycleEndOut(execution=CodeRefOut(id=uuid.uuid4(), code="CT-0001"), cut_at=moment, day=cmv.operational_day(moment))


def local(year: int, month: int, day_: int, hour: int = 10) -> datetime:
    return datetime(year, month, day_, hour, tzinfo=ZONE).astimezone(UTC)


def test_the_sales_window_of_a_week():
    """Case 13: Monday 10:00 to the next Monday 10:00 is Tuesday to Monday."""
    window = public.sales_window_of(cycle_end(local(2026, 11, 30)), cycle_end(local(2026, 12, 7)))

    assert (window.start, window.end) == (date(2026, 12, 1), date(2026, 12, 7))


def test_the_sales_window_is_none_on_the_same_operational_day_or_beyond_the_limit():
    """Case 13: two closings on the same operational day; more than 366 days."""
    assert public.sales_window_of(cycle_end(local(2026, 12, 7, 9)), cycle_end(local(2026, 12, 7, 22))) is None
    assert public.sales_window_of(cycle_end(local(2025, 1, 6)), cycle_end(local(2026, 12, 7))) is None


async def test_the_revenue_reads_the_same_window(monkeypatch, db_session, count_ctx):
    """Case 13: with the switch on, `_revenue` asks the sales for the window of `sales_window_of`."""
    asked = []

    async def fake_sales(session, ctx, window):
        asked.append(window)
        return type("Period", (), {"revenue": Decimal("1000.00")})()

    monkeypatch.setattr(cmv, "SALES_COMPARISON_ENABLED", True)
    monkeypatch.setattr(cmv, "get_sales_period", fake_sales)
    start, end = local(2026, 11, 30), local(2026, 12, 7)
    info = lambda moment: cmv.ClosingInfo(uuid.uuid4(), "CT-0001", moment, True, None, None)  # noqa: E731
    cycle = cmv.Cycle(info(start), info(end))

    revenue, percent = await cmv._revenue(db_session, count_ctx, cycle)

    assert asked == [public.sales_window_of(cycle_end(start), cycle_end(end))]
    assert (revenue, percent) == (Decimal("1000.00"), Decimal("0.00"))


# --- pendings and report ----------------------------------------------------------------------


async def test_the_pendings_equal_the_overview(client, as_admin, db_session, count_ctx, admin_a, make_routine, make_execution):
    """Case 14."""
    await make_routine("Atrasada", starts_on=datetime.now(UTC).date() - timedelta(days=3))
    await make_execution(status="awaiting_validation", submitted_at=datetime.now(UTC))

    pendings = await public.get_count_pendings(db_session, count_ctx)

    overview = (await client.get(f"{STOCK_COUNT_URL}/overview", headers=as_admin)).json()["data"]
    assert (pendings.awaiting_validation, pendings.overdue) == (overview["awaiting_validation"], overview["overdue"])
    assert (pendings.awaiting_validation, pendings.overdue) == (1, 1)


async def test_the_report_equals_the_route_and_a_reversed_count_is_refused(
    client, as_admin, admin_password, db_session, count_ctx, planned  # noqa: F811
):
    """Case 15."""
    closing = planned["closings"][1]
    routed = (await client.get(f"{EXECUTIONS_URL}/{closing['id']}/report", headers=as_admin)).json()["data"]

    report = await public.get_count_report(db_session, count_ctx, uuid.UUID(closing["id"]))

    assert report.model_dump(mode="json") == routed
    response = await reverse(client, admin_password["headers"], planned["closings"][2])
    assert response.status_code == 200, response.text
    with pytest.raises(AppError) as refused:
        await public.get_count_report(db_session, count_ctx, uuid.UUID(planned["closings"][2]["id"]))
    assert refused.value.code == "COUNT_REVERSED"


# --- another company --------------------------------------------------------------------------


async def test_nothing_of_another_company_comes_in(client, as_admin, db_session, admin_b, company_b, planned, make_execution):
    """Case 16."""
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert await public.get_recent_cycles(db_session, other, limit=10) == []
    assert await public.get_closings(db_session, other, limit=10) == []
    pendings = await public.get_count_pendings(db_session, other)
    assert (pendings.awaiting_validation, pendings.overdue) == (0, 0)
    with pytest.raises(AppError) as refused:
        await public.get_count_report(db_session, other, uuid.UUID(planned["closings"][1]["id"]))
    assert refused.value.status_code == 404
