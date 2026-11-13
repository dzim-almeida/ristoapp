"""Inventory 22: the stock contract of the operational mode (reads by TenantContext, device_id)."""

import uuid
from dataclasses import dataclass

import pytest
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public
from src.modules.inventory.database.model import StockLotPortion, StockMovement, StockSeparation

pytestmark = pytest.mark.anyio

DEVICE_ID = uuid.UUID("5a1e9c3d-2b4f-4e6a-8d7c-0f1e2d3c4b5a")


@dataclass(frozen=True)
class ReadOnlyContext:
    """What the device reads with: no user (CORE-02)."""

    company_id: uuid.UUID
    role: str


def _cook(cook_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=cook_a[0].id, company_id=company_a.id, role=CompanyRole.COOK, name="Cozinheiro A")


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")


async def _waste_lines(session, item) -> list[StockMovement]:
    rows = await session.scalars(
        select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "waste")
    )
    return list(rows)


async def test_lot_list_reads_the_same_without_user(db_session, molho, make_lot, company_a, cook_a, company_b):
    """Inventory 22 · case 1."""
    await make_lot(molho, code="OP-2026-001", quantity=2000)
    await make_lot(molho, code="OP-2026-002", quantity=1000, expires_in=-1)
    query = public.ListLotsQuery()

    by_device = await public.list_lots(db_session, ReadOnlyContext(company_a.id, "cook"), query)
    by_cook = await public.list_lots(db_session, _cook(cook_a, company_a), query)
    other = await public.list_lots(db_session, ReadOnlyContext(company_b.id, "cook"), query)

    assert by_device == by_cook
    assert by_device[1] == 2
    assert other[1] == 0
    detail = await public.get_lot_out(db_session, ReadOnlyContext(company_a.id, "cook"), by_cook[0][0].id)
    assert detail == await public.get_lot_out(db_session, _cook(cook_a, company_a), by_cook[0][0].id)


async def test_separation_list_reads_the_same_without_user(db_session, molho, make_lot, make_separation, company_a, cook_a):
    """Inventory 22 · case 2."""
    lot = await make_lot(molho, code="OP-2026-003", quantity=4000, portions=(2, "2000"))
    await make_separation(molho, quantity=2000, lot=lot, number=1)
    query = public.ListSeparationsQuery()

    by_device = await public.list_separations(db_session, ReadOnlyContext(company_a.id, "cook"), query)
    summary = await public.get_separations_summary(db_session, ReadOnlyContext(company_a.id, "cook"))

    assert by_device == await public.list_separations(db_session, _cook(cook_a, company_a), query)
    assert by_device[1] == 1
    assert summary == await public.get_separations_summary(db_session, _cook(cook_a, company_a))


async def test_item_and_category_options_read_without_user(db_session, make_item, company_a, cook_a):
    """Inventory 22 §2: the reads of the separation without lot."""
    await make_item(name="Arroz")
    device = ReadOnlyContext(company_a.id, CompanyRole.COOK)

    items = await public.list_items(db_session, device, public.ListItemsQuery())
    options = await public.list_category_options(db_session, device)

    assert items == await public.list_items(db_session, _cook(cook_a, company_a), public.ListItemsQuery())
    assert options == await public.list_category_options(db_session, _cook(cook_a, company_a))


async def test_separate_and_return_write_the_cook_as_author(db_session, molho, make_lot, company_a, cook_a):
    """Inventory 22 · cases 3 and 4 (revision 1): no ledger line, the author is the cook of the context."""
    lot = await make_lot(molho, code="OP-2026-004", quantity=4000, portions=(2, "2000"))

    await public.separate(db_session, _cook(cook_a, company_a), public.SeparateRequest(lot_id=lot.id, portion_numbers=[1]))
    separation = await db_session.scalar(select(StockSeparation).where(StockSeparation.lot_id == lot.id))
    portion = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.id == separation.portion_id))
    await public.return_separated(
        db_session,
        _cook(cook_a, company_a),
        public.ReturnRequest(lot_id=lot.id, portions=[{"portion_id": portion.id, "outcome": "intact"}]),
    )

    await db_session.refresh(separation)
    assert (separation.created_by, separation.created_by_name) == (cook_a[0].id, "Cozinheiro A")
    assert separation.status == "returned"
    assert await _waste_lines(db_session, molho) == []


async def test_discard_with_device_writes_it_in_the_ledger(db_session, molho, make_lot, company_a, cook_a):
    """Inventory 22 · case 5."""
    lot = await make_lot(molho, code="OP-2026-005", quantity=1500, expires_in=-1)

    out = await public.discard_lot(db_session, _cook(cook_a, company_a), lot.id, device_id=DEVICE_ID)

    [line] = await _waste_lines(db_session, molho)
    assert out.status == "depleted"
    assert (line.device_id, line.created_by, line.actor_name) == (str(DEVICE_ID), cook_a[0].id, "Cozinheiro A")


async def test_expired_loss_with_device_writes_it_in_the_ledger(db_session, molho, make_lot, make_separation, company_a, cook_a):
    """Inventory 22 · case 6."""
    lot = await make_lot(molho, code="OP-2026-006", quantity=2000, expires_in=-1)
    await make_separation(molho, quantity=800, lot=lot)

    await public.register_expired_loss(db_session, _cook(cook_a, company_a), public.ExpiredLossRequest(lot_id=lot.id), device_id=DEVICE_ID)

    [line] = await _waste_lines(db_session, molho)
    assert (line.device_id, line.quantity) == (str(DEVICE_ID), -800)


async def test_label_prints_with_a_cook_context_write_the_cook_name(db_session, molho, make_lot, company_a, cook_a):
    """Inventory 22 · case 7."""
    lot = await make_lot(molho, code="OP-2026-007", quantity=4000, portions=(2, "2000"))
    portion = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 1))

    out = await public.register_label_prints(db_session, _cook(cook_a, company_a), lot.id, public.LabelPrintRequest(portion_ids=[portion.id]))

    assert [label.last_printed_by_name for label in out.labels] == ["Cozinheiro A"]


async def test_writes_without_device_stay_as_today(db_session, molho, make_lot, make_separation, company_a, cook_a):
    """Inventory 22 · case 8."""
    expired = await make_lot(molho, code="OP-2026-008", quantity=1000, expires_in=-1)
    separated = await make_lot(molho, code="OP-2026-009", quantity=1000, expires_in=-1)
    await make_separation(molho, quantity=500, lot=separated)

    await public.discard_lot(db_session, _cook(cook_a, company_a), expired.id)
    await public.register_expired_loss(db_session, _cook(cook_a, company_a), public.ExpiredLossRequest(lot_id=separated.id))

    assert [line.device_id for line in await _waste_lines(db_session, molho)] == [None, None]
