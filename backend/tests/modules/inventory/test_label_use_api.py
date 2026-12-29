"""POST /inventory/label-uses (Inventory 30 §10, cases 01 and 04 to 09; Inventory 38 revised them)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.schemas.lots import DiscardRequest
from src.modules.inventory.database.model import StockLabelUse, StockLot, StockLotAllocation, StockLotPortion, StockMovement
from src.modules.inventory.public import InventoryContractError
from src.modules.inventory.services import lots
from tests.modules.inventory.conftest import assert_lot_invariants, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/label-uses"


@pytest.fixture
async def sauce(make_item):
    return await make_item(name="Molho", kind="semi_prepared")


@pytest.fixture
async def portioned(sauce, make_lot):
    """5 kg in 10 portions of 0.5 kg at R$ 12.80/kg."""
    return await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"), cost="0.0128")


@pytest.fixture
async def whole(sauce, make_lot):
    return await make_lot(sauce, code="OP-2026-085", quantity=5000, cost="0.0128")


def read(client, headers, lot, number: int = 1, **body):
    return client.post(URL, json={"lot_id": str(lot.id), "portion_number": number} | body, headers=headers)


async def status_of(session, lot, number: int = 1) -> str:
    return await session.scalar(
        select(StockLotPortion.status).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
    )


async def set_status(session, lot, number: int, status: str) -> None:
    portion = await session.scalar(
        select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
    )
    portion.status = status
    await session.flush()


async def balances(session, item, lot) -> tuple[Decimal, Decimal]:
    item_balance = await session.scalar(
        select(StockMovement.balance_after).where(StockMovement.item_id == item.id).order_by(StockMovement.entry_number.desc()).limit(1)
    )
    return item_balance, await session.scalar(select(StockLot.balance).where(StockLot.id == lot.id))


async def label_lines(session, item) -> list[StockMovement]:
    return list(
        await session.scalars(
            select(StockMovement)
            .where(StockMovement.item_id == item.id, StockMovement.movement_type.in_(("label_use", "label_return", "production_use")))
            .order_by(StockMovement.entry_number)
        )
    )


async def assert_labels_match(session, lot) -> None:
    total = await session.scalar(
        select(func.coalesce(func.sum(StockLotPortion.quantity), 0)).where(
            StockLotPortion.lot_id == lot.id, StockLotPortion.status.in_(("stored", "label_pending"))
        )
    )
    assert await session.scalar(select(StockLot.balance).where(StockLot.id == lot.id)) == total


async def test_portion_remainder_and_leftover(client, as_admin, db_session, sauce, make_lot):
    """Case 01."""
    lot = await make_lot(sauce, code="OP-2026-090", quantity=1300, portions=(2, "500"), cost="0.0128")  # "Restante" of 300
    db_session.add(
        StockLotPortion(company_id=sauce.company_id, lot_id=lot.id, number=4, kind="leftover", quantity=Decimal(100), status="stored")
    )
    (await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == 3))).quantity = Decimal(200)
    await db_session.flush()

    for number, quantity in ((1, "0.500"), (3, "0.200"), (4, "0.100")):
        response = await read(client, as_admin, lot, number)
        assert response.status_code == 201, response.text
        data = response.json()["data"]
        assert (data["quantity"], data["actor_name"]) == (quantity, "Admin A")
        assert await status_of(db_session, lot, number) == "used"

    assert await balances(db_session, sauce, lot) == (Decimal(500), Decimal(500))
    assert [line.movement_type for line in await label_lines(db_session, sauce)] == ["label_use"] * 3
    await assert_labels_match(db_session, lot)
    await assert_lot_invariants(db_session, sauce)


async def test_refusals(client, as_admin, db_session, sauce, portioned, make_lot):
    """Case 04."""
    used = (await read(client, as_admin, portioned, 1)).json()["data"]
    await set_status(db_session, portioned, 2, "replaced")
    await set_status(db_session, portioned, 3, "label_pending")
    expired = await make_lot(sauce, code="OP-2026-086", quantity=1000, portions=(2, "500"), expires_in=-1)

    responses = [await read(client, as_admin, portioned, number) for number in (1, 2, 3)] + [await read(client, as_admin, expired)]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [
        (409, "LABEL_ALREADY_USED"), (409, "PORTION_REPLACED"), (409, "PORTION_LABEL_PENDING"), (409, "LABEL_LOT_EXPIRED"),
    ]  # fmt: skip
    details = {d["field"]: d["message"] for d in error(responses[0])["details"]}
    assert (details["use_id"], details["used_by"], details["used_at"]) == (used["id"], "Admin A", details["used_at"])
    assert error(responses[0])["message"] == "Porção 1 de 10 já foi lida por Admin A."


async def test_a_discarded_label(client, as_admin, db_session, count_ctx, sauce, portioned):
    """Case 05: no reading to return."""
    portioned.expires_at = portioned.produced_at + timedelta(minutes=1)
    await db_session.flush()
    await lots.discard_lot(db_session, count_ctx, portioned.id, DiscardRequest(justification="Validade vencida na câmara"))

    response = await read(client, as_admin, portioned)

    assert (error(response)["code"], error(response)["details"]) == ("LABEL_ALREADY_USED", [])
    assert error(response)["message"] == "Esta etiqueta já saiu do estoque."


async def test_who_reads_in_the_app(client, headers_of, portioned):
    """Case 06 (Inventory 38; count decision 159): the cook reads only on the device."""
    assert (await read(client, headers_of["admin"], portioned, 1)).status_code == 201
    assert (await read(client, headers_of["stockist"], portioned, 2)).status_code == 201
    cook = await read(client, headers_of["cook"], portioned, 3)
    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await read(client, {}, portioned, 4)).status_code == 401


async def test_unknown_labels(client, as_admin, as_admin_b, portioned):
    """Case 07."""
    portion = await read(client, as_admin, portioned, 99)
    other_company = await read(client, as_admin_b, portioned, 1)
    unknown = await client.post(URL, json={"lot_id": str(uuid.uuid4()), "portion_number": 1}, headers=as_admin)

    assert (portion.status_code, error(portion)["code"]) == (404, "PORTION_NOT_FOUND")
    assert (other_company.status_code, error(other_company)["code"]) == (404, "LOT_NOT_FOUND")
    assert unknown.status_code == 404


async def test_the_ledger_line(client, as_admin, db_session, sauce, portioned):
    """Case 08."""
    before = datetime.now(UTC)
    use = (await read(client, as_admin, portioned, 4)).json()["data"]

    [movement] = await label_lines(db_session, sauce)
    allocation = await db_session.scalar(select(StockLotAllocation).where(StockLotAllocation.movement_id == movement.id))
    stored = await db_session.get(StockLabelUse, uuid.UUID(use["id"]))
    assert (movement.quantity, movement.total_value, movement.unit_cost, movement.average_cost_after) == (
        Decimal(-500), Decimal("-6.40"), Decimal("0.0128"), Decimal("0.0128"),
    )  # fmt: skip
    assert (movement.origin, movement.reference_id) == (None, None)
    assert before <= movement.effective_at <= datetime.now(UTC)
    assert (allocation.lot_id, allocation.portion_id, allocation.quantity) == (portioned.id, stored.portion_id, Decimal(-500))
    assert stored.movement_id == movement.id


async def test_a_lot_that_does_not_match_its_labels(client, as_admin, db_session, sauce, portioned):
    """Case 09 (decision 121)."""
    portioned.balance = Decimal(4900)
    await db_session.flush()

    with pytest.raises(InventoryContractError):
        await read(client, as_admin, portioned, 1)
