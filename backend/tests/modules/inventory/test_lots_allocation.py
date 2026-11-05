"""Allocation of ledger lines to lots (Inventory 17 §6.5 to §6.9; decisions 44 to 51, 66, 70, 71)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLot, StockLotAllocation, StockMovement
from src.modules.inventory.public import InsufficientFreeStockError, ReservationLine, ReservationRequest, StockOrigin, StockReference, get_free_stock, reserve_stock
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL, assert_lot_invariants, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
async def molho(make_item):
    """A semi-prepared item, base g shown in kg."""
    return await make_item(name="Molho Base", kind="semi_prepared")


@pytest.fixture
def move(client, as_admin, molho):
    async def post(movement_type: str, quantity: str, unit: str = "kg", item=None, headers=None, **fields):
        body = {
            "movement_type": movement_type,
            "item_id": str((item or molho).id),
            "quantity": quantity,
            "unit": unit,
            "reason": "Conferência",
        }
        return await client.post(URL, json=body | fields, headers=headers or as_admin)

    return post


@pytest.fixture
async def pdf_example(molho, add_unlotted, make_lot):
    """PDF §5: 2 kg without lot, OP-079 (5 kg, expires first) and OP-084 (10 kg)."""
    await add_unlotted(molho, 2000)
    op079 = await make_lot(molho, code="OP-2026-079", quantity=5000, expires_in=48)
    op084 = await make_lot(molho, code="OP-2026-084", quantity=10000, expires_in=96)
    return {"op079": op079, "op084": op084}


async def _allocations(db_session, movement_id) -> list[tuple[str | None, Decimal]]:
    """"Sem lote" first, then by code: created_at ties inside the test transaction."""
    rows = await db_session.execute(
        select(StockLot.code, StockLotAllocation.quantity)
        .select_from(StockLotAllocation)
        .outerjoin(StockLot, StockLot.id == StockLotAllocation.lot_id)
        .where(StockLotAllocation.movement_id == uuid.UUID(str(movement_id)))
        .order_by(StockLotAllocation.created_at, StockLotAllocation.id)
    )
    return sorted(((code, quantity) for code, quantity in rows), key=lambda row: (row[0] is not None, row[0] or ""))


async def _balance(db_session, lot) -> Decimal:
    await db_session.refresh(lot)
    return lot.balance


async def test_outgoing_without_lots_is_one_unlotted_allocation(db_session, move, molho, add_unlotted):
    """Inventory 17 · case 01."""
    await add_unlotted(molho, 3000)

    response = await move("production_use", "1")

    assert response.status_code == 201
    assert await _allocations(db_session, response.json()["data"]["id"]) == [(None, Decimal("-1000.0000"))]
    await assert_lot_invariants(db_session, molho)


async def test_pdf_example_unlotted_first_then_by_expiry(db_session, move, molho, pdf_example):
    """Inventory 17 · case 02."""
    response = await move("production_use", "8")

    assert await _allocations(db_session, response.json()["data"]["id"]) == [
        (None, Decimal("-2000.0000")),
        ("OP-2026-079", Decimal("-5000.0000")),
        ("OP-2026-084", Decimal("-1000.0000")),
    ]
    assert await _balance(db_session, pdf_example["op079"]) == 0
    assert await _balance(db_session, pdf_example["op084"]) == Decimal(9000)
    await assert_lot_invariants(db_session, molho)


async def test_same_expiry_the_one_produced_first_leaves_first(db_session, move, molho, make_lot):
    """Inventory 17 · case 03."""
    newer = await make_lot(molho, code="OP-2026-002", quantity=1000, expires_in=48, produced_ago=1)
    older = await make_lot(molho, code="OP-2026-001", quantity=1000, expires_in=48, produced_ago=5)
    older.expires_at = newer.expires_at
    await db_session.flush()

    response = await move("production_use", "0.5")

    assert await _allocations(db_session, response.json()["data"]["id"]) == [("OP-2026-001", Decimal("-500.0000"))]


async def test_outgoing_with_only_expired_on_the_way_is_refused(db_session, move, molho, add_unlotted, make_lot):
    """Inventory 17 · case 04."""
    await add_unlotted(molho, 1000)
    await make_lot(molho, code="OP-2026-001", quantity=2000, expires_in=-1, produced_ago=80)
    before = await db_session.scalar(select(StockMovement.id).where(StockMovement.item_id == molho.id).order_by(StockMovement.entry_number.desc()).limit(1))

    response = await move("production_use", "2")

    assert response.status_code == 409
    assert error(response) | {"details": None} == {
        "code": "EXPIRED_STOCK_ONLY",
        "message": "Só 1 kg válido. 2 kg estão vencidos: descarte antes de usar.",
        "field": "quantity",
        "details": None,
    }
    last = await db_session.scalar(select(StockMovement.id).where(StockMovement.item_id == molho.id).order_by(StockMovement.entry_number.desc()).limit(1))
    assert last == before


async def test_outgoing_above_free_counts_free_without_expired(move, molho, add_unlotted, make_lot, make_reservation):
    """Inventory 17 · case 05: 5 kg = 3 valid + 2 expired, 2 kg reserved; free = 1 kg."""
    await add_unlotted(molho, 3000)
    await make_lot(molho, code="OP-2026-001", quantity=2000, expires_in=-1, produced_ago=80)
    await make_reservation(molho, quantity="2000", code="OP-2026-010")

    response = await move("production_use", "2")

    assert response.status_code == 409
    assert error(response)["code"] == "INSUFFICIENT_FREE_STOCK"
    assert "Livre: 1 kg" in error(response)["message"]


async def test_loss_takes_expired_first_then_unlotted_then_valid(db_session, move, molho, add_unlotted, make_lot):
    """Inventory 17 · case 06."""
    await add_unlotted(molho, 1000)
    await make_lot(molho, code="OP-2026-002", quantity=2000, expires_in=48)
    await make_lot(molho, code="OP-2026-001", quantity=1000, expires_in=-2, produced_ago=80)

    response = await move("waste", "3.5")

    assert await _allocations(db_session, response.json()["data"]["id"]) == [
        (None, Decimal("-1000.0000")),
        ("OP-2026-001", Decimal("-1000.0000")),
        ("OP-2026-002", Decimal("-1500.0000")),
    ]
    await assert_lot_invariants(db_session, molho)


async def test_negative_adjustment_follows_the_loss_order(db_session, move, molho, add_unlotted, make_lot):
    """Inventory 17 · case 07."""
    await add_unlotted(molho, 1000)
    await make_lot(molho, code="OP-2026-001", quantity=1000, expires_in=-2, produced_ago=80)

    response = await move("stock_adjustment", "1.5", direction="decrease")

    assert await _allocations(db_session, response.json()["data"]["id"]) == [
        (None, Decimal("-500.0000")),
        ("OP-2026-001", Decimal("-1000.0000")),
    ]


async def test_positive_adjustment_goes_to_unlotted(db_session, move, molho, make_lot):
    """Inventory 17 · case 08."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=1000)

    response = await move("stock_adjustment", "0.3", direction="increase", unit_price="10.00")

    assert await _allocations(db_session, response.json()["data"]["id"]) == [(None, Decimal("300.0000"))]
    assert await _balance(db_session, lot) == Decimal(1000)
    await assert_lot_invariants(db_session, molho)


