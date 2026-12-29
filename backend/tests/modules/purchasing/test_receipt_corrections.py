"""Cancel a receipt, correct its value and close the purchase (Purchasing 04 §10, cases 22 to 41)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from src.modules.purchasing.database.model import Purchase, PurchaseReceipt
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import (
    BASE, came, cancel, cancel_receipt, close, correct, created, deliver, fields_of, get, line, line_of,
)  # fmt: skip

pytestmark = pytest.mark.anyio


@pytest.fixture
def manager(admin_password):
    """The admin that knows its password (the others of the fixtures have no usable hash)."""
    return admin_password["headers"]


async def _received(client, as_admin, order_world, *, deliver_tins: bool = False):
    """A placed purchase of 2 kg of flour (and 1 box of cans, pending unless `deliver_tins`) with the flour
    received for R$ 70.00. Returns the purchase as the delivery answered."""
    lines = [line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id))]
    lines.append(line(order_world.tins, "1", None, package_id=str(order_world.box.id), supplier_id=str(order_world.supplier.id)))
    placed = await order_world.place(*lines)
    flour, tins = line_of(placed, "Farinha"), line_of(placed, "Milho em lata")
    received = [came(flour["id"])]
    missed = [tins["id"]]
    if deliver_tins:
        received.append(came(tins["id"], "1", None, "50.00", package_id=str(order_world.box.id)))
        missed = []
    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received, missed=missed)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def _ledger(db_session) -> list[StockMovement]:
    rows = await db_session.scalars(select(StockMovement).where(StockMovement.origin == "purchasing").order_by(StockMovement.entry_number))
    return list(rows)


async def _receipts(db_session) -> list[PurchaseReceipt]:
    return list(await db_session.scalars(select(PurchaseReceipt).order_by(PurchaseReceipt.created_at, PurchaseReceipt.id)))


async def _seed_price_history(db_session, order_world, admin_a) -> None:
    """The starting price of the flour (R$ 32.90/kg) as a history row, as a manual price of the screen leaves it."""
    db_session.add(
        SupplierPriceHistory(
            company_id=order_world.supplier.company_id, created_by=admin_a[0].id, supplier_id=order_world.supplier.id,
            item_id=order_world.flour.id, price=Decimal("0.0329"), source="manual", actor_name="Admin A",
            created_at=datetime.now(UTC) - timedelta(days=1),
        )
    )  # fmt: skip
    await db_session.flush()


async def _link_price(db_session, item) -> Decimal:
    return await db_session.scalar(select(SupplierItem.price).where(SupplierItem.item_id == item.id))


# --- cancel receipt ------------------------------------------------------------------------------


async def test_the_admin_cancels_a_receipt_with_the_password(client, manager, as_admin, db_session, order_world, admin_password):
    """Case 22."""
    purchase = await _received(client, as_admin, order_world)
    flour = line_of(purchase, "Farinha")

    response = await cancel_receipt(client, manager, purchase, flour)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    item = line_of(data, "Farinha")
    assert (item["status"], item["receipt"], item["receipts"][0]["status"], item["cancel_reason"]) == ("cancelled", None, "reversed", "Entrada lançada por engano")
    assert item["receipts"][0]["reversal_movement"]["code"].startswith("MV-")
    assert (data["received_total"], data["active_receipts"]) == ("0.00", 0)
    entry, reversal = await _ledger(db_session)
    assert (reversal.movement_type, reversal.origin, reversal.reference_code, reversal.reversal_of_id) == ("reversal", "purchasing", "CP-0001", entry.id)


async def test_the_stockist_cannot_cancel_a_receipt(client, as_admin, as_stockist, order_world):
    """Case 23."""
    purchase = await _received(client, as_admin, order_world)

    response = await cancel_receipt(client, as_stockist, purchase, line_of(purchase, "Farinha"))

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_the_password_and_the_reason_are_required(client, manager, as_admin, db_session, order_world):
    """Case 24."""
    purchase = await _received(client, as_admin, order_world)
    flour = line_of(purchase, "Farinha")
    url = f"{BASE}/{purchase['id']}/items/{flour['id']}/cancel-receipt"

    no_password = await client.post(url, json={"reason": "Entrada lançada por engano"}, headers=manager)
    wrong = await cancel_receipt(client, manager, purchase, flour, password="Errada@123")
    short = await cancel_receipt(client, manager, purchase, flour, reason="curto")

    assert (no_password.status_code, "password" in fields_of(no_password)) == (422, True)
    assert (wrong.status_code, error(wrong)["code"], error(wrong)["field"]) == (422, "INVALID_PASSWORD", "password")
    assert (short.status_code, "reason" in fields_of(short)) == (422, True)
    assert [receipt.status for receipt in await _receipts(db_session)] == ["active"] and len(await _ledger(db_session)) == 1


async def test_the_price_of_the_supplier_goes_back_when_the_receipt_is_cancelled(client, manager, as_admin, db_session, order_world, admin_a):
    """Case 25."""
    await _seed_price_history(db_session, order_world, admin_a)
    purchase = await _received(client, as_admin, order_world)
    assert await _link_price(db_session, order_world.flour) == Decimal("0.035")

    await cancel_receipt(client, manager, purchase, line_of(purchase, "Farinha"))

    assert await _link_price(db_session, order_world.flour) == Decimal("0.0329")


async def test_a_reversal_without_balance_is_refused_and_records_nothing(client, manager, as_admin, db_session, order_world, add_movement):
    """Case 26: the count already took 1.5 kg of the 2 kg."""
    purchase = await _received(client, as_admin, order_world)
    await add_movement(order_world.flour, movement_type="waste", quantity="-1500", reason="Perda do dia", total_value=Decimal("-52.50"))

    response = await cancel_receipt(client, manager, purchase, line_of(purchase, "Farinha"))

    assert (response.status_code, error(response)["code"]) == (409, "INSUFFICIENT_STOCK")
    assert [receipt.status for receipt in await _receipts(db_session)] == ["active"]
    assert len(await _ledger(db_session)) == 1
    assert line_of((await get(client, as_admin, purchase["id"])).json()["data"], "Farinha")["status"] == "received"


async def test_a_pending_or_a_cancelled_line_has_nothing_to_cancel(client, manager, as_admin, order_world):
    """Case 27."""
    purchase = await _received(client, as_admin, order_world)
    pending, flour = line_of(purchase, "Milho em lata"), line_of(purchase, "Farinha")

    not_received = await cancel_receipt(client, manager, purchase, pending)
    assert (await cancel_receipt(client, manager, purchase, flour)).status_code == 200
    again = await cancel_receipt(client, manager, purchase, flour)

    assert (not_received.status_code, error(not_received)["code"]) == (409, "ITEM_NOT_RECEIVED")
    assert (again.status_code, error(again)["code"]) == (409, "PURCHASE_ITEM_CANCELLED")


async def test_cancelling_the_last_receipt_keeps_a_completed_purchase_completed(client, manager, as_admin, order_world):
    """Case 28: E-02 never takes a completed purchase back, and a placed one with no pending line is completed."""
    purchase = await _received(client, as_admin, order_world, deliver_tins=True)
    assert purchase["status"] == "completed"

    data = (await cancel_receipt(client, manager, purchase, line_of(purchase, "Farinha"))).json()["data"]

    assert (data["status"], data["completed_at"] is not None) == ("completed", True)


# --- correct -------------------------------------------------------------------------------------


async def test_the_correction_replaces_the_receipt_in_the_same_delivery(client, manager, as_admin, db_session, order_world):
    """Case 29."""
    purchase = await _received(client, as_admin, order_world)
    flour = line_of(purchase, "Farinha")

    response = await correct(client, manager, purchase, flour)

    assert response.status_code == 201, response.text
    item = line_of(response.json()["data"], "Farinha")
    old, new = item["receipts"]
    assert (old["status"], new["status"], new["replaces_receipt_id"] == old["id"], new["delivery_id"] == old["delivery_id"]) == ("reversed", "active", True, True)
    assert (item["receipt"]["total_value"], item["status"]) == ("64.00", "received")
    entry, replacement, reversal = await _ledger(db_session)
    assert (entry.movement_type, replacement.movement_type, reversal.movement_type) == ("purchase", "purchase", "reversal")
    assert reversal.reversal_of_id == entry.id


async def test_the_price_of_the_supplier_is_the_corrected_one(client, manager, as_admin, db_session, order_world):
    """Case 30."""
    purchase = await _received(client, as_admin, order_world)

    await correct(client, manager, purchase, line_of(purchase, "Farinha"))

    assert await _link_price(db_session, order_world.flour) == Decimal("0.032")  # R$ 32.00/kg


async def test_correcting_only_the_quantity_keeps_the_price_and_writes_no_history(client, manager, as_admin, db_session, order_world):
    """Case 31: same unit cost (R$ 35.00/kg)."""
    purchase = await _received(client, as_admin, order_world)
    before = await db_session.scalar(select(func.count()).select_from(SupplierPriceHistory))

    response = await correct(client, manager, purchase, line_of(purchase, "Farinha"), quantity="1", total="35.00")

    assert response.status_code == 201
    assert await _link_price(db_session, order_world.flour) == Decimal("0.035")
    assert await db_session.scalar(select(func.count()).select_from(SupplierPriceHistory)) == before


async def test_a_correction_after_the_count_took_part_of_the_stock(client, manager, as_admin, order_world, add_movement):
    """Case 32: 1.5 kg of the 2 kg already went; the new Entrada comes first and covers the reversal."""
    purchase = await _received(client, as_admin, order_world)
    await add_movement(order_world.flour, movement_type="waste", quantity="-1500", reason="Perda do dia", total_value=Decimal("-52.50"))

    response = await correct(client, manager, purchase, line_of(purchase, "Farinha"))

    assert response.status_code == 201, response.text


async def test_a_pending_or_a_cancelled_line_is_not_corrected(client, manager, as_admin, order_world):
    """Case 33."""
    purchase = await _received(client, as_admin, order_world)
    flour, pending = line_of(purchase, "Farinha"), line_of(purchase, "Milho em lata")

    not_received = await correct(client, manager, purchase, pending)
    await cancel_receipt(client, manager, purchase, flour)
    cancelled = await correct(client, manager, purchase, flour)

    assert (not_received.status_code, error(not_received)["code"]) == (409, "ITEM_NOT_RECEIVED")
    assert (cancelled.status_code, error(cancelled)["code"]) == (409, "PURCHASE_ITEM_CANCELLED")


async def test_the_stockist_cannot_correct(client, as_admin, as_stockist, order_world):
    """Case 34."""
    purchase = await _received(client, as_admin, order_world)

    response = await correct(client, as_stockist, purchase, line_of(purchase, "Farinha"))

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_a_completed_purchase_accepts_a_correction(client, manager, as_admin, order_world):
    """Case 35."""
    purchase = await _received(client, as_admin, order_world, deliver_tins=True)

    response = await correct(client, manager, purchase, line_of(purchase, "Farinha"))

    assert response.status_code == 201
    assert response.json()["data"]["status"] == "completed"


async def test_the_purchase_is_cancelled_only_after_the_receipts_are_reversed(client, manager, as_admin, order_world):
    """Case 36."""
    purchase = await _received(client, as_admin, order_world)

    blocked = await cancel(client, as_admin, purchase["id"])
    reversed_ = await cancel_receipt(client, manager, purchase, line_of(purchase, "Farinha"))
    cancelled = await cancel(client, as_admin, purchase["id"])

    assert (blocked.status_code, error(blocked)["code"]) == (409, "PURCHASE_HAS_RECEIPTS")
    assert (reversed_.status_code, cancelled.status_code, cancelled.json()["data"]["status"]) == (200, 200, "cancelled")


async def test_a_failed_correction_records_nothing(client, manager, as_admin, db_session, order_world, add_movement):
    """Case 37: the new Entrada refused (date in the future), and the reversal refused (no balance)."""
    purchase = await _received(client, as_admin, order_world)
    flour = line_of(purchase, "Farinha")
    future = (datetime.now(UTC) + timedelta(days=3)).isoformat()

    refused = await correct(client, manager, purchase, flour, received_at=future)
    await add_movement(order_world.flour, movement_type="waste", quantity="-2000", reason="Perda do dia", total_value=Decimal("-70.00"))
    short = await correct(client, manager, purchase, flour, quantity="1", total="35.00")

    assert (refused.status_code, error(refused)["code"]) == (422, "RECEIVED_AT_IN_FUTURE")
    assert (short.status_code, error(short)["code"]) == (409, "INSUFFICIENT_STOCK")
    assert [receipt.status for receipt in await _receipts(db_session)] == ["active"]
    assert [entry.movement_type for entry in await _ledger(db_session)] == ["purchase"]


# --- close ---------------------------------------------------------------------------------------


async def test_close_cancels_the_pending_lines_of_every_pedido(client, as_admin, order_world, make_item, make_supplier, link_supplier):
    """Case 38."""
    beta = await make_supplier(name="Beta")
    salt, sugar = await make_item(name="Sal"), await make_item(name="Açúcar")
    await link_supplier(beta, salt, Decimal("0.005"))
    placed = await order_world.place(
        line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)),
        line(salt, "1", "kg", supplier_id=str(beta.id)),
        line(sugar, "1", "kg"),
    )
    await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(line_of(placed, "Farinha")["id"])])

    response = await close(client, as_admin, placed, reason="  O resto não vem nesta compra  ")

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["completed_at"] is not None) == ("completed", True)
    cancelled = [each for each in data["items"] if each["status"] == "cancelled"]
    assert {each["item"]["name"] for each in cancelled} == {"Sal", "Açúcar"}
    assert all(each["cancel_reason"] == "O resto não vem nesta compra" and each["cancelled_by_name"] for each in cancelled)
    assert line_of(data, "Farinha")["receipt"] is not None and data["active_receipts"] == 1
    assert {order["supplier"]["name"] if order["supplier"] else None: order["status"] for order in data["orders"]} == {
        "Alvorada": "delivered", "Beta": "cancelled", None: "cancelled",
    }  # fmt: skip


async def test_close_clears_the_missed_delivery_of_a_pending_line(client, as_admin, order_world):
    """Case 39."""
    purchase = await _received(client, as_admin, order_world)
    assert line_of(purchase, "Milho em lata")["missed_delivery"] is not None

    data = (await close(client, as_admin, purchase)).json()["data"]

    tins = line_of(data, "Milho em lata")
    assert (tins["status"], tins["missed_delivery"]) == ("cancelled", None)


async def test_close_without_anything_received(client, as_admin, order_world):
    """Case 40."""
    placed = await order_world.place_default()

    data = (await close(client, as_admin, placed)).json()["data"]

    assert (data["status"], data["received_total"], data["active_receipts"]) == ("completed", "0.00", 0)


async def test_close_refusals(client, as_admin, as_cook, db_session, order_world):
    """Case 41."""
    placed = await order_world.place_default()
    draft = await created(client, as_admin, line(order_world.flour))

    short = await close(client, as_admin, placed, reason="curto 9")
    cook = await close(client, as_cook, placed)
    of_draft = await close(client, as_admin, draft)
    await close(client, as_admin, placed)
    again = await close(client, as_admin, placed)
    await db_session.execute(update(Purchase).where(Purchase.id == uuid.UUID(draft["id"])).values(status="placed", placed_at=datetime.now(UTC), placed_by=(await db_session.scalar(select(Purchase.created_by))), placed_by_name="x", estimated_total=Decimal("1.00")))
    await cancel(client, as_admin, draft["id"])
    of_cancelled = await close(client, as_admin, draft)

    assert short.status_code == 422
    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    for response in (of_draft, again, of_cancelled):
        assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_NOT_PLACED")
