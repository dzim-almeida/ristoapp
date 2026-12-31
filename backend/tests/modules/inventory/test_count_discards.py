"""A label not found, discarded by the validation: a WASTE line of the count (count decision 171)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLotPortion, StockMovement
from src.modules.inventory.public import (
    CountDiscard,
    CountLabelStateError,
    CountLine,
    InventoryContractError,
    StockOrigin,
    StockReference,
    post_count_discards,
    post_stock_count,
    reverse_stock_count,
)
from tests.modules.inventory.conftest import assert_lot_invariants

pytestmark = pytest.mark.anyio

CUT = datetime.now(UTC) - timedelta(hours=3)
MARKER = CUT - timedelta(minutes=10)
JUSTIFICATION = "Caiu no chão da câmara"


def reference(**fields) -> StockReference:
    return StockReference(**({"origin": StockOrigin.STOCK_COUNT, "id": uuid.uuid4(), "code": "CT-0001"} | fields))


def discard(label, **fields) -> CountDiscard:
    return CountDiscard(portion_id=label.id, **({"cause": "Queda ou quebra", "justification": JUSTIFICATION} | fields))


async def portion(session, lot, number: int) -> StockLotPortion:
    return await session.scalar(
        select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
    )


async def status(session, label) -> str:
    return await session.scalar(select(StockLotPortion.status).where(StockLotPortion.id == label.id))


@pytest.fixture
async def sauce(make_item):
    return await make_item(name="Molho", kind="semi_prepared")


async def test_discarded_label_writes_a_waste_line(db_session, count_ctx, sauce, make_lot):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"), cost="0.0128")
    label = await portion(db_session, lot, 4)
    ref = reference()

    posting = await post_count_discards(db_session, count_ctx, ref, [discard(label)], cut_at=CUT)

    [posted] = posting.lines
    assert (posted.portion_id, posted.lot_id, posted.quantity, posted.total_value) == (
        label.id, lot.id, Decimal(-500), Decimal("-6.40")
    )
    assert (posting.consumption_value, posting.surplus_value) == (Decimal("6.40"), Decimal("0.00"))
    movement = await db_session.get(StockMovement, posted.movement_id)
    assert (movement.movement_type, movement.origin, movement.reference_id, movement.reference_code) == (
        "waste", "stock_count", ref.id, "CT-0001"
    )
    assert movement.effective_at == CUT
    assert movement.reason == f"Queda ou quebra: {JUSTIFICATION}"
    assert await status(db_session, label) == "used"
    await assert_lot_invariants(db_session, sauce)


async def test_discard_and_missing_in_the_same_count(db_session, count_ctx, sauce, make_lot):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    gone, thrown = await portion(db_session, lot, 2), await portion(db_session, lot, 3)
    ref = reference()

    await post_stock_count(
        db_session, count_ctx, ref, [CountLine(item_id=sauce.id, measured_at=MARKER, missing_portions=(gone.id,))],
        reason="Contagem CT-0001", cut_at=CUT,
    )
    await post_count_discards(db_session, count_ctx, ref, [discard(thrown)], cut_at=CUT)

    types = await db_session.scalars(
        select(StockMovement.movement_type).where(StockMovement.reference_id == ref.id).order_by(StockMovement.entry_number)
    )
    assert list(types) == ["count_consumption", "waste"]


async def test_the_reversal_of_the_count_undoes_the_discard(db_session, count_ctx, sauce, make_lot):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label = await portion(db_session, lot, 4)
    ref = reference()
    await post_count_discards(db_session, count_ctx, ref, [discard(label)], cut_at=CUT)

    reversal = await reverse_stock_count(db_session, count_ctx, ref, reason="Contagem errada", previous_counted_at={sauce.id: None})

    assert [(line.portion_id, line.quantity) for line in reversal.lines] == [(label.id, Decimal(500))]
    assert await status(db_session, label) == "stored"
    await assert_lot_invariants(db_session, sauce)


@pytest.mark.parametrize("justification", ["", "curta", "         x", "123456789"])
async def test_a_short_justification_is_refused(db_session, count_ctx, sauce, make_lot, justification):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label = await portion(db_session, lot, 1)

    with pytest.raises(InventoryContractError):
        await post_count_discards(db_session, count_ctx, reference(), [discard(label, justification=justification)], cut_at=CUT)

    assert await status(db_session, label) == "stored"


async def test_a_blank_cause_or_an_oversized_reason_is_refused(db_session, count_ctx, sauce, make_lot):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label = await portion(db_session, lot, 1)

    for bad in (discard(label, cause=" "), discard(label, justification="x" * 500)):
        with pytest.raises(InventoryContractError):
            await post_count_discards(db_session, count_ctx, reference(), [bad], cut_at=CUT)


async def test_a_label_that_is_not_in_stock_is_refused(db_session, count_ctx, sauce, make_lot):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    used = await portion(db_session, lot, 1)
    used.status = "used"
    await db_session.flush()

    with pytest.raises(CountLabelStateError) as raised:
        await post_count_discards(db_session, count_ctx, reference(), [discard(used)], cut_at=CUT)

    assert raised.value.portion_ids == [used.id]


async def test_the_same_label_twice_or_an_unknown_one_or_no_label(db_session, count_ctx, sauce, make_lot):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label = await portion(db_session, lot, 1)

    for discards in ([discard(label), discard(label)], [CountDiscard(uuid.uuid4(), "Estragou", JUSTIFICATION)], []):
        with pytest.raises(InventoryContractError):
            await post_count_discards(db_session, count_ctx, reference(), discards, cut_at=CUT)


async def test_a_future_cut_is_refused(db_session, count_ctx, sauce, make_lot):
    lot = await make_lot(sauce, code="OP-2026-001", quantity=5000, portions=(10, "500"))
    label = await portion(db_session, lot, 1)

    with pytest.raises(InventoryContractError):
        await post_count_discards(
            db_session, count_ctx, reference(), [discard(label)], cut_at=datetime.now(UTC) + timedelta(hours=1)
        )


async def test_a_whole_lot_is_discarded_by_its_balance(db_session, count_ctx, sauce, make_lot):
    """Stock-Count 63: the pot leaves once, with what the lot holds now, and no label on the line."""
    lot = await make_lot(sauce, code="OP-2026-002", quantity=5000, cost="0.0128")
    pot = await portion(db_session, lot, 1)
    ref = reference()

    posting = await post_count_discards(db_session, count_ctx, ref, [discard(pot)], cut_at=CUT)

    [posted] = posting.lines
    assert (posted.lot_id, posted.portion_id, posted.quantity, posted.total_value) == (lot.id, None, Decimal(-5000), Decimal("-64.00"))
    movement = await db_session.get(StockMovement, posted.movement_id)
    assert (movement.movement_type, movement.reason) == ("waste", f"Queda ou quebra: {JUSTIFICATION}")
    await db_session.refresh(lot)
    assert lot.balance == 0
    assert await status(db_session, pot) == "used"
    await assert_lot_invariants(db_session, sauce)

    reversal = await reverse_stock_count(db_session, count_ctx, ref, reason="Contagem errada", previous_counted_at={sauce.id: None})

    assert [(line.lot_id, line.quantity) for line in reversal.lines] == [(lot.id, Decimal(5000))]
    await db_session.refresh(lot)
    assert lot.balance == Decimal(5000)
    assert await status(db_session, pot) == "stored"
    await assert_lot_invariants(db_session, sauce)
