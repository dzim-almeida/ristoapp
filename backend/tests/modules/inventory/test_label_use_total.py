"""POST /inventory/label-uses as a total write-off (Inventory 38 §10, cases 01 to 08)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLabelUse, StockLot
from tests.modules.inventory.conftest import assert_lot_invariants, error
from tests.modules.inventory.test_label_use_api import (
    URL,
    balances,
    label_lines,
    portioned,  # noqa: F401
    read,
    sauce,  # noqa: F401
    set_status,
    status_of,
    whole,  # noqa: F401
)

pytestmark = pytest.mark.anyio


async def test_a_portion_is_read_whole(client, as_admin, db_session, sauce, portioned):  # noqa: F811
    """Case 01."""
    response = await read(client, as_admin, portioned, 1)

    assert response.status_code == 201, response.text
    [line] = await label_lines(db_session, sauce)
    assert (line.movement_type, line.quantity) == ("label_use", Decimal(-500))
    assert await status_of(db_session, portioned, 1) == "used"
    data = response.json()["data"]
    assert (data["quantity"], data["reversed"], data["can_reverse"]) == ("0.500", False, True)
    assert "remaining_quantity" not in data and "can_return" not in data


async def test_the_pot_is_read_with_its_whole_balance(client, as_admin, db_session, sauce, make_lot):  # noqa: F811
    """Case 02: 3.2 kg left in the pot."""
    pot = await make_lot(sauce, code="OP-2026-087", quantity=3200, cost="0.0128")

    response = await read(client, as_admin, pot)

    assert response.status_code == 201, response.text
    [line] = await label_lines(db_session, sauce)
    assert (line.quantity, line.total_value) == (Decimal(-3200), Decimal("-40.96"))
    assert await balances(db_session, sauce, pot) == (Decimal(0), Decimal(0))
    assert await status_of(db_session, pot, 1) == "used"
    stored = await db_session.scalar(select(StockLabelUse).where(StockLabelUse.lot_id == pot.id))
    assert stored.quantity == Decimal(3200)
    await assert_lot_invariants(db_session, sauce)


@pytest.mark.parametrize("extra", [{"quantity": "1"}, {"corrects_use_id": str(uuid.uuid4())}])
async def test_the_body_takes_no_quantity_nor_correction(client, as_admin, db_session, sauce, whole, extra):  # noqa: F811
    """Case 03."""
    response = await read(client, as_admin, whole, **extra)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert await label_lines(db_session, sauce) == []


async def test_the_refusals_stay(client, as_admin, db_session, sauce, portioned, make_lot):  # noqa: F811
    """Case 04."""
    await read(client, as_admin, portioned, 1)
    await set_status(db_session, portioned, 2, "replaced")
    await set_status(db_session, portioned, 3, "label_pending")
    expired = await make_lot(sauce, code="OP-2026-088", quantity=1000, portions=(2, "500"), expires_in=-1)
    empty = await make_lot(sauce, code="OP-2026-089", quantity=1000)
    (await db_session.get(StockLot, empty.id)).balance = Decimal(0)
    await db_session.flush()

    responses = [await read(client, as_admin, portioned, n) for n in (1, 2, 3)] + [await read(client, as_admin, expired), await read(client, as_admin, empty)]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [
        (409, "LABEL_ALREADY_USED"), (409, "PORTION_REPLACED"), (409, "PORTION_LABEL_PENDING"),
        (409, "LABEL_LOT_EXPIRED"), (409, "LABEL_ALREADY_USED"),
    ]  # fmt: skip


async def test_the_stockist_reads(client, as_stockist, portioned):  # noqa: F811
    """Case 05."""
    assert (await read(client, as_stockist, portioned, 1)).status_code == 201


async def test_the_cook_cannot_read_in_the_app(client, as_cook, db_session, sauce, portioned):  # noqa: F811
    """Case 06."""
    response = await read(client, as_cook, portioned, 1)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert await label_lines(db_session, sauce) == []
    assert await status_of(db_session, portioned, 1) == "stored"


@pytest.mark.parametrize("path", ["return", "leftover"])
async def test_return_and_leftover_are_gone(client, as_admin, portioned, path):  # noqa: F811
    """Case 07."""
    used = (await read(client, as_admin, portioned, 1)).json()["data"]

    response = await client.post(f"{URL}/{used['id']}/{path}", json={}, headers=as_admin)

    assert response.status_code == 404