async def test_initial_balance_of_a_sub_recipe_goes_to_unlotted(db_session, admin_a, company_a, make_category):
    """Inventory 17 · case 09."""
    from src.modules.inventory.public import SemiPreparedRequest, Unit, create_semi_prepared

    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    info = await create_semi_prepared(
        db_session,
        ctx,
        SemiPreparedRequest(
            name="Caldo", unit=Unit.L, min_stock=Decimal(1), max_stock=Decimal(10), initial_quantity=Decimal(2), unit_cost=Decimal("0.01")
        ),
    )

    line = await db_session.scalar(select(StockMovement).where(StockMovement.item_id == info.id))
    assert await _allocations(db_session, line.id) == [(None, Decimal("2000.0000"))]


async def test_raw_item_gets_no_allocation(db_session, client, as_admin, make_item, add_balance):
    """Inventory 17 · case 10 (D4)."""
    raw = await make_item(name="Tomate")
    await add_balance(raw, 5000, Decimal("0.01"))

    response = await client.post(
        URL,
        json={"movement_type": "production_use", "item_id": str(raw.id), "quantity": "1", "unit": "kg", "reason": "Uso"},
        headers=as_admin,
    )

    assert await _allocations(db_session, response.json()["data"]["id"]) == []


async def test_invariants_hold_after_each_write(db_session, move, molho, pdf_example):
    """Inventory 17 · case 11."""
    for call in (
        move("production_use", "3"),
        move("waste", "1"),
        move("stock_adjustment", "0.5", direction="increase", unit_price="1.00"),
        move("stock_adjustment", "2", direction="decrease"),
        move("production_use", "4"),
    ):
        assert (await call).status_code == 201
        await assert_lot_invariants(db_session, molho)


@pytest.fixture
def reverse(client, admin_password):
    async def post(movement_id):
        return await client.post(
            f"{URL}/{movement_id}/reversal",
            json={"password": ADMIN_PASSWORD, "reason": "Lançamento em duplicidade"},
            headers=admin_password["headers"],
        )

    return post


