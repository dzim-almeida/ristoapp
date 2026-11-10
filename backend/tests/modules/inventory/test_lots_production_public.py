"""The lot of a completed production order, through the public contract (Inventory 17 §6.6;
decisions 43, 46, 54 and 73)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLot, StockLotAllocation, StockLotPortion, StockMovement
from src.modules.inventory.public import (
    InventoryContractError,
    LotRequest,
    PortioningKind,
    StockOrigin,
    StockReference,
    post_production_completion,
    post_production_loss,
)
from tests.modules.inventory.conftest import assert_lot_invariants

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
async def kitchen(make_item, with_cost, make_reservation, make_conservation_mode, add_unlotted, make_lot):
    """OP-2026-090 makes Molho (L) from Tomate (raw, 3 kg reserved) and Caldo (semi-prepared,
    1 L reserved); Caldo has 0.5 L without lot and two lots."""
    tomate = await make_item(name="Tomate")
    caldo = await make_item(name="Caldo", kind="semi_prepared", base_unit="ml", unit="l")
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await with_cost(tomate, 10000, "0.008")
    await add_unlotted(caldo, 500)
    soon = await make_lot(caldo, code="OP-2026-070", quantity=400, expires_in=30)
    later = await make_lot(caldo, code="OP-2026-071", quantity=2000, expires_in=200)
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-090")
    await make_reservation(tomate, quantity="3000", code=reference.code, reference_id=reference.id)
    mode = await make_conservation_mode(name="Refrigerado OP")
    return {"tomate": tomate, "caldo": caldo, "molho": molho, "soon": soon, "later": later, "reference": reference, "mode": mode}


def lot_request(mode, **overrides) -> LotRequest:
    values = {
        "conservation_mode_id": mode.id,
        "conservation_mode_name": "Refrigerado",
        "temperature_range": "até 4 °C",
        "shelf_life_hours": 72,
        "portioning": PortioningKind.WHOLE,
        "portion_quantity": None,
        "portion_count": None,
        "produced_at": datetime.now(UTC),
    }
    return LotRequest(**(values | overrides))


async def _complete(db_session, ctx, kitchen, *, output="9500", lot=None):
    return await post_production_completion(
        db_session,
        ctx,
        kitchen["reference"],
        output_item_id=kitchen["molho"].id,
        output_quantity=Decimal(output),
        reason="Produção OP-2026-090",
        lot=lot,
    )


async def _portions(db_session, lot_id) -> list[tuple[int, str, Decimal]]:
    rows = await db_session.scalars(select(StockLotPortion).where(StockLotPortion.lot_id == lot_id).order_by(StockLotPortion.number))
    return [(p.number, p.kind, p.quantity) for p in rows]


async def test_whole_lot_one_portion_entry_allocated(db_session, ctx, kitchen):
    """Inventory 17 · case 33."""
    posting = await _complete(db_session, ctx, kitchen, lot=lot_request(kitchen["mode"]))

    lot = await db_session.get(StockLot, posting.lot.id)
    assert (lot.code, lot.balance, lot.initial_quantity, lot.portioning) == ("OP-2026-090", Decimal(9500), Decimal(9500), "whole")
    assert await _portions(db_session, lot.id) == [(1, "whole", Decimal("9500.0000"))]
    entry = await db_session.scalar(select(StockMovement).where(StockMovement.lot_id == lot.id))
    assert entry.movement_type == "production_output"
    await assert_lot_invariants(db_session, kitchen["molho"])


async def test_portions_and_remainder(db_session, ctx, kitchen):
    """Inventory 17 · case 34."""
    request = lot_request(kitchen["mode"], portioning=PortioningKind.PORTIONS, portion_quantity=Decimal(2000), portion_count=4)

    posting = await _complete(db_session, ctx, kitchen, lot=request)

    lot = await db_session.get(StockLot, posting.lot.id)
    assert await _portions(db_session, lot.id) == [
        (1, "portion", Decimal("2000.0000")),
        (2, "portion", Decimal("2000.0000")),
        (3, "portion", Decimal("2000.0000")),
        (4, "portion", Decimal("2000.0000")),
        (5, "remainder", Decimal("1500.0000")),
    ]
    assert (lot.portion_count, lot.portion_quantity, lot.remainder_quantity) == (4, Decimal(2000), Decimal(1500))


async def test_expiry_is_the_mode_period_without_semi_prepared(db_session, ctx, make_item, with_cost, make_reservation, make_conservation_mode):
    """Inventory 17 · case 35."""
    tomate = await make_item(name="Tomate")
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await with_cost(tomate, 10000, "0.008")
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-091")
    await make_reservation(tomate, quantity="3000", code=reference.code, reference_id=reference.id)
    mode = await make_conservation_mode(name="Congelado OP")
    produced_at = datetime.now(UTC)

    posting = await post_production_completion(
        db_session, ctx, reference, output_item_id=molho.id, output_quantity=Decimal(3000), reason=None,
        lot=lot_request(mode, shelf_life_hours=720, produced_at=produced_at),
    )

    assert posting.lot.expires_at == produced_at + timedelta(hours=720)
    assert (posting.lot.limited_by, posting.lot.origin_unlotted) == (None, False)


async def test_a_consumed_lot_that_expires_first_limits_the_expiry(db_session, ctx, kitchen, make_reservation, add_movement):
    """Inventory 17 · case 36 (decision 54): Caldo 1 L = 0.5 L "Sem lote" + 0.4 L OP-070 + 0.1 L OP-071."""
    reference = kitchen["reference"]
    await make_reservation(kitchen["caldo"], quantity="1000", code=reference.code, reference_id=reference.id)

    posting = await _complete(db_session, ctx, kitchen, lot=lot_request(kitchen["mode"], shelf_life_hours=120))

    assert posting.lot.expires_at == kitchen["soon"].expires_at
    assert posting.lot.limited_by.code == "OP-2026-070"
    lot = await db_session.get(StockLot, posting.lot.id)
    assert lot.limited_by_lot_id == kitchen["soon"].id
    caldo_line = next(line for line in posting.lines if line.item_id == kitchen["caldo"].id)
    assert sorted((a.code or "", a.quantity) for a in caldo_line.allocations) == [
        ("", Decimal(500)),
        ("OP-2026-070", Decimal(400)),
        ("OP-2026-071", Decimal(100)),
    ]
    await assert_lot_invariants(db_session, kitchen["caldo"])


async def test_taking_from_unlotted_marks_origin_unlotted(db_session, ctx, kitchen, make_reservation):
    """Inventory 17 · case 37."""
    reference = kitchen["reference"]
    await make_reservation(kitchen["caldo"], quantity="300", code=reference.code, reference_id=reference.id)

    posting = await _complete(db_session, ctx, kitchen, lot=lot_request(kitchen["mode"]))

    assert posting.lot.origin_unlotted is True
    assert posting.lot.limited_by is None  # only "Sem lote" was taken: the mode period rules


async def test_without_lot_the_output_goes_to_unlotted(db_session, ctx, kitchen):
    """Inventory 17 · case 38."""
    posting = await _complete(db_session, ctx, kitchen)

    assert posting.lot is None
    entry = await db_session.scalar(
        select(StockMovement).where(StockMovement.item_id == kitchen["molho"].id, StockMovement.movement_type == "production_output")
    )
    assert entry.lot_id is None
    allocations = list(await db_session.scalars(select(StockLotAllocation).where(StockLotAllocation.movement_id == entry.id)))
    assert [(a.lot_id, a.quantity) for a in allocations] == [(None, Decimal("9500.0000"))]


async def test_order_loss_follows_the_loss_order(db_session, ctx, kitchen, make_reservation, make_lot):
    """Inventory 17 · case 39: an expired lot leaves first."""
    expired = await make_lot(kitchen["caldo"], code="OP-2026-050", quantity=300, expires_in=-1, produced_ago=80)
    reference = kitchen["reference"]
    await make_reservation(kitchen["caldo"], quantity="600", code=reference.code, reference_id=reference.id)

    posting = await post_production_loss(db_session, ctx, reference, reason="Perda na produção")

    caldo_line = next(line for line in posting.lines if line.item_id == kitchen["caldo"].id)
    assert sorted((a.code or "", a.quantity) for a in caldo_line.allocations) == [
        ("", Decimal(300)),
        ("OP-2026-050", Decimal(300)),
    ]
    await db_session.refresh(expired)
    assert expired.balance == 0
    await assert_lot_invariants(db_session, kitchen["caldo"])


@pytest.mark.parametrize(
    "overrides",
    [
        {"portioning": PortioningKind.PORTIONS, "portion_quantity": Decimal(3000), "portion_count": 4},  # 12 L > 9.5 L
        {"portioning": PortioningKind.PORTIONS, "portion_quantity": None, "portion_count": 4},
        {"portioning": PortioningKind.WHOLE, "portion_quantity": Decimal(1000), "portion_count": None},
    ],
)
async def test_incoherent_portioning_is_a_contract_error(db_session, ctx, kitchen, overrides):
    """Inventory 17 · case 40."""
    with pytest.raises(InventoryContractError):
        await _complete(db_session, ctx, kitchen, lot=lot_request(kitchen["mode"], **overrides))


async def test_a_saida_of_the_order_never_takes_an_expired_lot(db_session, ctx, kitchen, make_reservation, make_lot):
    """Inventory 17 §6.5: the order's Saída takes "Sem lote" and valid lots only (decision 70)."""
    from src.modules.inventory.public import InsufficientStockError

    await make_lot(kitchen["caldo"], code="OP-2026-050", quantity=300, expires_in=-1, produced_ago=80)
    reference = kitchen["reference"]
    await make_reservation(kitchen["caldo"], quantity="3000", code=reference.code, reference_id=reference.id)

    with pytest.raises(InsufficientStockError) as exc_info:
        await _complete(db_session, ctx, kitchen, lot=lot_request(kitchen["mode"]))

    assert exc_info.value.shortages[0].available == Decimal(2900)  # 3.2 L physical − 0.3 L expired
