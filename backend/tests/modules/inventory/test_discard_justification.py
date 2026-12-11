"""The discard of an expired lot asks for a justification (Inventory 39 §10, cases 23 to 26; count decision 163)."""

from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockMovement
from tests.modules.inventory.conftest import ADMIN_PASSWORD, error

pytestmark = pytest.mark.anyio

JUSTIFICATION = "Passou da validade na câmara"


@pytest.fixture
async def expired(make_item, make_lot):
    item = await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")
    return item, await make_lot(item, code="OP-2026-070", quantity=2000, expires_in=-3, produced_ago=80)


def url(lot) -> str:
    return f"/api/v1/inventory/lots/{lot.id}/discard"


async def test_the_discard_keeps_the_justification(client, as_admin, db_session, expired):
    """Case 23."""
    item, lot = expired

    response = await client.post(url(lot), json={"justification": JUSTIFICATION}, headers=as_admin)

    assert response.status_code == 200, response.text
    waste = await db_session.scalar(
        select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "waste")
    )
    assert (waste.quantity, waste.reason, waste.notes) == (Decimal(-2000), "Validade vencida", JUSTIFICATION)


@pytest.mark.parametrize("body", [None, {}, {"justification": "curta"}, {"justification": "x" * 9}])
async def test_the_justification_is_required(client, as_admin, expired, body):
    """Case 24."""
    _, lot = expired

    response = await client.post(url(lot), json=body, headers=as_admin)

    assert response.status_code == 422, response.text


async def test_the_discard_is_not_reversible(client, db_session, admin_password, expired):
    """Case 25 (D3)."""
    item, lot = expired
    await client.post(url(lot), json={"justification": JUSTIFICATION}, headers=admin_password["headers"])
    waste = await db_session.scalar(
        select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "waste")
    )

    response = await client.post(
        f"/api/v1/inventory/movements/{waste.id}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Descartado por engano"},
        headers=admin_password["headers"],
    )

    assert (response.status_code, error(response)["code"]) == (409, "MOVEMENT_NOT_REVERSIBLE")


async def test_the_stockist_discards(client, as_stockist, expired):
    """Case 26."""
    _, lot = expired

    response = await client.post(url(lot), json={"justification": JUSTIFICATION}, headers=as_stockist)

    assert response.status_code == 200, response.text