async def test_reversal_of_an_outgoing_that_touched_two_lots_goes_back_to_both(db_session, move, reverse, molho, pdf_example):
    """Inventory 17 · case 12."""
    outgoing = (await move("production_use", "8")).json()["data"]

    response = await reverse(outgoing["id"])

    assert response.status_code == 201
    assert await _allocations(db_session, response.json()["data"]["id"]) == [
        (None, Decimal("2000.0000")),
        ("OP-2026-079", Decimal("5000.0000")),
        ("OP-2026-084", Decimal("1000.0000")),
    ]
    assert await _balance(db_session, pdf_example["op079"]) == Decimal(5000)
    await assert_lot_invariants(db_session, molho)


async def test_reversal_of_a_loss_returns_to_an_expired_lot_that_stays_expired(
    client, as_admin, db_session, move, reverse, molho, make_lot
):
    """Inventory 17 · case 13."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=1000, expires_in=-1, produced_ago=80)
    loss = (await move("waste", "0.4")).json()["data"]

    await reverse(loss["id"])

    assert await _balance(db_session, lot) == Decimal(1000)
    detail = (await client.get(f"/api/v1/inventory/lots/{lot.id}", headers=as_admin)).json()["data"]
    assert detail["status"] == "expired"


async def test_reversal_returns_to_a_depleted_lot(db_session, move, reverse, molho, make_lot):
    """Inventory 17 · case 14."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=1000)
    outgoing = (await move("production_use", "1")).json()["data"]
    assert await _balance(db_session, lot) == 0

    await reverse(outgoing["id"])

    assert await _balance(db_session, lot) == Decimal(1000)
    await assert_lot_invariants(db_session, molho)


async def test_reversal_of_a_positive_adjustment_whose_balance_left_is_refused(move, reverse, molho, make_lot):
    """Inventory 17 · case 15: the 1 kg went into "Sem lote" and left by the Saída."""
    await make_lot(molho, code="OP-2026-001", quantity=5000)
    adjustment = (await move("stock_adjustment", "1", direction="increase", unit_price="1.00")).json()["data"]
    await move("production_use", "1")  # takes the "Sem lote" first

    response = await reverse(adjustment["id"])

    assert response.status_code == 409
    assert error(response)["code"] == "INSUFFICIENT_STOCK"


async def test_free_stock_leaves_the_expired_out_and_raw_items_unchanged(
    db_session, admin_a, company_a, molho, add_unlotted, make_lot, make_item, add_balance
):
    """Inventory 17 · case 16 (decision 70)."""
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    await add_unlotted(molho, 1000)
    await make_lot(molho, code="OP-2026-001", quantity=2000, expires_in=-1, produced_ago=80)
    raw = await make_item(name="Tomate")
    await add_balance(raw, 3000, Decimal("0.01"))

    free = await get_free_stock(db_session, ctx, [molho.id, raw.id])

    assert (free[molho.id].balance, free[molho.id].expired, free[molho.id].free) == (Decimal(3000), Decimal(2000), Decimal(1000))
    assert (free[raw.id].expired, free[raw.id].free) == (Decimal(0), Decimal(3000))


async def test_a_reservation_never_takes_expired_stock(db_session, admin_a, company_a, molho, add_unlotted, make_lot):
    """Inventory 17 · case 17."""
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    await add_unlotted(molho, 1000)
    await make_lot(molho, code="OP-2026-001", quantity=2000, expires_in=-1, produced_ago=80)
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-050")

    with pytest.raises(InsufficientFreeStockError) as exc_info:
        await reserve_stock(db_session, ctx, [ReservationRequest(reference=reference, lines=[ReservationLine(item_id=molho.id, quantity=Decimal(1500))])])

    assert exc_info.value.shortages[0].available == Decimal(1000)


async def test_item_out_has_unlotted_and_expired_only_for_semi_prepared(
    client, as_admin, molho, add_unlotted, make_lot, make_item
):
    """Inventory 17 · case 18."""
    await add_unlotted(molho, 1500)
    await make_lot(molho, code="OP-2026-001", quantity=2000, expires_in=-1, produced_ago=80)
    await make_lot(molho, code="OP-2026-002", quantity=1000)
    raw = await make_item(name="Tomate")

    semi = (await client.get(f"{ITEMS_URL}/{molho.id}", headers=as_admin)).json()["data"]
    plain = (await client.get(f"{ITEMS_URL}/{raw.id}", headers=as_admin)).json()["data"]

    assert (semi["stock"], semi["unlotted_quantity"], semi["expired_quantity"], semi["free_quantity"]) == (
        "4.500",
        "1.500",
        "2.000",
        "2.500",
    )
    assert (plain["unlotted_quantity"], plain["expired_quantity"]) == (None, None)
