"""The loss of a lot: labels lost or the whole pot (Inventory 39 §10, cases 13 to 22; count decisions 153, 162)."""

import asyncio
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    StockDeclaredLoss,
    StockLot,
    StockLotAllocation,
    StockLotPortion,
    StockMovement,
)
from tests.modules.inventory.conftest import ADMIN_PASSWORD, assert_lot_invariants, error, seed_committed_lot

pytestmark = pytest.mark.anyio

JUSTIFICATION = "Pote caiu na câmara fria"


@pytest.fixture
async def molho(make_item):
    return await make_item(name="Molho de Tomate", kind="semi_prepared", base_unit="ml", unit="l")


def url(lot) -> str:
    return f"/api/v1/inventory/lots/{lot.id}/losses"


def loss(*portions: int, cause="spoiled", justification=JUSTIFICATION) -> dict:
    return {"cause": cause, "justification": justification, "portion_numbers": list(portions)}


async def portion(session, lot, number) -> StockLotPortion:
    stmt = select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
    return await session.scalar(stmt.execution_options(populate_existing=True))


async def waste_of(session, item) -> StockMovement:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "waste")
    return await session.scalar(stmt.order_by(StockMovement.entry_number.desc()).limit(1))


async def reverse(client, headers, movement_id):
    return await client.post(
        f"/api/v1/inventory/movements/{movement_id}/reversal",
        json={"password": ADMIN_PASSWORD, "reason": "Perda lançada por engano"},
        headers=headers,
    )


async def test_the_lost_labels_leave_the_lot(client, as_admin, db_session, molho, make_lot):
    """Case 13: 10 labels of 500 ml, the 3rd and the 7th lost."""
    lot = await make_lot(molho, code="OP-2026-100", quantity=5000, portions=(10, "500"))

    response = await client.post(url(lot), json=loss(3, 7), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["balance"] == "4.000"
    waste = await waste_of(db_session, molho)
    assert (waste.quantity, waste.reason, waste.notes) == (Decimal(-1000), "Estragou", JUSTIFICATION)
    parts = list(await db_session.scalars(select(StockLotAllocation).where(StockLotAllocation.movement_id == waste.id)))
    ids = {(await portion(db_session, lot, number)).id: number for number in (3, 7)}
    assert sorted((ids[part.portion_id], part.quantity) for part in parts) == [(3, Decimal(-500)), (7, Decimal(-500))]
    assert [(await portion(db_session, lot, n)).status for n in (3, 7)] == ["used", "used"]
    stored = await db_session.scalar(
        select(func.sum(StockLotPortion.quantity)).where(StockLotPortion.lot_id == lot.id, StockLotPortion.status == "stored")
    )
    assert stored == Decimal(4000)
    declared = await db_session.scalar(select(StockDeclaredLoss).where(StockDeclaredLoss.movement_id == waste.id))
    assert (declared.lot_id, declared.cause, declared.notes, declared.quantity) == (lot.id, "spoiled", JUSTIFICATION, Decimal(1000))
    await assert_lot_invariants(db_session, molho)


async def test_a_whole_pot_goes_with_its_balance(client, as_admin, db_session, molho, make_lot):
    """Case 14 (decision 153)."""
    lot = await make_lot(molho, code="OP-2026-101", quantity=5000)

    response = await client.post(url(lot), json=loss(cause="other"), headers=as_admin)

    assert response.status_code == 200, response.text
    assert (response.json()["data"]["balance"], response.json()["data"]["status"]) == ("0.000", "depleted")
    waste = await waste_of(db_session, molho)
    assert (waste.quantity, waste.reason) == (Decimal(-5000), "Outro")
    assert (await portion(db_session, lot, 1)).status == "used"
    await assert_lot_invariants(db_session, molho)


async def test_portions_must_match_the_lot(client, as_admin, molho, make_lot):
    """Case 15."""
    whole = await make_lot(molho, code="OP-2026-102", quantity=5000)
    portioned = await make_lot(molho, code="OP-2026-103", quantity=2000, portions=(4, "500"))

    responses = [
        await client.post(url(whole), json=loss(1), headers=as_admin),
        await client.post(url(portioned), json=loss(), headers=as_admin),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(422, "LOT_LOSS_PORTIONS_INVALID")] * 2


async def test_used_repeated_and_unknown_portions(client, as_admin, db_session, molho, make_lot):
    """Case 16."""
    lot = await make_lot(molho, code="OP-2026-104", quantity=2000, portions=(4, "500"))
    (await portion(db_session, lot, 2)).status = "used"
    await db_session.flush()

    responses = [await client.post(url(lot), json=loss(*numbers), headers=as_admin) for numbers in ((2,), (1, 1), (99,))]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(422, "LOT_LOSS_PORTIONS_INVALID")] * 3
    assert await waste_of(db_session, molho) is None


