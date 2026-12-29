"""Stock-Count 22 §10: the reservations and the separations left the inventory (cases 1 to 5)."""

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import StockLotPortion
from tests.modules.inventory.conftest import ITEMS_URL

pytestmark = pytest.mark.anyio

LOTS_URL = "/api/v1/inventory/lots"
GONE_ITEM_KEYS = {"reserved_quantity", "free_quantity", "reservations", "unlotted_stored_quantity", "separated_quantity"}


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")


async def test_the_tables_are_gone(db_session):
    """Case 1."""
    names = set(
        await db_session.scalars(
            text("SELECT table_name FROM information_schema.tables WHERE table_schema = current_schema()")
        )
    )

    assert "stock_lots" in names
    assert not names & {"stock_reservations", "stock_separations"}


async def test_the_portion_check_refuses_separated(db_session, molho, make_lot):
    """Case 2."""
    lot = await make_lot(molho, code="OP-2026-001", quantity=4000, portions=(2, "2000"))
    portion = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 1))

    with pytest.raises(IntegrityError, match="ck_stock_lot_portions_status_valid"):
        async with db_session.begin_nested():
            portion.status = "separated"
            await db_session.flush()


async def test_the_semi_prepared_item_has_no_reservation_fields(client, as_admin, molho, add_unlotted, make_lot):
    """Case 3."""
    await add_unlotted(molho, 500)
    await make_lot(molho, code="OP-2026-002", quantity=1000, expires_in=-1)

    item = (await client.get(f"{ITEMS_URL}/{molho.id}", headers=as_admin)).json()["data"]
    listed = (await client.get(ITEMS_URL, headers=as_admin)).json()["data"]

    assert not GONE_ITEM_KEYS & set(item)
    assert not GONE_ITEM_KEYS & {key for row in listed for key in row}
    assert (item["unlotted_quantity"], item["expired_quantity"]) == ("0.500", "1.000")


async def test_the_lots_have_no_separated_nor_stored_quantity(client, as_admin, as_cook, molho, make_lot):
    """Case 4."""
    lot = await make_lot(molho, code="OP-2026-003", quantity=4000, portions=(2, "2000"))

    for headers in (as_admin, as_cook):
        rows = (await client.get(LOTS_URL, headers=headers)).json()["data"]
        detail = (await client.get(f"{LOTS_URL}/{lot.id}", headers=headers)).json()["data"]
        assert rows and all("separated_quantity" not in row for row in rows)
        assert not {"stored_quantity", "separated_quantity"} & set(detail)


@pytest.mark.parametrize("method", ["get", "post"])
async def test_the_separation_routes_are_gone(client, as_admin, method):
    """Case 5."""
    response = await client.request(method.upper(), "/api/v1/inventory/separations", json=None, headers=as_admin)

    assert response.status_code == 404
    assert (await client.get("/api/v1/inventory/separations/summary", headers=as_admin)).status_code == 404
