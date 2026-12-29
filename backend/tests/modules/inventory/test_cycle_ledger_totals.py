"""Ledger totals by cycle, for the CMV by closings (Inventory 37 §10, cases 07 to 12 and 16)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory import public
from src.modules.inventory.services.contract import InventoryContractError
from tests.modules.recipes.conftest import ctx, security_ctx  # noqa: F401

pytestmark = pytest.mark.anyio

B0 = datetime(2026, 11, 2, 12, tzinfo=UTC)
B1 = datetime(2026, 11, 9, 12, tzinfo=UTC)


async def read(session, ctx, *, breaks, item_ids=None, entries_until=None):  # noqa: F811
    return await public.get_cycle_ledger_totals(
        session, ctx, breaks=breaks, item_ids=item_ids, entries_until=entries_until
    )


def by_item(rows) -> dict[tuple, Decimal]:
    """(item, segment, type) -> R$ summed."""
    return {(row.item_id, row.segment, row.movement_type.value): row.value for row in rows}


async def test_lines_around_the_breaks(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 07: a line at a break closes its segment; the one after the last break is out."""
    item = await make_item()
    await add_movement(item, quantity="10000", total_value=Decimal("200.00"), effective_at=B0 - timedelta(days=3))
    await add_movement(item, movement_type="waste", quantity="-100", total_value=Decimal("-1.00"), reason="Caiu", effective_at=B0 - timedelta(hours=1))  # fmt: skip
    await add_movement(item, movement_type="waste", quantity="-100", total_value=Decimal("-2.00"), reason="Caiu", effective_at=B0)  # fmt: skip
    await add_movement(item, movement_type="waste", quantity="-100", total_value=Decimal("-4.00"), reason="Caiu", effective_at=B1)  # fmt: skip
    await add_movement(item, movement_type="waste", quantity="-100", total_value=Decimal("-8.00"), reason="Caiu", effective_at=B1 + timedelta(hours=1))  # fmt: skip

    rows = await read(db_session, ctx, breaks=[B0, B1])

    assert by_item(rows) == {
        (item.id, 0, "initial_balance"): Decimal("200.00"),
        (item.id, 0, "waste"): Decimal("-3.00"),
        (item.id, 1, "waste"): Decimal("-4.00"),
    }


