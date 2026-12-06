"""Saída, Perda and Ajuste of a semi-prepared item touch only the "Sem lote" (Inventory 40 §10, cases 09 to 14; count decision 152)."""

from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLotAllocation, StockLotPortion, StockMovement
from tests.modules.inventory.conftest import assert_lot_invariants, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")


def manual(client, headers, item, movement_type: str, quantity: str = "0.5", unit: str = "l", **fields):
    body = {"movement_type": movement_type, "item_id": str(item.id), "quantity": quantity, "unit": unit}
    return client.post(URL, json=body | fields, headers=headers)


async def last_line(session, item) -> StockMovement:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number.desc()).limit(1)
    return await session.scalar(stmt)


async def allocations(session, movement) -> list[tuple]:
    rows = await session.scalars(select(StockLotAllocation).where(StockLotAllocation.movement_id == movement.id))
    return [(row.lot_id, row.quantity) for row in rows]


async def test_a_loss_leaves_the_unlotted_only(client, as_admin, db_session, molho, add_unlotted, make_lot):
    """Case 09: 1 l without a lot; a Perda of 0,5 l."""
    await add_unlotted(molho, 1000)
    lot = await make_lot(molho, code="OP-2026-300", quantity=5000, portions=(10, "500"))

    response = await manual(client, as_admin, molho, "waste", reason="Estragou na câmara")

    assert response.status_code == 201, response.text
    line = await last_line(db_session, molho)
    assert (line.movement_type, line.quantity) == ("waste", Decimal(-500))
    assert await allocations(db_session, line) == [(None, Decimal(-500))]
    await db_session.refresh(lot)
    assert lot.balance == Decimal(5000)
    await assert_lot_invariants(db_session, molho)


async def test_the_lots_do_not_cover_a_manual_exit(client, as_admin, db_session, molho, add_unlotted, make_lot):
    """Case 10: 0,2 l without a lot and a lot of 5 l; a Saída of 1 l."""
    await add_unlotted(molho, 200)
    lot = await make_lot(molho, code="OP-2026-301", quantity=5000)

    response = await manual(client, as_admin, molho, "production_use", "1", reason="Requisição da cozinha")

    assert (response.status_code, error(response)["code"]) == (409, "SEMI_LOT_MANUAL_NOT_ALLOWED")
    assert error(response)["message"] == "Semi-preparado com lote só sai pela etiqueta, pela perda do lote ou pela contagem."
    assert (await last_line(db_session, molho)).movement_type == "production_output"
    await db_session.refresh(lot)
    assert lot.balance == Decimal(5000)


async def test_a_positive_adjustment_enters_the_unlotted(client, as_admin, db_session, molho, add_unlotted):
    """Case 11."""
    await add_unlotted(molho, 200)

    response = await manual(
        client, as_admin, molho, "stock_adjustment", "1", direction="increase", unit_price="12.00", reason="Sobra na contagem"
    )

    assert response.status_code == 201, response.text
    line = await last_line(db_session, molho)
    assert (line.quantity, await allocations(db_session, line)) == (Decimal(1000), [(None, Decimal(1000))])


async def test_a_lot_in_the_body_is_refused(client, as_admin, db_session, molho, add_unlotted, make_lot):
    """Case 12."""
    await add_unlotted(molho, 1000)
    lot = await make_lot(molho, code="OP-2026-302", quantity=2000)

    response = await manual(client, as_admin, molho, "waste", reason="Estragou na câmara", lot_id=str(lot.id))

    assert response.status_code == 422, response.text


async def test_a_portioned_lot_keeps_the_sum_of_its_labels(client, as_admin, db_session, molho, add_unlotted, make_lot):
    """Case 13: after the Perda of case 09."""
    await add_unlotted(molho, 1000)
    lot = await make_lot(molho, code="OP-2026-303", quantity=5000, portions=(10, "500"))
    await manual(client, as_admin, molho, "waste", reason="Estragou na câmara")

    await db_session.refresh(lot)
    stored = [p.quantity for p in await db_session.scalars(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.status == "stored"))]
    assert lot.balance == sum(stored, Decimal(0))


async def test_a_purchase_of_a_semi_prepared_item_is_refused(client, as_admin, molho):
    """Case 14."""
    response = await manual(client, as_admin, molho, "purchase", "1", cost={"unit_price": "12.00"})

    assert (response.status_code, error(response)["code"]) == (409, "SEMI_PREPARED_PURCHASE_NOT_ALLOWED")
