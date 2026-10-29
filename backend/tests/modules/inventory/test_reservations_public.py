"""Reservations in the public contract of the inventory, used by production (Inventory 14 §10)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockMovement, StockReservation
from src.modules.inventory.public import (
    FreeStock,
    InsufficientFreeStockError,
    InventoryContractError,
    ReservationLine,
    ReservationRequest,
    StockOrigin,
    StockReference,
    StockShortage,
    get_free_stock,
    release_reservations,
    reserve_stock,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


@pytest.fixture
def no_commit(db_session, monkeypatch):
    """The contract never commits: the caller's use case owns the transaction."""

    async def refuse() -> None:
        raise AssertionError("the inventory contract must not commit")

    monkeypatch.setattr(db_session, "commit", refuse)


@pytest.fixture
async def stock(make_item, add_balance):
    """Tomate 50 kg, Cebola 8 kg, Alho 1 kg and Sal without lines (company A, base g)."""
    items = {}
    for name, grams in (("Tomate", 50000), ("Cebola", 8000), ("Alho", 1000), ("Sal", 0)):
        items[name] = await make_item(name=name)
        await add_balance(items[name], grams)
    return items


def _request(code: str, *lines: tuple, reference_id: uuid.UUID | None = None) -> ReservationRequest:
    return ReservationRequest(
        reference=StockReference(origin=StockOrigin.PRODUCTION, id=reference_id or uuid.uuid4(), code=code),
        lines=[ReservationLine(item_id=item.id, quantity=Decimal(quantity)) for item, quantity in lines],
    )


async def _reservations(db_session, company) -> list[StockReservation]:
    result = await db_session.scalars(
        select(StockReservation).where(StockReservation.company_id == company.id).order_by(StockReservation.id)
    )
    return list(result)


async def _ledger_count(db_session) -> int:
    return await db_session.scalar(select(func.count()).select_from(StockMovement))


async def test_reserve_stock_writes_one_active_reservation_per_line(db_session, ctx, company_a, stock, no_commit):
    """Case 01."""
    before = await _ledger_count(db_session)
    request = _request("OP-2026-001", (stock["Tomate"], "45000"), (stock["Cebola"], "3000"))

    await reserve_stock(db_session, ctx, [request])

    rows = await _reservations(db_session, company_a)
    assert {(row.item_id, row.quantity) for row in rows} == {
        (stock["Tomate"].id, Decimal("45000.0000")),
        (stock["Cebola"].id, Decimal("3000.0000")),
    }
    for row in rows:
        assert row.status == "active"
        assert row.origin == "production"
        assert row.reference_id == request.reference.id
        assert row.reference_code == "OP-2026-001"
        assert row.created_by == ctx.user_id
        assert row.settled_at is None
    assert await _ledger_count(db_session) == before


async def test_reserve_stock_refuses_above_the_free_stock(db_session, ctx, company_a, stock, make_reservation):
    """Case 02."""
    await make_reservation(stock["Tomate"], quantity="45000", code="OP-2026-001")

    with pytest.raises(InsufficientFreeStockError) as caught:
        await reserve_stock(db_session, ctx, [_request("OP-2026-002", (stock["Tomate"], "6000"))])

    assert caught.value.shortages == [
        StockShortage(item_id=stock["Tomate"].id, required=Decimal(6000), available=Decimal("5000.0000"))
    ]
    assert len(await _reservations(db_session, company_a)) == 1


async def test_reserve_stock_sums_the_requests_of_one_call(db_session, ctx, company_a, stock):
    """Case 03."""
    with pytest.raises(InsufficientFreeStockError) as caught:
        await reserve_stock(
            db_session,
            ctx,
            [_request("OP-2026-001", (stock["Tomate"], "30000")), _request("OP-2026-002", (stock["Tomate"], "30000"))],
        )

    [shortage] = caught.value.shortages
    assert (shortage.required, shortage.available) == (Decimal(60000), Decimal("50000.0000"))
    assert await _reservations(db_session, company_a) == []


async def test_reserve_stock_of_two_requests_that_fit(db_session, ctx, company_a, stock):
    """Case 04."""
    first = _request("OP-2026-001", (stock["Tomate"], "20000"), (stock["Cebola"], "3000"))
    second = _request("OP-2026-002", (stock["Tomate"], "20000"))

    await reserve_stock(db_session, ctx, [first, second])

    rows = await _reservations(db_session, company_a)
    assert len(rows) == 3
    assert {row.reference_id for row in rows} == {first.reference.id, second.reference.id}


async def test_reserve_stock_lists_every_shortage_by_item_id(db_session, ctx, company_a, stock):
    """Case 05."""
    with pytest.raises(InsufficientFreeStockError) as caught:
        await reserve_stock(
            db_session,
            ctx,
            [
                _request("OP-2026-001", (stock["Tomate"], "1000"), (stock["Cebola"], "9000")),
                _request("OP-2026-002", (stock["Alho"], "2000")),
            ],
        )

    expected = sorted(
        [
            StockShortage(item_id=stock["Cebola"].id, required=Decimal(9000), available=Decimal("8000.0000")),
            StockShortage(item_id=stock["Alho"].id, required=Decimal(2000), available=Decimal("1000.0000")),
        ],
        key=lambda shortage: shortage.item_id,
    )
    assert caught.value.shortages == expected
    assert await _reservations(db_session, company_a) == []


