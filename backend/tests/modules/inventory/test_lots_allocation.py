"""Allocation of ledger lines to lots (Inventory 17 §6.5 to §6.9; decisions 44 to 51, 66, 70, 71)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLot, StockLotAllocation, StockMovement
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


async def test_initial_balance_of_a_sub_recipe_goes_to_unlotted(db_session, admin_a, company_a, make_category):
    """Inventory 17 · case 09."""
    from src.modules.inventory.public import SemiPreparedRequest, Unit, create_semi_prepared

    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")
    info = await create_semi_prepared(
        db_session,
        ctx,
        SemiPreparedRequest(
            name="Caldo", unit=Unit.L, min_stock=Decimal(1), max_stock=Decimal(10), initial_quantity=Decimal(2), unit_cost=Decimal("0.01"),
            category_name="Bases",
        ),
    )

    line = await db_session.scalar(select(StockMovement).where(StockMovement.item_id == info.id))
    assert await _allocations(db_session, line.id) == [(None, Decimal("2000.0000"))]


@pytest.fixture
def reverse(client, admin_password):
    async def post(movement_id):
        return await client.post(
            f"{URL}/{movement_id}/reversal",
            json={"password": ADMIN_PASSWORD, "reason": "Lançamento em duplicidade"},
            headers=admin_password["headers"],
        )

    return post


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

    assert (semi["stock"], semi["unlotted_quantity"], semi["expired_quantity"]) == ("4.500", "1.500", "2.000")
    assert "free_quantity" not in semi  # Stock-Count 22
    assert (plain["unlotted_quantity"], plain["expired_quantity"]) == (None, None)