async def test_purchases_and_reversals_keep_their_types(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 08: purchase and initial balance with their own types; the reversal of a loss carries
    the type of the loss and its own positive sign."""
    item = await make_item()
    await add_movement(item, quantity="10000", total_value=Decimal("200.00"), effective_at=B0 - timedelta(days=3))
    waste = await add_movement(item, movement_type="waste", quantity="-1000", total_value=Decimal("-20.00"), reason="Caiu", effective_at=B0 - timedelta(hours=1))  # fmt: skip
    await add_movement(item, movement_type="reversal", reversal_of_id=waste.id, quantity="1000", total_value=Decimal("20.00"), reason="Errada", effective_at=B0 - timedelta(minutes=30))  # fmt: skip
    purchase = await add_movement(item, movement_type="purchase", quantity="2000", total_value=Decimal("40.00"), effective_at=B0 - timedelta(hours=2))  # fmt: skip
    assert purchase is not None

    rows = await read(db_session, ctx, breaks=[B0])

    assert by_item(rows) == {
        (item.id, 0, "initial_balance"): Decimal("200.00"),
        (item.id, 0, "purchase"): Decimal("40.00"),
        (item.id, 0, "waste"): Decimal("0.00"),
    }


async def test_one_item(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 09."""
    item = await make_item(name="Tomate")
    other = await make_item(name="Cebola")
    await add_movement(item, quantity="1000", total_value=Decimal("10.00"), effective_at=B0 - timedelta(days=1))
    await add_movement(other, quantity="1000", total_value=Decimal("5.00"), effective_at=B0 - timedelta(days=1))

    rows = await read(db_session, ctx, breaks=[B0], item_ids={item.id})

    assert {row.item_id for row in rows} == {item.id}


async def test_another_company(db_session, ctx, make_item, make_category, add_movement, company_b):  # noqa: F811
    """Case 10."""
    mine = await make_item()
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    await add_movement(mine, quantity="1000", total_value=Decimal("10.00"), effective_at=B0 - timedelta(days=1))
    await add_movement(other, quantity="1000", total_value=Decimal("10.00"), effective_at=B0 - timedelta(days=1))

    rows = await read(db_session, ctx, breaks=[B0])

    assert {row.item_id for row in rows} == {mine.id}


@pytest.mark.parametrize(
    "breaks",
    [
        [],
        [B1, B0],
        [datetime(2026, 11, 2, 12)],  # noqa: DTZ001 - without a time zone, on purpose
    ],
)
async def test_invalid_breaks(db_session, ctx, breaks):  # noqa: F811
    """Case 11."""
    with pytest.raises(InventoryContractError):
        await read(db_session, ctx, breaks=breaks)


async def test_the_meat_example(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 12 (planning §12.1, meat at fixed cost): the sums up to each closing are R$ 4,000, 5,200
    and 4,400. In the second segment, the purchase of R$ 3,600 comes with a consumption of R$ 2,400."""
    meat = await make_item(name="Carne")
    await add_movement(meat, quantity="4000", total_value=Decimal("4000.00"), effective_at=B0 - timedelta(days=7))
    await add_movement(meat, movement_type="purchase", quantity="3600", total_value=Decimal("3600.00"), effective_at=B0 + timedelta(days=1))  # fmt: skip
    await add_movement(meat, movement_type="waste", quantity="-2400", total_value=Decimal("-2400.00"), reason="Caiu", effective_at=B0 + timedelta(days=2))  # fmt: skip
    await add_movement(meat, movement_type="waste", quantity="-800", total_value=Decimal("-800.00"), reason="Caiu", effective_at=B1 + timedelta(days=1))  # fmt: skip

    rows = await read(db_session, ctx, breaks=[B0, B1, B1 + timedelta(days=7)])

    totals = by_item(rows)
    per_segment = [sum(value for (_, seg, _), value in totals.items() if seg <= n) for n in (0, 1, 2)]
    assert per_segment == [Decimal("4000.00"), Decimal("5200.00"), Decimal("4400.00")]
    assert totals[(meat.id, 1, "waste")] == Decimal("-2400.00")
    assert (meat.id, 1, "purchase") in totals and (meat.id, 2, "purchase") not in totals


async def test_entries_until_limits_only_the_items_given(db_session, ctx, make_item, add_movement):  # noqa: F811
    """Case 16: the item counted up to an entry number does not see a loss written later; the other
    item, with no limit, sees all its lines."""
    limited = await make_item(name="Tomate")
    free = await make_item(name="Cebola")
    for item in (limited, free):
        await add_movement(item, quantity="10000", total_value=Decimal("200.00"), effective_at=B0 - timedelta(days=3))
    seen = await add_movement(limited, movement_type="waste", quantity="-100", total_value=Decimal("-2.00"), reason="Caiu", effective_at=B0 - timedelta(hours=1))  # fmt: skip
    await add_movement(limited, movement_type="waste", quantity="-100", total_value=Decimal("-3.00"), reason="Caiu", effective_at=B0 - timedelta(minutes=30))  # fmt: skip
    await add_movement(free, movement_type="waste", quantity="-100", total_value=Decimal("-5.00"), reason="Caiu", effective_at=B0 - timedelta(hours=1))  # fmt: skip

    rows = await read(db_session, ctx, breaks=[B0], entries_until={limited.id: seen.entry_number})

    totals = by_item(rows)
    assert totals[(limited.id, 0, "waste")] == Decimal("-2.00")
    assert totals[(free.id, 0, "waste")] == Decimal("-5.00")