async def test_settled_reservations_do_not_hold_stock(db_session, ctx, company_a, stock, make_reservation):
    """Case 06."""
    await make_reservation(stock["Tomate"], quantity="20000", status="released")
    await make_reservation(stock["Tomate"], quantity="20000", status="consumed")

    await reserve_stock(db_session, ctx, [_request("OP-2026-003", (stock["Tomate"], "50000"))])

    assert len(await _reservations(db_session, company_a)) == 3


async def test_reserve_stock_refuses_a_misuse_of_the_contract(
    db_session, ctx, company_a, company_b, stock, make_item, make_category, make_reservation
):
    """Case 07."""
    used = await make_reservation(stock["Sal"], quantity="1", status="released")
    other_item = await make_item(company_b, category=await make_category(company_b, name="Secos"), name="Tomate")
    tomate = stock["Tomate"]
    invalid = [
        [],
        [_request("OP-2026-001")],
        [_request("OP-2026-001", (tomate, "1000"), (tomate, "1000"))],
        [_request("OP-2026-001", (tomate, "0"))],
        [_request("OP-2026-001", (tomate, "1.5"))],
        [_request("", (tomate, "1000"))],
        [_request("O" * 31, (tomate, "1000"))],
        [_request("OP-2026-001", (tomate, "1000"), reference_id=used.reference_id)],
        [_request("OP-2026-001", (other_item, "1000"))],
        [ReservationRequest(
            reference=StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-001"),
            lines=[ReservationLine(item_id=uuid.uuid4(), quantity=Decimal(1000))],
        )],
    ]

    for requests in invalid:
        with pytest.raises(InventoryContractError):
            await reserve_stock(db_session, ctx, requests)

    assert await _reservations(db_session, company_a) == [used]


async def test_reserve_stock_accepts_an_inactive_item(db_session, ctx, company_a, make_item, add_balance):
    """Case 08 (D5)."""
    item = await make_item(name="Tomate", is_active=False)
    await add_balance(item, 50000)

    await reserve_stock(db_session, ctx, [_request("OP-2026-001", (item, "1000"))])

    assert len(await _reservations(db_session, company_a)) == 1


async def test_release_reservations_settles_the_active_ones_once(db_session, ctx, company_a, stock, make_reservation):
    """Case 09."""
    reference_id = uuid.uuid4()
    first = await make_reservation(stock["Tomate"], quantity="1000", reference_id=reference_id)
    second = await make_reservation(stock["Cebola"], quantity="1000", reference_id=reference_id)

    assert await release_reservations(db_session, ctx, reference_id) == 2
    assert await release_reservations(db_session, ctx, reference_id) == 0

    for row in (first, second):
        await db_session.refresh(row)
        assert row.status == "released"
        assert row.settled_at is not None


async def test_release_reservations_ignores_other_companies(
    db_session, ctx, company_b, make_item, make_category, add_balance, make_reservation
):
    """Case 10."""
    item = await make_item(company_b, category=await make_category(company_b, name="Secos"), name="Tomate")
    await add_balance(item, 5000)
    reservation = await make_reservation(item, quantity="1000")

    assert await release_reservations(db_session, ctx, reservation.reference_id) == 0

    await db_session.refresh(reservation)
    assert reservation.status == "active"


async def test_get_free_stock_reads_balance_and_reservations_in_batch(
    db_session, ctx, company_b, stock, make_item, make_category, make_reservation
):
    """Case 11."""
    await make_reservation(stock["Tomate"], quantity="45000")
    await make_reservation(stock["Tomate"], quantity="3000", status="released")
    other_item = await make_item(company_b, category=await make_category(company_b, name="Secos"), name="Tomate")

    free = await get_free_stock(db_session, ctx, [stock["Tomate"].id, stock["Sal"].id, other_item.id])

    assert free == {
        stock["Tomate"].id: FreeStock(
            item_id=stock["Tomate"].id, balance=Decimal(50000), reserved=Decimal(45000), free=Decimal(5000)
        ),
        stock["Sal"].id: FreeStock(item_id=stock["Sal"].id, balance=Decimal(0), reserved=Decimal(0), free=Decimal(0)),
    }


async def test_get_free_stock_of_nothing_skips_the_database(db_session, ctx, monkeypatch):
    """Case 11: an empty list answers without a query."""

    async def refuse(*args, **kwargs):
        raise AssertionError("no query expected")

    monkeypatch.setattr(db_session, "execute", refuse)
    monkeypatch.setattr(db_session, "scalars", refuse)

    assert await get_free_stock(db_session, ctx, []) == {}
