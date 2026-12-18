"""Discard, confirm and cancel a purchase (Purchasing 02 §10, cases 31 to 46)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.supplier_model import Supplier, SupplierItem
from src.modules.purchasing.database.model import Purchase, PurchaseItem
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE, cancel, confirm, created, get, line, patch

pytestmark = pytest.mark.anyio

STAMP = {"expected_updated_at": "2026-01-01T00:00:00Z"}


async def _count(db_session, model) -> int:
    return await db_session.scalar(select(func.count()).select_from(model))


@pytest.fixture
async def supplied(make_item, make_supplier, link_supplier):
    """Three items (two with a priced supplier, one with nothing) and the supplier of the first two."""
    flour, sugar, salt = [await make_item(name=name) for name in ("Farinha", "Açúcar", "Sal")]
    alvorada = await make_supplier(name="Alvorada")
    await link_supplier(alvorada, flour, Decimal("0.0329"))  # R$ 32.90/kg
    await link_supplier(alvorada, sugar, Decimal("0.0100"))  # R$ 10.00/kg
    return {"flour": flour, "sugar": sugar, "salt": salt, "supplier": alvorada}


def _lines(world) -> list[dict]:
    supplier = str(world["supplier"].id)
    return [
        line(world["flour"], "2", supplier_id=supplier),
        line(world["sugar"], "3", supplier_id=supplier),
        line(world["salt"], "1"),
    ]


# --- discard -------------------------------------------------------------------------------------


async def test_a_draft_has_no_deadline(client, as_admin, db_session, supplied):
    """Case 31."""
    data = await created(client, as_admin, *_lines(supplied))
    old = datetime.now(UTC) - timedelta(days=30)
    await db_session.execute(update(Purchase).values(created_at=old, updated_at=old))

    shown = (await get(client, as_admin, data["id"])).json()["data"]
    edited = await patch(client, as_admin, shown, name="Retomada")
    placed = await confirm(client, as_admin, edited.json()["data"])

    assert shown["status"] == "draft"
    assert (edited.status_code, placed.status_code) == (200, 200)


async def test_discard_erases_the_draft_and_its_lines(client, as_admin, db_session, supplied):
    """Case 32."""
    data = await created(client, as_admin, *_lines(supplied))

    response = await client.delete(f"{BASE}/{data['id']}", headers=as_admin)

    assert response.status_code == 204 and response.content == b""
    assert (await _count(db_session, Purchase), await _count(db_session, PurchaseItem)) == (0, 0)
    missing = await get(client, as_admin, data["id"])
    assert (missing.status_code, error(missing)["code"]) == (404, "PURCHASE_NOT_FOUND")


@pytest.mark.parametrize("state", ["placed", "completed", "cancelled"])
async def test_only_a_draft_is_discarded(client, as_admin, db_session, make_purchase, admin_a, state):
    """Case 33."""
    now = datetime.now(UTC)
    placed = {"placed_at": now, "placed_by": admin_a[0].id, "placed_by_name": "Admin A", "estimated_total": Decimal("10.00")}
    columns = {
        "placed": placed,
        "completed": placed | {"completed_at": now},
        "cancelled": {"cancelled_at": now, "cancelled_by": admin_a[0].id, "cancelled_by_name": "Admin A", "cancel_reason": "Compra errada"},
    }[state]
    purchase = await make_purchase(status=state, **columns)

    response = await client.delete(f"{BASE}/{purchase.id}", headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_NOT_DRAFT")
    assert await _count(db_session, Purchase) == 1


async def test_the_number_of_a_discarded_draft_does_not_come_back(client, as_admin):
    """Case 34."""
    await created(client, as_admin)
    await created(client, as_admin)
    third = await created(client, as_admin)
    assert third["code"] == "CP-0003"
    await client.delete(f"{BASE}/{third['id']}", headers=as_admin)

    assert (await created(client, as_admin))["code"] == "CP-0004"


async def test_a_draft_is_not_cancelled(client, as_admin):
    """Case 35."""
    data = await created(client, as_admin)

    response = await cancel(client, as_admin, data["id"])

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_IS_DRAFT")


async def test_discard_by_the_cook_and_of_another_company(client, as_cook, as_admin_b, as_admin):
    """Case 36."""
    mine = await created(client, as_admin)
    other = await created(client, as_admin_b)

    cook = await client.delete(f"{BASE}/{mine['id']}", headers=as_cook)
    foreign = await client.delete(f"{BASE}/{other['id']}", headers=as_admin)

    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (foreign.status_code, error(foreign)["code"]) == (404, "PURCHASE_NOT_FOUND")


# --- confirm -------------------------------------------------------------------------------------


async def test_confirm_freezes_the_lines_and_the_total(client, as_admin, supplied, admin_a):
    """Case 37: R$ 65.80 + R$ 30.00 and a line without a price."""
    data = await created(client, as_admin, *_lines(supplied))

    response = await confirm(client, as_admin, data)

    assert response.status_code == 200
    placed = response.json()["data"]
    assert (placed["status"], placed["estimated_total"], placed["items_without_price"]) == ("placed", "95.80", 1)
    assert (placed["placed_by_name"], placed["placed_at"] is not None) == (admin_a[0].name, True)
    assert len(placed["orders"]) == 2  # Alvorada and "Sem fornecedor"


async def test_confirm_without_lines_is_refused(client, as_admin):
    """Case 38."""
    data = await created(client, as_admin)

    response = await confirm(client, as_admin, data)

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_EMPTY")


async def test_confirm_checks_the_lines_again(client, as_admin, db_session, supplied):
    """Case 39: the supplier was unlinked after the last edit."""
    data = await created(client, as_admin, *_lines(supplied))
    await db_session.execute(
        SupplierItem.__table__.delete().where(SupplierItem.item_id == supplied["flour"].id)
    )

    response = await confirm(client, as_admin, data)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("SUPPLIER_NOT_LINKED", "items.0.supplier_id")
    assert (await get(client, as_admin, data["id"])).json()["data"]["status"] == "draft"


async def test_confirm_takes_the_price_of_now(client, as_admin, db_session, supplied):
    """Case 40."""
    data = await created(client, as_admin, *_lines(supplied))
    await db_session.execute(
        update(SupplierItem).where(SupplierItem.item_id == supplied["flour"].id).values(price=Decimal("0.0400"))
    )

    placed = (await confirm(client, as_admin, data)).json()["data"]

    assert placed["items"][0]["reference_price"] == "40.0000"
    assert placed["estimated_total"] == "110.00"  # 80.00 + 30.00


async def test_a_placed_purchase_does_not_follow_the_registry(client, as_admin, db_session, supplied):
    """Case 41 (T-02)."""
    data = await created(client, as_admin, *_lines(supplied))
    placed = (await confirm(client, as_admin, data)).json()["data"]
    flour = supplied["flour"]
    flour.name, flour.normalized_name = "Farinha integral", "farinha integral"
    await db_session.execute(update(SupplierItem).values(price=Decimal("0.0900")))
    await db_session.execute(update(Supplier).values(name="Outro nome", normalized_name="outro nome"))
    await db_session.flush()

    again = (await get(client, as_admin, data["id"])).json()["data"]

    assert [item["item"]["name"] for item in again["items"]] == [item["item"]["name"] for item in placed["items"]]
    assert again["estimated_total"] == placed["estimated_total"] == "95.80"
    assert again["items"][0]["reference_price"] == "32.9000"
    assert again["orders"][0]["supplier"]["name"] == placed["orders"][0]["supplier"]["name"] == "Alvorada"


async def test_confirm_twice(client, as_admin, supplied):
    """Case 42."""
    placed = (await confirm(client, as_admin, await created(client, as_admin, *_lines(supplied)))).json()["data"]

    response = await confirm(client, as_admin, placed)

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_NOT_DRAFT")


# --- cancel --------------------------------------------------------------------------------------


@pytest.mark.parametrize("complete", [False, True])
async def test_cancel_a_placed_or_completed_purchase(client, as_admin, db_session, supplied, admin_a, complete):
    """Case 43: the reason comes without the spaces at the ends."""
    placed = (await confirm(client, as_admin, await created(client, as_admin, *_lines(supplied)))).json()["data"]
    if complete:
        await db_session.execute(update(Purchase).values(status="completed", completed_at=datetime.now(UTC)))

    response = await cancel(client, as_admin, placed["id"], "   Compra feita por engano   ")

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["status"], data["cancel_reason"], data["cancelled_by_name"]) == ("cancelled", "Compra feita por engano", admin_a[0].name)
    assert data["cancelled_at"] is not None


async def test_the_reason_needs_ten_characters_after_the_strip(client, as_admin, supplied):
    """Case 44."""
    placed = (await confirm(client, as_admin, await created(client, as_admin, *_lines(supplied)))).json()["data"]

    response = await cancel(client, as_admin, placed["id"], "  curto 9  ")

    assert response.status_code == 422


async def test_cancel_twice(client, as_admin, supplied):
    """Case 45."""
    placed = (await confirm(client, as_admin, await created(client, as_admin, *_lines(supplied)))).json()["data"]
    await cancel(client, as_admin, placed["id"])

    response = await cancel(client, as_admin, placed["id"])

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_ALREADY_CANCELLED")


async def test_cancel_with_an_active_receipt_is_refused(
    client, as_admin, db_session, supplied, make_delivery, make_receipt, add_movement
):
    """Case 46: the receipt is built straight in the database until Purchasing 04."""
    placed = (await confirm(client, as_admin, await created(client, as_admin, *_lines(supplied)))).json()["data"]
    purchase = await db_session.get(Purchase, uuid.UUID(placed["id"]))
    [first, *_] = (await db_session.scalars(select(PurchaseItem).order_by(PurchaseItem.position))).all()
    delivery = await make_delivery(purchase)
    entrada = await add_movement(supplied["flour"], movement_type="purchase", quantity="2000", total_value=Decimal("70.00"))
    await make_receipt(first, delivery, movement=entrada)

    response = await cancel(client, as_admin, placed["id"])

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_HAS_RECEIPTS")
