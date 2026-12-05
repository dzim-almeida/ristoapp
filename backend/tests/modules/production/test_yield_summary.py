"""The yield of the completed orders of a period (Production 22 §10, cases 01 to 12)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, update

from src.modules.production import public as production
from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio

START = datetime(2026, 11, 20, 3, tzinfo=UTC)
END = START + timedelta(days=7)


@pytest.fixture
def order_with(db_session, client, as_admin, kitchen, open_order):
    """An order of the sauce: completed with the given variance and closed at `closed_at`, or left
    pending, or cancelled."""

    async def factory(variance: str | None = "0", *, closed_at: datetime | None = None, status: str = "completed") -> dict:
        order = await open_order(kitchen["molho"], "3")
        if status == "pending":
            return order
        if status == "cancelled":
            body = {"kind": "unused", "justification": "Ajuste de quantidade no planejamento"}
            response = await client.post(f"{ORDERS_URL}/{order['id']}/cancellation", json=body, headers=as_admin)
            values = {}
        else:
            response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "3"}, headers=as_admin)
            values = {"yield_variance_percent": Decimal(variance)}
        assert response.status_code == 200, response.text
        await db_session.execute(
            update(ProductionOrder)
            .where(ProductionOrder.id == uuid.UUID(order["id"]))
            .values(closed_at=closed_at or START + timedelta(days=1), **values)
        )
        return order

    return factory


async def summary(db_session, ctx, start=START, end=END):
    return await production.get_yield_summary(db_session, ctx, start=start, end=end)


def bands(result) -> tuple[int, ...]:
    return (result.total, result.low, result.slightly_below, result.below_planned, result.on_target)


async def test_three_completed_orders(db_session, ctx, order_with):
    """Case 01."""
    for variance in ("-30", "-10", "5"):
        await order_with(variance)

    assert bands(await summary(db_session, ctx)) == (3, 1, 1, 2, 1)


@pytest.mark.parametrize(("variance", "band"), [("-20.00", "slightly_below"), ("-20.01", "low"), ("0.00", "on_target"), ("0.01", "on_target")])
async def test_the_edges(db_session, ctx, order_with, variance, band):
    """Cases 02 and 03."""
    await order_with(variance)

    result = await summary(db_session, ctx)

    assert getattr(result, band) == 1 and result.total == 1


async def test_cancelled_and_pending_do_not_count(db_session, ctx, order_with):
    """Case 04."""
    await order_with(status="pending")
    await order_with(status="cancelled")

    assert bands(await summary(db_session, ctx)) == (0, 0, 0, 0, 0)


async def test_start_inclusive_end_exclusive(db_session, ctx, order_with):
    """Case 05."""
    await order_with("-30", closed_at=START)
    await order_with("-30", closed_at=END)

    assert (await summary(db_session, ctx)).total == 1


async def test_outside_the_period(db_session, ctx, order_with):
    """Case 06."""
    await order_with("-30", closed_at=START - timedelta(days=1))

    assert (await summary(db_session, ctx)).total == 0


async def test_the_invariants(db_session, ctx, order_with):
    """Case 07."""
    for variance in ("-50", "-20", "-19.99", "-0.01", "0", "3", "-21"):
        await order_with(variance)

    result = await summary(db_session, ctx)

    assert result.below_planned == result.low + result.slightly_below
    assert result.total == result.below_planned + result.on_target == 7


async def test_an_empty_period_and_naive_dates(db_session, ctx, order_with):
    """Case 08."""
    await order_with("-30")

    assert bands(await summary(db_session, ctx, start=END, end=START)) == (0, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        await summary(db_session, ctx, start=datetime(2026, 11, 20), end=END)


async def test_another_company(db_session, ctx, order_with, security_ctx, admin_b, company_b):
    """Case 09."""
    await order_with("-30")

    assert (await summary(db_session, security_ctx(admin_b[0], company_b))).total == 0


async def test_one_statement(db_session, db_engine, ctx, order_with):
    """Case 10."""
    for variance in ("-30", "-10", "5"):
        await order_with(variance)
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await summary(db_session, ctx)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert len(statements) == 1


async def test_a_period_without_orders(db_session, ctx):
    """Case 11."""
    assert bands(await summary(db_session, ctx)) == (0, 0, 0, 0, 0)


async def test_the_instant_decides(db_session, ctx, order_with):
    """Case 12: 03:00 and 05:00 local of the same calendar day; the caller picks the operational day."""
    three, five = datetime(2026, 11, 22, 6, tzinfo=UTC), datetime(2026, 11, 22, 8, tzinfo=UTC)
    await order_with("-30", closed_at=three)
    await order_with("-30", closed_at=five)

    assert (await summary(db_session, ctx, start=datetime(2026, 11, 22, 7, tzinfo=UTC), end=END)).total == 1
