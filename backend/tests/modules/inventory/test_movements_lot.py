"""The lots of each line in the history (Transactions 13; decision 72). The lot chosen in a manual
movement left with the manual movements (Inventory 29)."""

from decimal import Decimal

import pytest

from src.modules.inventory.database.model import StockLot
from src.modules.inventory.services import lots as lot_service

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


async def test_history_brings_the_lots_of_each_line(client, as_admin, db_session, count_ctx, make_item, add_unlotted, add_movement, make_lot):
    """Transactions 13 · case 15: 0.5 L without lot, 2 L of OP-079 and 0.5 L of OP-084, in that order."""
    sauce = await make_item(name="Molho Base", kind="semi_prepared", base_unit="ml", unit="l")
    await add_unlotted(sauce, 500)
    first = await make_lot(sauce, code="OP-2026-079", quantity=2000, expires_in=30)
    second = await make_lot(sauce, code="OP-2026-084", quantity=5000, expires_in=100)
    line = await add_movement(sauce, movement_type="waste", quantity="-3000", input_unit="ml", reason="Antes")
    parts = [(await db_session.get(StockLot, second.id), Decimal(-500)), (None, Decimal(-500)), (first, Decimal(-2000))]
    await lot_service.write_parts(db_session, count_ctx, line, parts)

    listed = (await client.get(URL, headers=as_admin)).json()["data"]

    row = next(row for row in listed if row["id"] == str(line.id))
    assert [(entry["lot"] and entry["lot"]["code"], entry["quantity"]) for entry in row["lots"]] == [
        (None, "-0.500"),
        ("OP-2026-079", "-2.000"),
        ("OP-2026-084", "-0.500"),
    ]


async def test_raw_line_has_no_lots(client, as_admin, make_item):
    """Transactions 13 §5: an empty list on a raw item."""
    raw = await make_item(name="Tomate")

    response = await client.post(
        URL,
        json={"movement_type": "purchase", "item_id": str(raw.id), "quantity": "1", "unit": "kg", "cost": {"unit_price": "8"}},
        headers=as_admin,
    )

    assert response.json()["data"]["lots"] == []


async def test_a_purchase_takes_no_lot(client, as_admin, make_item, make_lot):
    """Inventory 29: the field is gone from every body."""
    raw = await make_item(name="Tomate")
    lot = await make_lot(await make_item(name="Molho", kind="semi_prepared"), code="OP-2026-079")
    body = {"movement_type": "purchase", "item_id": str(raw.id), "quantity": "1", "unit": "kg", "cost": {"unit_price": "8"}}

    response = await client.post(URL, json=body | {"lot_id": str(lot.id)}, headers=as_admin)

    assert response.status_code == 422
