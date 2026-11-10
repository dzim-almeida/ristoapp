"""Separated stock through the public contract (Inventory 18 §6.8; decisions 59, 61 and 73)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLotPortion, StockMovement, StockSeparation
from src.modules.inventory.public import (
    SeparatedStockInsufficientError,
    StockOrigin,
    StockReference,
    get_separation_coverage,
    post_production_completion,
    post_production_loss,
    suggest_lots_to_separate,
)
from tests.modules.inventory.conftest import assert_lot_invariants

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
async def scene(make_item, make_lot, add_unlotted, make_separation, make_reservation, with_cost):
    """Caldo: 0.5 L unlotted (0.3 L separated), OP-070 (2 L, 1 portion of 1 L separated,
    expires first), OP-071 (2 L, nothing separated) and OP-050 expired with 0.4 L separated.
    OP-2026-090 reserves 1 L of Caldo and 3 kg of Tomate to make Molho."""
    tomate = await make_item(name="Tomate")
    await with_cost(tomate, 10000, "0.008")
    caldo = await make_item(name="Caldo", kind="semi_prepared", base_unit="ml", unit="l")
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    await add_unlotted(caldo, 500)
    soon = await make_lot(caldo, code="OP-2026-070", quantity=2000, expires_in=30, portions=(2, "1000"))
    later = await make_lot(caldo, code="OP-2026-071", quantity=2000, expires_in=200)
    expired = await make_lot(caldo, code="OP-2026-050", quantity=400, expires_in=-1, produced_ago=80)
    await make_separation(caldo, quantity=300)
    await make_separation(caldo, lot=soon, number=1, quantity=1000)
    await make_separation(caldo, lot=expired, number=1, quantity=400)
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-090")
    await make_reservation(tomate, quantity="3000", code=reference.code, reference_id=reference.id)
    return {"tomate": tomate, "caldo": caldo, "molho": molho, "soon": soon, "later": later, "expired": expired, "reference": reference, "make_reservation": make_reservation}


async def _reserve_caldo(scene, quantity: str) -> None:
    reference = scene["reference"]
    await scene["make_reservation"](scene["caldo"], quantity=quantity, code=reference.code, reference_id=reference.id)


async def _complete(db_session, ctx, scene, *, use_separated=True):
    return await post_production_completion(
        db_session,
        ctx,
        scene["reference"],
        output_item_id=scene["molho"].id,
        output_quantity=Decimal(3000),
        reason=None,
        use_separated=use_separated,
    )


async def test_coverage_separated_valid_expired_and_pvps_order(db_session, ctx, scene):
    """Inventory 18 · case 36."""
    coverage = (await get_separation_coverage(db_session, ctx, [scene["caldo"].id]))[scene["caldo"].id]

    assert (coverage.separated_valid, coverage.separated_expired) == (Decimal(1300), Decimal(400))
    assert [(entry.code, entry.quantity, entry.portions_label) for entry in coverage.entries] == [
        (None, Decimal(300), None),
        ("OP-2026-070", Decimal(1000), "Porção 1 de 2"),
    ]


async def test_coverage_of_an_item_with_nothing_separated(db_session, ctx, scene):
    """Inventory 18 §6.8: every item asked gets an entry."""
    coverage = await get_separation_coverage(db_session, ctx, [scene["molho"].id])

    assert coverage[scene["molho"].id].separated_valid == 0


async def test_suggestion_is_the_first_stored_valid_lot(db_session, ctx, scene):
    """Inventory 18 · case 37: OP-070 still has 1 L stored and expires first."""
    suggestion = (await suggest_lots_to_separate(db_session, ctx, [scene["caldo"].id]))[scene["caldo"].id]

    assert (suggestion.lot.code, suggestion.lot.quantity) == ("OP-2026-070", Decimal(1000))


async def test_completion_consumes_the_separated_by_pvps_in_the_same_lots(db_session, ctx, scene):
    """Inventory 18 · case 38: 1.2 L = 0.3 L "Sem lote" + 0.9 L of OP-070."""
    await _reserve_caldo(scene, "1200")

    posting = await _complete(db_session, ctx, scene)

    line = next(line for line in posting.lines if line.item_id == scene["caldo"].id)
    assert sorted((a.code or "", a.quantity) for a in line.allocations) == [("", Decimal(300)), ("OP-2026-070", Decimal(900))]
    left = await db_session.scalar(
        select(func.sum(StockSeparation.remaining)).where(StockSeparation.lot_id == scene["soon"].id, StockSeparation.status == "active")
    )
    assert left == Decimal(100)
    await assert_lot_invariants(db_session, scene["caldo"])


async def test_separated_of_a_lot_used_up_turns_its_portions_used(db_session, ctx, scene):
    """Inventory 18 · case 39 (decision 61)."""
    await _reserve_caldo(scene, "1300")

    await _complete(db_session, ctx, scene)

    portions = list(await db_session.scalars(select(StockLotPortion).where(StockLotPortion.lot_id == scene["soon"].id).order_by(StockLotPortion.number)))
    assert [p.status for p in portions] == ["used", "stored"]
    closed = list(await db_session.scalars(select(StockSeparation.status).where(StockSeparation.lot_id == scene["soon"].id)))
    assert closed == ["consumed"]


async def test_not_enough_separated_raises_with_the_lack_and_writes_nothing(db_session, ctx, scene):
    """Inventory 18 · case 40: 1.5 L needed, 1.3 L separated valid."""
    await _reserve_caldo(scene, "1500")
    lines_before = await db_session.scalar(select(func.count()).select_from(StockMovement))

    with pytest.raises(SeparatedStockInsufficientError) as exc_info:
        await _complete(db_session, ctx, scene)

    [shortage] = exc_info.value.shortages
    assert (shortage.item_id, shortage.required, shortage.available) == (scene["caldo"].id, Decimal(1500), Decimal(1300))
    assert await db_session.scalar(select(func.count()).select_from(StockMovement)) == lines_before


async def test_order_loss_takes_the_separated_first_expired_included(db_session, ctx, scene):
    """Inventory 18 · case 41 (decision 73): 2 L = 1.7 L separated (0.4 expired, 0.3 unlotted,
    1 OP-070) + 0.3 L stored in the loss order (0.2 unlotted, then 0.1 of OP-070)."""
    await _reserve_caldo(scene, "2000")

    posting = await post_production_loss(db_session, ctx, scene["reference"], reason="Perda", use_separated=True)

    line = next(line for line in posting.lines if line.item_id == scene["caldo"].id)
    assert sorted((a.code or "", a.quantity) for a in line.allocations) == [
        ("", Decimal(500)),
        ("OP-2026-050", Decimal(400)),
        ("OP-2026-070", Decimal(1100)),
    ]
    still = await db_session.scalar(select(func.count()).select_from(StockSeparation).where(StockSeparation.item_id == scene["caldo"].id, StockSeparation.status == "active"))
    assert still == 0
    await assert_lot_invariants(db_session, scene["caldo"])


async def test_without_use_separated_the_inventory_17_rules_apply(db_session, ctx, scene):
    """Inventory 18 · case 42 (D3): the stored part, as a manual Saída."""
    await _reserve_caldo(scene, "1000")

    posting = await _complete(db_session, ctx, scene, use_separated=False)

    line = next(line for line in posting.lines if line.item_id == scene["caldo"].id)
    # Stored: 0.2 L unlotted, then OP-070 (1 L stored), never the expired one
    assert sorted((a.code or "", a.quantity) for a in line.allocations) == [("", Decimal(200)), ("OP-2026-070", Decimal(800))]
