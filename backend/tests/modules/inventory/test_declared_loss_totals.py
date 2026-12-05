"""Declared losses of a period by cause, at the recorded cost (Inventory 39 §6.5)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import (
    LossCause,
    LossLine,
    LossRowFilters,
    StockOrigin,
    StockReference,
    declare_losses,
    get_declared_loss_totals,
    list_declared_loss_rows,
)
from tests.modules.inventory.test_declared_losses_api import URL, declared

pytestmark = pytest.mark.anyio

START = datetime.now(UTC) - timedelta(days=7)
END = datetime.now(UTC) - timedelta(days=1)


def inside(hours: int = 0) -> str:
    return (START + timedelta(days=2, hours=hours)).isoformat()


@pytest.fixture
async def tomato(make_item, with_cost):
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.008")  # R$ 8.00 / kg
    return item


@pytest.fixture
async def onion(make_item, with_cost):
    item = await make_item(name="Cebola")
    await with_cost(item, 10000, "0.004")  # R$ 4.00 / kg
    return item


async def totals(session, ctx, start=START, end=END):
    return await get_declared_loss_totals(session, ctx, start=start, end=end)


async def test_two_losses_of_a_cause_add_up(client, as_admin, db_session, count_ctx, tomato):
    """Inventory 39 · case 13."""
    await declared(client, as_admin, tomato, quantity="1", occurred_at=inside())
    await declared(client, as_admin, tomato, quantity="0.5", occurred_at=inside(1))

    result = await totals(db_session, count_ctx)

    assert (result.total_value, result.count, result.without_value_count) == (Decimal("12.00"), 2, 0)
    [cause] = result.by_cause
    assert (cause.cause, cause.value, cause.count, cause.without_value_count) == (LossCause.SPOILED, Decimal("12.00"), 2, 0)


async def test_causes_by_value_then_by_the_enum_order(client, as_admin, db_session, count_ctx, tomato, onion):
    """Inventory 39 · case 14."""
    await declared(client, as_admin, onion, quantity="1", cause="dropped", occurred_at=inside())  # 4.00
    await declared(client, as_admin, tomato, quantity="1", cause="other", occurred_at=inside())  # 8.00
    await declared(client, as_admin, onion, quantity="1", cause="spoiled", occurred_at=inside())  # 4.00

    result = await totals(db_session, count_ctx)

    order = list(LossCause)
    tied = sorted([LossCause.DROPPED, LossCause.SPOILED], key=order.index)
    assert [cause.cause for cause in result.by_cause] == [LossCause.OTHER, *tied]


async def test_cancelled_loss_is_left_out(client, as_admin, db_session, count_ctx, tomato):
    """Inventory 39 · case 15."""
    gone = await declared(client, as_admin, tomato, occurred_at=inside())
    assert (await client.delete(f"{URL}/{gone['id']}", headers=as_admin)).status_code == 204

    result = await totals(db_session, count_ctx)

    assert (result.total_value, result.count, result.by_cause) == (Decimal("0.00"), 0, [])


async def test_loss_without_cost_is_counted_apart(client, as_admin, db_session, count_ctx, tomato, make_item):
    """Inventory 39 · case 16."""
    await declared(client, as_admin, tomato, quantity="1", occurred_at=inside())
    await declared(client, as_admin, await make_item(name="Sem custo"), occurred_at=inside())

    result = await totals(db_session, count_ctx)

    assert (result.total_value, result.count, result.without_value_count) == (Decimal("8.00"), 2, 1)
    [cause] = result.by_cause
    assert (cause.value, cause.count, cause.without_value_count) == (Decimal("8.00"), 2, 1)


async def test_start_is_inclusive_and_end_exclusive(client, as_admin, db_session, count_ctx, tomato):
    """Inventory 39 · case 17."""
    await declared(client, as_admin, tomato, quantity="1", occurred_at=START.isoformat())
    await declared(client, as_admin, tomato, quantity="2", occurred_at=END.isoformat())

    result = await totals(db_session, count_ctx)

    assert (result.total_value, result.count) == (Decimal("8.00"), 1)


async def test_cause_without_loss_is_absent(client, as_admin, db_session, count_ctx, tomato):
    """Inventory 39 · case 18."""
    await declared(client, as_admin, tomato, cause="dropped", occurred_at=inside())

    result = await totals(db_session, count_ctx)

    assert [cause.cause for cause in result.by_cause] == [LossCause.DROPPED]


async def test_total_equals_the_rows_of_the_tab(client, as_admin, db_session, count_ctx, tomato, onion, make_item):
    """Inventory 39 · case 19 (decision 32)."""
    await declared(client, as_admin, tomato, quantity="0.333", occurred_at=inside())
    await declared(client, as_admin, onion, quantity="0.777", cause="dropped", occurred_at=inside(1))
    await declared(client, as_admin, await make_item(name="Sem custo"), occurred_at=inside(2))
    await declared(client, as_admin, tomato, quantity="1", occurred_at=(END + timedelta(hours=1)).isoformat())

    rows, _ = await list_declared_loss_rows(db_session, count_ctx, LossRowFilters(occurred_from=START, occurred_to=END))
    result = await totals(db_session, count_ctx)

    assert result.total_value == sum((row.estimated_value or Decimal(0) for row in rows), Decimal("0.00"))
    assert result.count == len(rows) == 3


async def test_another_company_is_left_out(client, as_admin_b, db_session, count_ctx, company_b, make_category, make_item, with_cost):
    """Inventory 39 · case 20."""
    category_b = await make_category(company_b, name="Secos")
    rice_b = await make_item(company_b, category_b, name="Arroz")
    await with_cost(rice_b, 1000, "0.01")
    await declared(client, as_admin_b, rice_b, occurred_at=inside())

    result = await totals(db_session, count_ctx)

    assert result.count == 0


async def test_empty_period_and_naive_dates(db_session, count_ctx):
    """Inventory 39 · case 21."""
    empty = await totals(db_session, count_ctx, start=END, end=START)

    assert (empty.total_value, empty.count, empty.without_value_count, empty.by_cause) == (Decimal("0.00"), 0, 0, [])
    with pytest.raises(ValueError):
        await totals(db_session, count_ctx, start=datetime(2026, 11, 1), end=END)


async def test_loss_of_a_cancelled_order_counts(db_session, count_ctx, tomato):
    """Inventory 39 · case 22."""
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-402")
    await declare_losses(
        db_session, count_ctx, reference, [LossLine(tomato.id, Decimal(500))],
        cause=LossCause.PREP_ERROR, occurred_at=START + timedelta(days=1), notes=None,
    )  # fmt: skip

    result = await totals(db_session, count_ctx)

    assert (result.total_value, [cause.cause for cause in result.by_cause]) == (Decimal("4.00"), [LossCause.PREP_ERROR])


async def test_the_role_is_the_caller_s(db_session, stockist_a, company_a, client, as_admin, tomato):
    """Inventory 39: the contract reads for any context; the dashboard is the one that is admin only."""
    await declared(client, as_admin, tomato, quantity="1", occurred_at=inside())
    ctx = SecurityContext(user_id=stockist_a[0].id, company_id=company_a.id, role=CompanyRole.STOCKIST, name="E")

    assert (await totals(db_session, ctx)).total_value == Decimal("8.00")
