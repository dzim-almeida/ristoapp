"""Lot in the manual movements (Transactions 13; decisions 49, 62, 66, 68 and 72)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLot, StockLotAllocation
from tests.modules.inventory.conftest import ADMIN_PASSWORD, assert_lot_invariants, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho Base", kind="semi_prepared", base_unit="ml", unit="l")


@pytest.fixture
async def lots(molho, add_unlotted, make_lot):
    """0.5 L without lot, OP-079 (2 L, expires first) and OP-084 (5 L)."""
    await add_unlotted(molho, 500)
    return {
        "op079": await make_lot(molho, code="OP-2026-079", quantity=2000, expires_in=30),
        "op084": await make_lot(molho, code="OP-2026-084", quantity=5000, expires_in=100),
    }


@pytest.fixture
def move(client, as_admin, molho):
    async def post(movement_type: str, quantity: str, item=None, **fields):
        body = {
            "movement_type": movement_type,
            "item_id": str((item or molho).id),
            "quantity": quantity,
            "unit": "l",
            "reason": "Conferência",
        }
        fields = {key: str(value) if isinstance(value, uuid.UUID) else value for key, value in fields.items()}
        return await client.post(URL, json=body | fields, headers=as_admin)

    return post


async def _allocations(db_session, movement_id) -> list[tuple[str | None, Decimal]]:
    rows = await db_session.execute(
        select(StockLot.code, StockLotAllocation.quantity)
        .select_from(StockLotAllocation)
        .outerjoin(StockLot, StockLot.id == StockLotAllocation.lot_id)
        .where(StockLotAllocation.movement_id == uuid.UUID(str(movement_id)))
    )
    return sorted(((code, quantity) for code, quantity in rows), key=lambda row: (row[0] is not None, row[0] or ""))


async def test_saida_with_lot_takes_only_from_it(db_session, move, molho, lots):
    """Transactions 13 · case 01."""
    response = await move("production_use", "1.5", lot_id=lots["op084"].id)

    assert response.status_code == 201
    assert await _allocations(db_session, response.json()["data"]["id"]) == [("OP-2026-084", Decimal("-1500.0000"))]
    await db_session.refresh(lots["op084"])
    assert lots["op084"].balance == Decimal(3500)
    assert response.json()["data"]["balance_after"] == "6.000"
    await assert_lot_invariants(db_session, molho)


async def test_saida_with_a_lot_out_of_the_pvps_order_is_accepted(move, lots):
    """Transactions 13 · case 02 (D3)."""
    response = await move("production_use", "1", lot_id=lots["op084"].id)

    assert response.status_code == 201


async def test_lot_of_another_item(move, make_item, make_lot, lots):
    """Transactions 13 · case 03."""
    caldo = await make_item(name="Caldo", kind="semi_prepared", base_unit="ml", unit="l")
    other = await make_lot(caldo, code="OP-2026-090", quantity=1000)

    response = await move("production_use", "0.5", lot_id=other.id)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "LOT_ITEM_MISMATCH", "lot_id")


async def test_lot_of_another_company(move, make_item, make_lot, company_b, lots):
    """Transactions 13 · case 04."""
    theirs = await make_item(company_b, name="Molho B", kind="semi_prepared", base_unit="ml", unit="l")
    lot = await make_lot(theirs, code="OP-2026-001", quantity=1000)

    response = await move("production_use", "0.5", lot_id=lot.id)

    assert (response.status_code, error(response)["code"]) == (404, "LOT_NOT_FOUND")


async def test_expired_lot(move, molho, make_lot, lots):
    """Transactions 13 · case 05."""
    old = await make_lot(molho, code="OP-2026-050", quantity=1000, expires_in=-1, produced_ago=80)

    response = await move("production_use", "0.5", lot_id=old.id)

    assert (response.status_code, error(response)["code"], error(response)["message"]) == (
        409,
        "LOT_EXPIRED",
        "Lote vencido: não pode sair por aqui.",
    )


async def test_depleted_lot(db_session, move, lots):
    """Transactions 13 · case 06."""
    await move("production_use", "2", lot_id=lots["op079"].id)

    response = await move("production_use", "0.5", lot_id=lots["op079"].id)

    assert (response.status_code, error(response)["code"]) == (409, "LOT_DEPLETED")


async def test_quantity_above_the_stored_of_the_lot(move, lots):
    """Transactions 13 · case 07."""
    response = await move("production_use", "2.5", lot_id=lots["op079"].id)

    assert (response.status_code, error(response)["code"], error(response)["message"]) == (
        409,
        "INSUFFICIENT_STORED_STOCK",
        "Só 2 L guardados neste lote.",
    )


async def test_saida_with_lot_still_respects_the_free_stock(move, molho, lots, make_reservation):
    """Transactions 13 · case 08."""
    await make_reservation(molho, quantity="6500", code="OP-2026-099")  # 7.5 L − 6.5 L = 1 L free

    response = await move("production_use", "1.5", lot_id=lots["op084"].id)

    assert (response.status_code, error(response)["code"]) == (409, "INSUFFICIENT_FREE_STOCK")


async def test_saida_with_a_lot_whose_stored_was_separated(move, molho, lots, make_separation):
    """Transactions 13 · case 09: OP-079 has 1.5 L separated, 0.5 L stored."""
    await make_separation(molho, lot=lots["op079"], quantity=1500)

    response = await move("production_use", "1", lot_id=lots["op079"].id)

    assert (response.status_code, error(response)["code"], error(response)["message"]) == (
        409,
        "INSUFFICIENT_STORED_STOCK",
        "Só 0,5 L guardados neste lote.",
    )


async def test_positive_adjustment_into_a_lot(db_session, move, molho, lots):
    """Transactions 13 · case 10 (decision 49)."""
    response = await move("stock_adjustment", "0.2", direction="increase", unit_price="1.00", lot_id=lots["op084"].id)

    assert response.status_code == 201
    assert await _allocations(db_session, response.json()["data"]["id"]) == [("OP-2026-084", Decimal("200.0000"))]
    await assert_lot_invariants(db_session, molho)


async def test_positive_adjustment_into_an_expired_lot(db_session, client, as_admin, move, molho, make_lot, lots):
    """Transactions 13 · case 11 (D2)."""
    old = await make_lot(molho, code="OP-2026-050", quantity=1000, expires_in=-1, produced_ago=80)

    response = await move("stock_adjustment", "0.1", direction="increase", unit_price="1.00", lot_id=old.id)

    assert response.status_code == 201
    lot = (await client.get(f"/api/v1/inventory/lots/{old.id}", headers=as_admin)).json()["data"]
    assert (lot["status"], lot["balance"]) == ("expired", "1.100")


async def test_negative_adjustment_with_lot_is_refused(move, lots):
    """Transactions 13 · case 12."""
    response = await move("stock_adjustment", "0.1", direction="decrease", lot_id=lots["op084"].id)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


@pytest.mark.parametrize("movement_type", ["waste", "purchase"])
async def test_waste_and_purchase_with_lot_are_refused(client, as_admin, molho, lots, movement_type):
    """Transactions 13 · case 13."""
    body = {
        "movement_type": movement_type,
        "item_id": str(molho.id),
        "quantity": "0.1",
        "unit": "l",
        "reason": "Conferência",
        "lot_id": str(lots["op084"].id),
    }
    if movement_type == "purchase":
        body["cost"] = {"unit_price": "1.00"}

    response = await client.post(URL, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_raw_item_with_lot(move, make_item, with_cost, lots):
    """Transactions 13 · case 14."""
    raw = await make_item(name="Tomate", base_unit="ml", unit="l")
    await with_cost(raw, 5000, "0.01")

    response = await move("production_use", "1", item=raw, lot_id=lots["op084"].id)

    assert (response.status_code, error(response)["code"]) == (422, "LOT_ITEM_MISMATCH")


async def test_history_brings_the_lots_of_each_line(client, as_admin, move, lots):
    """Transactions 13 · case 15: a Saída of 3 L takes 0.5 L without lot, 2 L of OP-079 and 0.5 L of OP-084."""
    created = (await move("production_use", "3")).json()["data"]

    listed = (await client.get(URL, headers=as_admin)).json()["data"]
    line = next(row for row in listed if row["id"] == created["id"])

    assert [(entry["lot"] and entry["lot"]["code"], entry["quantity"]) for entry in line["lots"]] == [
        (None, "-0.500"),
        ("OP-2026-079", "-2.000"),
        ("OP-2026-084", "-0.500"),
    ]
    assert created["lots"] == line["lots"]


async def test_raw_line_has_no_lots(client, as_admin, make_item, with_cost):
    """Transactions 13 §5: an empty list on a raw item."""
    raw = await make_item(name="Tomate")
    await with_cost(raw, 5000, "0.01")

    response = await client.post(
        URL, json={"movement_type": "production_use", "item_id": str(raw.id), "quantity": "1", "unit": "kg", "reason": "Uso"}, headers=as_admin
    )

    assert response.json()["data"]["lots"] == []


async def test_reversal_of_a_saida_with_lot_goes_back_to_it(client, move, lots, admin_password):
    """Transactions 13 · case 16."""
    created = (await move("production_use", "1", lot_id=lots["op084"].id)).json()["data"]

    response = await client.post(
        f"{URL}/{created['id']}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Lançamento em duplicidade"},
        headers=admin_password["headers"],
    )

    assert response.status_code == 201
    assert [(entry["lot"]["code"], entry["quantity"]) for entry in response.json()["data"]["lots"]] == [("OP-2026-084", "1.000")]
