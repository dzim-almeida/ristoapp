"""Transactions 15: the device that wrote a ledger line or an audit entry."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select, text, update

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import AuditAction, AuditEntityType, InventoryAuditLog, StockMovement
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.services import audit, ledger
from tests.modules.inventory.conftest import ADMIN_PASSWORD

pytestmark = pytest.mark.anyio

DEVICE_ID = uuid.UUID("0b8f4c2e-6a1d-4f7e-9c3b-2d5e8a7f1c90")


def _ctx(user, company) -> SecurityContext:
    return SecurityContext(user_id=user.id, company_id=company.id, role=CompanyRole.COOK, name=user.name)


def _purchase(item) -> StockMovement:
    return StockMovement(
        item_id=item.id,
        movement_type="purchase",
        input_quantity=Decimal(1),
        input_unit=Unit.KG,
        applied_factor=Decimal(1000),
        quantity=Decimal(1000),
        total_value=Decimal(10),
        unit_cost=Decimal("0.01"),
        average_cost_after=Decimal("0.01"),
    )


async def test_append_with_device_writes_the_uuid_text(db_session, make_item, cook_a, company_a):
    """Transactions 15 · case 1."""
    item = await make_item(name="Arroz")

    line = await ledger.append(db_session, _ctx(cook_a[0], company_a), _purchase(item), device_id=DEVICE_ID)

    assert line.device_id == str(DEVICE_ID)
    stored = await db_session.scalar(select(StockMovement.device_id).where(StockMovement.id == line.id))
    assert stored == "0b8f4c2e-6a1d-4f7e-9c3b-2d5e8a7f1c90"


async def test_append_without_device_leaves_it_empty(db_session, make_item, cook_a, company_a):
    """Transactions 15 · case 2."""
    item = await make_item(name="Feijão")

    line = await ledger.append(db_session, _ctx(cook_a[0], company_a), _purchase(item))

    assert line.device_id is None


async def test_audit_record_with_device_writes_it(db_session, make_item, cook_a, company_a):
    """Transactions 15 · case 3."""
    item = await make_item(name="Sal")

    for device_id in (DEVICE_ID, None):
        await audit.record(
            db_session,
            _ctx(cook_a[0], company_a),
            entity_type=AuditEntityType.ITEM,
            entity_id=item.id,
            item_id=item.id,
            entity_name=item.name,
            action=AuditAction.UPDATE,
            changes=None,
            device_id=device_id,
        )

    rows = await db_session.scalars(
        select(InventoryAuditLog.device_id).where(InventoryAuditLog.entity_id == item.id, InventoryAuditLog.action == AuditAction.UPDATE)
    )
    assert sorted(rows, key=lambda value: value or "") == [None, str(DEVICE_ID)]


async def test_reversal_of_a_device_line_does_not_inherit_the_device(client, db_session, make_item, add_balance, admin_password):
    """Transactions 15 · case 4: the reversal gets the device of who reverses (the app: none)."""
    item = await make_item(name="Filé")
    await add_balance(item, 45500, Decimal("0.0899"))
    headers = admin_password["headers"]
    body = {"movement_type": "purchase", "item_id": str(item.id), "quantity": "1", "unit": "kg", "cost": {"total_value": "90.00"}}
    purchase = (await client.post("/api/v1/inventory/movements", json=body, headers=headers)).json()["data"]
    # As if a device had written it: the ledger is append-only, so the trigger is off only
    # inside the test transaction (as purge_company does)
    await db_session.execute(text("ALTER TABLE stock_movements DISABLE TRIGGER USER"))
    await db_session.execute(
        update(StockMovement).where(StockMovement.id == uuid.UUID(purchase["id"])).values(device_id=str(DEVICE_ID))
    )
    await db_session.execute(text("ALTER TABLE stock_movements ENABLE TRIGGER USER"))

    response = await client.post(
        f"/api/v1/inventory/movements/{purchase['id']}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Lançado no insumo errado."},
        headers=headers,
    )

    assert response.status_code == 201, response.text
    reversal = await db_session.scalar(select(StockMovement).where(StockMovement.id == uuid.UUID(response.json()["data"]["id"])))
    assert reversal.reversal_of_id == uuid.UUID(purchase["id"])
    assert reversal.device_id is None
