"""Reversals dated after their original line (Inventory 37 §10, cases 13 to 15; count decision 148)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory import public
from tests.modules.recipes.conftest import ctx, security_ctx  # noqa: F401

pytestmark = pytest.mark.anyio

NOW = datetime.now(UTC)
AFTER = NOW - timedelta(days=5)  # the window (AFTER, UNTIL]
UNTIL = NOW - timedelta(days=1)


async def read(session, ctx):  # noqa: F811
    return await public.get_dated_reversals(session, ctx, original_after=AFTER, original_until=UNTIL)


async def test_a_reversal_dated_today_of_an_original_in_the_window(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 13: listed with the date of its original and the date it was written."""
    item = await make_item()
    original = await add_movement(item, movement_type="purchase", quantity="1000", total_value=Decimal("12.00"), effective_at=NOW - timedelta(days=3))  # fmt: skip
    reversal = await add_movement(item, movement_type="reversal", reversal_of_id=original.id, quantity="-1000", total_value=Decimal("-12.00"), reason="Lançado errado", effective_at=NOW)  # fmt: skip

    [found] = await read(db_session, ctx)

    assert (found.reversal_id, found.item_id, found.movement_type.value) == (reversal.id, item.id, "purchase")
    assert (found.original_effective_at, found.effective_at) == (original.effective_at, reversal.effective_at)
    assert (found.value, found.reason, found.actor_name) == (Decimal("-12.00"), "Lançado errado", reversal.actor_name)


async def test_a_reversal_with_its_original_date_or_an_original_out_of_the_window(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 14: a reversal dated as its original is not dated later; an original out of the window
    is left out, whatever its reversal says."""
    item = await make_item()
    same_day = NOW - timedelta(days=3)
    original = await add_movement(item, movement_type="purchase", quantity="1000", total_value=Decimal("12.00"), effective_at=same_day)  # fmt: skip
    await add_movement(item, movement_type="reversal", reversal_of_id=original.id, quantity="-1000", total_value=Decimal("-12.00"), reason="Errada", effective_at=same_day)  # fmt: skip
    too_old = NOW - timedelta(days=9)
    old = await add_movement(item, movement_type="purchase", quantity="1000", total_value=Decimal("12.00"), effective_at=too_old)  # fmt: skip
    await add_movement(item, movement_type="reversal", reversal_of_id=old.id, quantity="-1000", total_value=Decimal("-12.00"), reason="Errada", effective_at=NOW)  # fmt: skip

    assert await read(db_session, ctx) == []


async def test_another_company(db_session, ctx, make_item, make_category, add_movement, company_b):  # noqa: F811
    """Case 15."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    original = await add_movement(other, movement_type="purchase", quantity="1000", total_value=Decimal("12.00"), effective_at=NOW - timedelta(days=3))  # fmt: skip
    await add_movement(other, movement_type="reversal", reversal_of_id=original.id, quantity="-1000", total_value=Decimal("-12.00"), reason="Errada", effective_at=NOW)  # fmt: skip

    assert await read(db_session, ctx) == []
