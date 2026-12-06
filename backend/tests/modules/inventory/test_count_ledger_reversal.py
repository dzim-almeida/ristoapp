"""Reversing a whole count (Inventory 28 §10, cases 33 to 44)."""

import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.schemas.lots import DiscardRequest
from src.modules.inventory.database.model import InventoryItem, StockLotAllocation, StockMovement
from src.modules.inventory.public import (
    CountLotLine,
    CountReversalBalanceError,
    CountReversalConflictError,
    CountReversalLabelError,
    CountSupersededError,
    InventoryContractError,
    reverse_stock_count,
)
from src.modules.inventory.services import lots
from tests.modules.inventory.conftest import assert_lot_invariants
from tests.modules.inventory.test_count_ledger_public import (
    CUT,
    MARKER,
    assert_labels_match,
    labels,
    line,
    lot_balance,
    portion,
    post,
    reference,
    rice,  # noqa: F401
    sauce,  # noqa: F401
    state,
)

pytestmark = pytest.mark.anyio


async def reverse(session, ctx, ref, *items, previous=None, reason="Contagem errada, refazer"):
    return await reverse_stock_count(
        session, ctx, ref, reason=reason, previous_counted_at={item.id: previous for item in items}
    )


async def reversals(session, item) -> list[StockMovement]:
    return list(
        await session.scalars(
            select(StockMovement)
            .where(StockMovement.item_id == item.id, StockMovement.movement_type == "reversal")
            .order_by(StockMovement.entry_number)
        )
    )


async def test_raw_lines(db_session, count_ctx, rice, make_item, with_cost):
    """Case 33."""
    beans = await make_item(name="Feijão")
    await with_cost(beans, 1000, "0.01")
    ref = reference()
    await post(db_session, count_ctx, line(rice, "-3000"), line(beans, "200"), ref=ref)

    result = await reverse(db_session, count_ctx, ref, rice, beans)

    assert len(result.lines) == 2
    assert await state(db_session, rice) == (Decimal(10000), Decimal("0.02"))
    assert await state(db_session, beans) == (Decimal(1000), Decimal("0.01"))
    [reversal] = await reversals(db_session, rice)
    assert (reversal.effective_at, reversal.origin, reversal.reference_id, reversal.total_value) == (
        CUT, "stock_count", ref.id, Decimal("60.00"),
    )  # fmt: skip
    assert await db_session.scalar(select(InventoryItem.last_counted_at).where(InventoryItem.id == rice.id)) is None


async def test_a_purchase_in_between(db_session, count_ctx, rice, add_movement):
    """Case 34: the average as if the count had never existed: (200 + 100) / 15000."""
    ref = reference()
    await post(db_session, count_ctx, line(rice, "-8000"), ref=ref)
    await add_movement(
        rice, movement_type="purchase", quantity="5000", total_value=Decimal("150.00"), unit_cost=Decimal("0.03"),
        average_cost_after=Decimal("0.02714286"),
    )  # fmt: skip

    await reverse(db_session, count_ctx, ref, rice)

    assert await state(db_session, rice) == (Decimal(15000), Decimal("0.02333333"))


async def test_the_known_average_survives_an_empty_balance(db_session, count_ctx, rice):
    """Case 35 (D6)."""
    first, second = reference(), reference(code="CT-0002")
    await post(db_session, count_ctx, line(rice, "-10000"), ref=first)
    await post(db_session, count_ctx, line(rice, "500"), ref=second)

    await reverse(db_session, count_ctx, second, rice)

    assert await state(db_session, rice) == (Decimal(0), Decimal("0.02"))


async def test_c24_the_labels_come_back(db_session, count_ctx, sauce, make_lot):
    """Case 36 (agreement C24): a count that took one label out and put another back."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"), cost="0.0128")
    first, second = await portion(db_session, lot, 1), await portion(db_session, lot, 2)
    await post(db_session, count_ctx, line(sauce, missing_portions=(first.id,)))
    assert await lot_balance(db_session, lot) == Decimal(4500)
    ref = reference(code="CT-0002")
    await post(db_session, count_ctx, line(sauce, missing_portions=(second.id,), found_portions=(first.id,)), ref=ref)

    await reverse(db_session, count_ctx, ref, sauce, previous=MARKER)

    after = await labels(db_session, lot)
    assert (after[1], after[2], await lot_balance(db_session, lot)) == ("used", "stored", Decimal(4500))
    assert (await state(db_session, sauce))[0] == Decimal(4500)
    await assert_labels_match(db_session, lot)
    await assert_lot_invariants(db_session, sauce)
    assert await db_session.scalar(select(InventoryItem.last_counted_at).where(InventoryItem.id == sauce.id)) == MARKER


async def _found(db_session, count_ctx, sauce, lot):
    """A label taken out by one count and put back by another: (label, reference of the second)."""
    label = await portion(db_session, lot, 1)
    await post(db_session, count_ctx, line(sauce, missing_portions=(label.id,)))
    ref = reference(code="CT-0002")
    await post(db_session, count_ctx, line(sauce, found_portions=(label.id,)), ref=ref)
    return label, ref


async def test_c25_a_label_read_again(db_session, count_ctx, sauce, make_lot):
    """Case 37 (agreement C25)."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label, ref = await _found(db_session, count_ctx, sauce, lot)
    label.status = "used"
    await db_session.flush()

    with pytest.raises(CountReversalLabelError) as raised:
        await reverse(db_session, count_ctx, ref, sauce)

    assert raised.value.portion_ids == [label.id]
    assert await reversals(db_session, sauce) == []


