"""Manual movements only touch the stored part (Inventory 18 §6.6; decision 62)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockLot, StockLotAllocation
from src.modules.inventory.public import get_free_stock
from tests.modules.inventory.conftest import ITEMS_URL, assert_lot_invariants, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
async def scene(molho_with_lot):
    return molho_with_lot


@pytest.fixture
async def molho_with_lot(make_item, make_lot, make_separation):
    """Molho: OP-084 with 10 L (5 portions of 2 L), portions 1 and 2 separated (4 L)."""
    molho = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    lot = await make_lot(molho, code="OP-2026-084", quantity=10000, portions=(5, "2000"))
    await make_separation(molho, lot=lot, number=1, quantity=2000)
    await make_separation(molho, lot=lot, number=2, quantity=2000)
    return {"molho": molho, "lot": lot}


@pytest.fixture
def move(client, as_admin, scene):
    async def post(movement_type: str, quantity: str, **fields):
        body = {"movement_type": movement_type, "item_id": str(scene["molho"].id), "quantity": quantity, "unit": "l", "reason": "Conferência"}
        return await client.post(URL, json=body | fields, headers=as_admin)

    return post


@pytest.mark.parametrize(
    ("movement_type", "fields"),
    [("production_use", {}), ("waste", {}), ("stock_adjustment", {"direction": "decrease"})],
)
async def test_manual_outgoing_above_the_stored_is_refused(move, movement_type, fields):
    """Inventory 18 · cases 29 to 31."""
    response = await move(movement_type, "7", **fields)

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["message"]) == (
        "SEPARATED_STOCK_LOCKED",
        "4 L separados. Devolva ou registre a perda na tela de Separação.",
    )


async def test_outgoing_within_the_stored_does_not_touch_the_separated(db_session, client, as_admin, move, scene):
    """Inventory 18 · case 32."""
    response = await move("production_use", "6")

    assert response.status_code == 201
    lot = (await client.get(f"/api/v1/inventory/lots/{scene['lot'].id}", headers=as_admin)).json()["data"]
    assert (lot["balance"], lot["separated_quantity"], lot["stored_quantity"]) == ("4.000", "4.000", "0.000")
    await assert_lot_invariants(db_session, scene["molho"])


async def test_free_for_a_saida_counts_the_separated_against_the_reservations(client, as_admin, move, scene, make_reservation):
    """Inventory 18 · case 33: stored 6 L, separated 4 L, reserved 5 L → free = 6 − max(5 − 4, 0) = 5 L."""
    await make_reservation(scene["molho"], quantity="5000", code="OP-2026-091")

    above = await move("production_use", "5.5")
    item = (await client.get(f"{ITEMS_URL}/{scene['molho'].id}", headers=as_admin)).json()["data"]

    assert (above.status_code, error(above)["code"]) == (409, "INSUFFICIENT_FREE_STOCK")
    assert "Livre: 5 L" in error(above)["message"]
    assert item["free_quantity"] == "5.000"
    assert (await move("production_use", "5")).status_code == 201


async def test_free_stock_of_the_opening_does_not_take_the_separated_off(db_session, admin_a, company_a, scene):
    """Inventory 18 · case 34: the separated part exists for the orders (decision 59)."""
    ctx = SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")

    free = await get_free_stock(db_session, ctx, [scene["molho"].id])

    assert free[scene["molho"].id].free == Decimal(10000)


async def test_item_out_and_lot_out_show_separated_and_stored(client, as_admin, scene):
    """Inventory 18 · case 35."""
    item = (await client.get(f"{ITEMS_URL}/{scene['molho'].id}", headers=as_admin)).json()["data"]
    lot = (await client.get(f"/api/v1/inventory/lots/{scene['lot'].id}", headers=as_admin)).json()["data"]
    listed = (await client.get("/api/v1/inventory/lots", headers=as_admin)).json()["data"][0]

    assert (item["separated_quantity"], item["stock"]) == ("4.000", "10.000")
    assert (lot["separated_quantity"], lot["stored_quantity"]) == ("4.000", "6.000")
    assert listed["separated_quantity"] == "4.000"