async def test_a_label_without_a_confirmed_print_is_accepted(client, as_admin, db_session, molho, make_lot):
    """Case 17 (decision 121)."""
    lot = await make_lot(molho, code="OP-2026-105", quantity=2000, portions=(4, "500"))
    (await portion(db_session, lot, 1)).status = "label_pending"
    await db_session.flush()

    response = await client.post(url(lot), json=loss(1), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["balance"] == "1.500"


async def test_an_expired_lot_points_to_the_discard(client, as_admin, molho, make_lot):
    """Case 18."""
    lot = await make_lot(molho, code="OP-2026-106", quantity=2000, expires_in=-3, produced_ago=80)

    response = await client.post(url(lot), json=loss(), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "LOT_EXPIRED_USE_DISCARD")
    assert error(response)["message"] == "Lote vencido: use Descartar vencido."


async def test_a_depleted_lot(client, as_admin, molho, make_lot):
    """Case 19."""
    lot = await make_lot(molho, code="OP-2026-107", quantity=2000)
    lot.balance = Decimal(0)

    response = await client.post(url(lot), json=loss(), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "LOT_DEPLETED")


async def test_the_admin_reverses_a_lot_loss(client, db_session, admin_password, molho, make_lot):
    """Case 20."""
    lot = await make_lot(molho, code="OP-2026-108", quantity=5000, portions=(10, "500"))
    await client.post(url(lot), json=loss(3, 7), headers=admin_password["headers"])
    waste = await waste_of(db_session, molho)

    response = await reverse(client, admin_password["headers"], waste.id)

    assert response.status_code == 201, response.text
    assert [(await portion(db_session, lot, n)).status for n in (3, 7)] == ["stored", "stored"]
    await db_session.refresh(lot)
    assert lot.balance == Decimal(5000)
    await assert_lot_invariants(db_session, molho)


async def test_a_whole_pot_reversal_brings_the_label_back(client, db_session, admin_password, molho, make_lot):
    """Case 20 (whole lot)."""
    lot = await make_lot(molho, code="OP-2026-109", quantity=5000)
    await client.post(url(lot), json=loss(), headers=admin_password["headers"])
    waste = await waste_of(db_session, molho)

    response = await reverse(client, admin_password["headers"], waste.id)

    assert response.status_code == 201, response.text
    assert (await portion(db_session, lot, 1)).status == "stored"
    await db_session.refresh(lot)
    assert lot.balance == Decimal(5000)


async def test_a_label_used_again_blocks_the_reversal(client, db_session, admin_password, molho, make_lot, add_movement):
    """Case 21: the label 3 was lost, came back and was read again by a later line."""
    lot = await make_lot(molho, code="OP-2026-110", quantity=5000, portions=(10, "500"))
    await client.post(url(lot), json=loss(3, 7), headers=admin_password["headers"])
    waste = await waste_of(db_session, molho)
    third = await portion(db_session, lot, 3)
    reading = await add_movement(molho, movement_type="label_use", quantity="-500", input_unit="ml", total_value=Decimal("-5.00"), unit_cost=Decimal("0.01"))  # fmt: skip
    db_session.add(StockLotAllocation(company_id=lot.company_id, movement_id=reading.id, lot_id=lot.id, portion_id=third.id, quantity=Decimal(-500)))  # fmt: skip
    await db_session.flush()

    response = await reverse(client, admin_password["headers"], waste.id)

    assert (response.status_code, error(response)["code"]) == (409, "LOSS_REVERSAL_NOT_ALLOWED")
    assert error(response)["message"] == "Uma etiqueta desta perda já foi usada de novo."


async def test_two_losses_asking_for_the_same_label(committed_company, monkeypatch):
    """Case 22: the item and the lot are locked: one writes, the other finds the label spent."""
    item, lot = await seed_committed_lot(committed_company, code="OP-2026-111", quantity=2000, portions=(4, 500))
    original = repository.get_lot

    async def slow(*args, **kwargs):
        found = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return found

    monkeypatch.setattr(repository, "get_lot", slow)
    address = f"/api/v1/inventory/lots/{lot.id}/losses"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        responses = await asyncio.gather(
            *(http.post(address, json=loss(1), headers=committed_company["admin"]) for _ in range(2))
        )

    assert sorted(r.status_code for r in responses) == [200, 422]
    assert next(r for r in responses if r.status_code == 422).json()["error"]["code"] == "LOT_LOSS_PORTIONS_INVALID"
    async with committed_company["factory"]() as session:
        wastes = await session.scalar(
            select(func.count()).select_from(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "waste")
        )
        assert wastes == 1
        await assert_lot_invariants(session, item)
        assert (await session.get(StockLot, lot.id)).balance == Decimal(1500)