async def test_a_label_discarded(db_session, count_ctx, sauce, make_lot):
    """Case 38."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label, ref = await _found(db_session, count_ctx, sauce, lot)
    lot.expires_at = lot.produced_at + timedelta(minutes=1)
    await db_session.flush()
    await lots.discard_lot(db_session, count_ctx, lot.id, DiscardRequest(justification="Validade vencida na câmara"))

    with pytest.raises(CountReversalLabelError):
        await reverse(db_session, count_ctx, ref, sauce)


async def _read_from_pot(db_session, add_movement, sauce, lot, grams: int) -> None:
    used = await add_movement(
        sauce, movement_type="label_use", quantity=str(-grams), total_value=Decimal(-grams) / 100, unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.01"),
    )  # fmt: skip
    db_session.add(StockLotAllocation(company_id=sauce.company_id, movement_id=used.id, lot_id=lot.id, quantity=Decimal(-grams)))
    lot.balance -= grams
    await db_session.flush()


async def test_a_pot_read_after_the_count(db_session, count_ctx, sauce, make_lot, add_movement):
    """Case 39: a common reading does not stop the reversal; only the difference comes back."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000)
    ref = reference()
    await post(db_session, count_ctx, line(sauce, lots=(CountLotLine(lot.id, Decimal(-500)),)), ref=ref)
    await _read_from_pot(db_session, add_movement, sauce, lot, 500)

    await reverse(db_session, count_ctx, ref, sauce)

    assert await lot_balance(db_session, lot) == Decimal(4500)
    await assert_lot_invariants(db_session, sauce)


async def test_a_surplus_already_used(db_session, count_ctx, sauce, make_lot, add_movement):
    """Case 40."""
    lot = await make_lot(sauce, code="OP-2026-001", quantity=1000)
    ref = reference()
    await post(db_session, count_ctx, line(sauce, lots=(CountLotLine(lot.id, Decimal(500)),)), ref=ref)
    await _read_from_pot(db_session, add_movement, sauce, lot, 1200)

    with pytest.raises(CountReversalBalanceError) as raised:
        await reverse(db_session, count_ctx, ref, sauce)

    assert (raised.value.item_ids, raised.value.lot_ids) == ([sauce.id], [lot.id])
    assert await reversals(db_session, sauce) == []


async def test_reversed_once(db_session, count_ctx, rice):
    """Case 41."""
    ref = reference()
    await post(db_session, count_ctx, line(rice, "-1000"), ref=ref)
    await reverse(db_session, count_ctx, ref, rice)

    with pytest.raises(CountReversalConflictError):
        await reverse(db_session, count_ctx, ref, rice)


async def test_superseded_by_a_later_count(db_session, count_ctx, rice):
    """Case 42."""
    first, second = reference(), reference(code="CT-0002")
    await post(db_session, count_ctx, line(rice, "-1000"), ref=first)
    await post(db_session, count_ctx, line(rice, "-1000"), ref=second)

    with pytest.raises(CountSupersededError) as raised:
        await reverse(db_session, count_ctx, first, rice)
    await reverse(db_session, count_ctx, second, rice)
    await reverse(db_session, count_ctx, first, rice)

    assert raised.value.item_ids == [rice.id]
    assert (await state(db_session, rice))[0] == Decimal(10000)


async def test_a_count_without_lines(db_session, count_ctx, rice):
    """Case 43."""
    ref = reference()
    await post(db_session, count_ctx, line(rice), ref=ref)

    result = await reverse(db_session, count_ctx, ref, rice, previous=MARKER - timedelta(days=7))

    assert result.lines == []
    assert await db_session.scalar(
        select(InventoryItem.last_counted_at).where(InventoryItem.id == rice.id)
    ) == MARKER - timedelta(days=7)


async def test_another_company(db_session, count_ctx, rice, admin_b, company_b):
    """Case 44: the reference of A means nothing to B."""
    from src.modules.auth.public import CompanyRole, SecurityContext

    ref = reference()
    await post(db_session, count_ctx, line(rice, "-1000"), ref=ref)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert (await reverse_stock_count(db_session, other, ref, reason="Tentativa", previous_counted_at={})).lines == []
    with pytest.raises(InventoryContractError):
        await reverse(db_session, other, ref, rice)
    with pytest.raises(InventoryContractError):
        await reverse(db_session, count_ctx, reference(id=ref.id, code="CT-9999"), rice)
    assert await reversals(db_session, rice) == []
    assert uuid.UUID(str(ref.id))
