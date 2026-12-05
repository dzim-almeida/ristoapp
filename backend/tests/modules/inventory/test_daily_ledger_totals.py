"""Totals of the ledger by operational day, for the period CMV (Stock-Count 23 §10, cases 01 to 03)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory import public
from tests.modules.recipes.conftest import ctx, security_ctx  # noqa: F401

pytestmark = pytest.mark.anyio

ZONE = "America/Sao_Paulo"  # UTC-3
DAY = datetime(2026, 11, 2, 15, tzinfo=UTC)  # 12:00 local


def totals(rows) -> dict[tuple[int, date, str], Decimal]:
    return {(row.segment, row.day, row.movement_type.value): row.value for row in rows}


async def read(session, ctx, *, start=None, end=DAY + timedelta(days=2), breaks=()):  # noqa: F811
    return await public.get_daily_ledger_totals(
        session, ctx, start=start, end=end, timezone=ZONE, day_start_hour=4, breaks=breaks
    )


async def test_by_operational_day(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 01: 02:00 local is still the day before; a reversal keeps its original's type."""
    item = await make_item()
    await add_movement(item, quantity="10000", total_value=Decimal("200.00"), effective_at=DAY - timedelta(days=1))
    purchase = await add_movement(item, movement_type="purchase", quantity="1000", total_value=Decimal("20.00"), effective_at=DAY)
    await add_movement(item, movement_type="reversal", reversal_of_id=purchase.id, quantity="-1000", total_value=Decimal("-20.00"), reason="Errada", effective_at=DAY)  # fmt: skip
    waste = await add_movement(item, movement_type="waste", quantity="-500", total_value=Decimal("-10.00"), reason="Caiu", effective_at=DAY)  # fmt: skip
    await add_movement(item, movement_type="reversal", reversal_of_id=waste.id, quantity="500", total_value=Decimal("10.00"), reason="Errada", effective_at=DAY)  # fmt: skip
    late = DAY.replace(hour=5) + timedelta(days=1)  # 02:00 local of Nov 3
    await add_movement(item, movement_type="waste", quantity="-100", total_value=Decimal("-2.00"), reason="Caiu", effective_at=late)  # fmt: skip
    after = DAY.replace(hour=8) + timedelta(days=1)  # 05:00 local of Nov 3
    await add_movement(item, movement_type="stock_adjustment", quantity="-100", total_value=Decimal("-2.50"), reason="Ajuste", effective_at=after)  # fmt: skip

    rows = await read(db_session, ctx)

    assert totals(rows) == {
        (0, date(2026, 11, 2), "waste"): Decimal("-2.00"),
        (0, date(2026, 11, 3), "stock_adjustment"): Decimal("-2.50"),
    }


async def test_by_segment(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 02: a line at the break belongs to the segment it closes."""
    item = await make_item()
    await add_movement(item, quantity="10000", total_value=Decimal("200.00"), effective_at=DAY - timedelta(days=1))
    for moment, value in ((DAY - timedelta(hours=1), "-1.00"), (DAY, "-2.00"), (DAY + timedelta(hours=1), "-4.00")):
        await add_movement(item, movement_type="waste", quantity="-100", total_value=Decimal(value), reason="Caiu", effective_at=moment)  # fmt: skip

    rows = await read(db_session, ctx, start=DAY - timedelta(hours=12), breaks=[DAY])

    assert totals(rows) == {(0, date(2026, 11, 2), "waste"): Decimal("-3.00"), (1, date(2026, 11, 2), "waste"): Decimal("-4.00")}


async def test_another_company(db_session, ctx, make_item, make_category, add_movement, company_b):  # noqa: F811
    """Case 03."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    await add_movement(other, quantity="1000", total_value=Decimal("10.00"), effective_at=DAY - timedelta(days=1))
    await add_movement(other, movement_type="waste", quantity="-100", total_value=Decimal("-1.00"), reason="Caiu", effective_at=DAY)  # fmt: skip

    assert await read(db_session, ctx) == []
