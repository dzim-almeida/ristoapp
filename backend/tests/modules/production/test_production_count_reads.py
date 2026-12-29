"""What the stock count reads of the orders (Production 20 · case 14; the alerts of validity left in Production 22)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import update

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.production import public
from src.modules.production.database.model import ProductionOrder
from tests.modules.production.conftest import ORDERS_URL

pytestmark = pytest.mark.anyio


def ago(**delta) -> datetime:
    return datetime.now(UTC) - timedelta(**delta)


async def _when(session, order: dict, **columns) -> None:
    await session.execute(update(ProductionOrder).where(ProductionOrder.id == uuid.UUID(order["id"])).values(**columns))


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def other(admin_b, company_b) -> SecurityContext:
    return SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")


async def test_the_estimates(db_session, client, as_admin, ctx, other, kitchen, open_order):
    """Case 14: by the recipe, completed inside the window, start exclusive and end inclusive."""
    orders = [await open_order(kitchen["molho"], quantity) for quantity in ("3", "6", "15")]
    for order in orders:
        await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "1"}, headers=as_admin)
    cancelled = await open_order(kitchen["molho"], "30")
    await client.post(f"{ORDERS_URL}/{cancelled['id']}/cancellation", json={"kind": "unused", "justification": "Mudança no cardápio do dia"}, headers=as_admin)
    start, end = ago(days=2), ago(days=1)
    await _when(db_session, orders[0], closed_at=start)
    await _when(db_session, orders[1], closed_at=end)
    await _when(db_session, cancelled, closed_at=end)
    windows = {
        kitchen["tomate"].id: public.EstimateWindow(start, end),
        kitchen["cebola"].id: public.EstimateWindow(None, datetime.now(UTC)),
        kitchen["ovo"].id: public.EstimateWindow(None, end),
    }

    estimates = await public.get_item_estimates(db_session, ctx, windows)

    assert estimates == {kitchen["tomate"].id: Decimal(18000), kitchen["cebola"].id: Decimal(600 + 1200 + 3000), kitchen["ovo"].id: Decimal(0)}
    unbounded = await public.get_item_estimates(db_session, ctx, {kitchen["tomate"].id: public.EstimateWindow(None, datetime.now(UTC))})
    assert unbounded == {kitchen["tomate"].id: Decimal(9000 + 18000 + 45000)}
    assert await public.get_item_estimates(db_session, other, windows) == {item_id: Decimal(0) for item_id in windows}


async def test_the_orders_of_a_cut(db_session, client, as_admin, ctx, other, kitchen, open_order):
    """Case 14 (count decisions 113 and 119)."""
    measured, cut = ago(hours=5), ago(hours=1)
    before = await open_order(kitchen["massa"], "1")
    during = await open_order(kitchen["massa"], "1")
    still_open = await open_order(kitchen["massa"], "1")
    after = await open_order(kitchen["massa"], "1")
    late = await open_order(kitchen["massa"], "1")
    for order in (before, during, after):
        await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "1"}, headers=as_admin)
    for order in (before, during, still_open, after):
        await _when(db_session, order, created_at=ago(hours=10))
    await _when(db_session, before, closed_at=ago(hours=6))
    await _when(db_session, during, closed_at=ago(hours=3))
    await _when(db_session, after, closed_at=ago(minutes=10))
    await _when(db_session, late, created_at=ago(minutes=30))

    found = await public.get_count_orders(db_session, ctx, measuring_from=measured, cut_at=cut)

    assert [order.code for order in found.open_at_cut] == [still_open["code"], after["code"]] or [
        order.code for order in found.open_at_cut
    ] == [after["code"], still_open["code"]]
    assert [order.code for order in found.completed_while_measuring] == [during["code"]]
    assert found.completed_while_measuring[0].recipe_name == "Massa Fresca"
    empty = await public.get_count_orders(db_session, other, measuring_from=measured, cut_at=cut)
    assert (empty.open_at_cut, empty.completed_while_measuring) == ([], [])


async def test_the_orders_cancelled_with_a_loss(db_session, client, as_admin, ctx, other, kitchen, open_order):
    lost = await open_order(kitchen["massa"], "1")
    unused = await open_order(kitchen["massa"], "1")
    await client.post(f"{ORDERS_URL}/{lost['id']}/cancellation", json={"kind": "loss", "category": "dropped", "justification": "Caiu no chão da cozinha"}, headers=as_admin)
    await client.post(f"{ORDERS_URL}/{unused['id']}/cancellation", json={"kind": "unused", "justification": "Mudança no cardápio do dia"}, headers=as_admin)

    found = await public.get_cancelled_loss_orders(db_session, ctx, start=None, end=datetime.now(UTC))

    assert [order.code for order in found] == [lost["code"]]
    assert await public.get_cancelled_loss_orders(db_session, ctx, start=ago(days=1), end=ago(hours=1)) == []
    assert await public.get_cancelled_loss_orders(db_session, other, start=None, end=datetime.now(UTC)) == []
