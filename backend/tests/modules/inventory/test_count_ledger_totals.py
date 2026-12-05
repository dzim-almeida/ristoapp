"""Totals of the ledger for the count report and the CMV (Stock-Count 18 §10, cases 01 to 03)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory import public
from tests.modules.recipes.conftest import ctx, security_ctx  # noqa: F401

pytestmark = pytest.mark.anyio

DAY = datetime(2026, 11, 2, 12, tzinfo=UTC)


def totals(rows) -> dict[tuple[str, bool], tuple[Decimal, Decimal]]:
    return {(row.movement_type.value, row.reversal): (row.quantity, row.value) for row in rows}


async def test_by_entry_with_reversals(db_session, ctx, make_item, add_movement):
    """Case 01: a reversal keeps the type of its original."""
    item = await make_item()
    first = await add_movement(item, quantity="10000", total_value=Decimal("200.00"), effective_at=DAY)
    purchase = await add_movement(item, movement_type="purchase", quantity="2000", total_value=Decimal("40.00"), effective_at=DAY)
    await add_movement(item, movement_type="reversal", reversal_of_id=purchase.id, quantity="-2000", total_value=Decimal("-40.00"), reason="Errada", effective_at=DAY)  # fmt: skip
    await add_movement(item, movement_type="waste", quantity="-3000", total_value=Decimal("-60.00"), reason="Caiu", effective_at=DAY)  # fmt: skip
    last = await add_movement(item, movement_type="waste", quantity="-1000", total_value=Decimal("-20.00"), reason="Caiu", effective_at=DAY)  # fmt: skip

    result = await public.get_item_ledger_totals(
        db_session, ctx, {item.id: public.EntryWindow(after=first.entry_number, until=last.entry_number - 1)}
    )

    assert totals(result[item.id]) == {
        ("purchase", False): (Decimal(2000), Decimal("40.00")),
        ("purchase", True): (Decimal(-2000), Decimal("-40.00")),
        ("waste", False): (Decimal(-3000), Decimal("-60.00")),
    }


async def test_by_date_of_the_fact(db_session, ctx, make_item, add_movement):
    """Case 02: (start, end]."""
    item = await make_item()
    await add_movement(item, quantity="10000", total_value=Decimal("200.00"), effective_at=DAY - timedelta(days=1))
    await add_movement(item, movement_type="waste", quantity="-500", total_value=Decimal("-10.00"), reason="Caiu", effective_at=DAY)
    await add_movement(item, movement_type="waste", quantity="-100", total_value=Decimal("-2.00"), reason="Caiu", effective_at=DAY + timedelta(days=1))  # fmt: skip

    rows = await public.get_period_ledger_totals(db_session, ctx, start=DAY - timedelta(days=1), end=DAY)
    open_start = await public.get_period_ledger_totals(db_session, ctx, start=None, end=DAY)

    assert totals(row for row in rows if row.item_id == item.id) == {("waste", False): (Decimal(-500), Decimal("-10.00"))}
    assert totals(row for row in open_start if row.item_id == item.id) == {
        ("initial_balance", False): (Decimal(10000), Decimal("200.00")),
        ("waste", False): (Decimal(-500), Decimal("-10.00")),
    }


async def test_another_company(db_session, ctx, make_item, make_category, add_movement, company_b):
    """Case 03."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    line = await add_movement(other, quantity="1000", total_value=Decimal("10.00"), effective_at=DAY)

    by_entry = await public.get_item_ledger_totals(db_session, ctx, {other.id: public.EntryWindow(after=0, until=line.entry_number)})
    by_date = await public.get_period_ledger_totals(db_session, ctx, start=None, end=DAY)

    assert by_entry == {}
    assert [row for row in by_date if row.item_id == other.id] == []
