"""Returning a label and labelling its leftover (Inventory 30 §10, cases 10 to 24)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select, update

from src.modules.inventory.database.model import InventoryItem, StockLabelReturn, StockLabelUse, StockLot, StockLotPortion, StockMovement
from src.modules.inventory.public import LabelUseRequest, StockOrigin, StockReference, list_expiry_alerts, use_label
from tests.modules.inventory.conftest import ADMIN_PASSWORD, assert_lot_invariants, error
from tests.modules.inventory.test_count_ledger_public import line, post
from tests.modules.inventory.test_label_use_api import (
    URL,
    assert_labels_match,
    balances,
    label_lines,
    portioned,  # noqa: F401
    read,
    sauce,  # noqa: F401
    set_status,
    status_of,
    whole,  # noqa: F401
)
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

REASON = "Lida por engano ontem"


async def used(client, headers, lot, number: int = 1, **body) -> dict:
    response = await read(client, headers, lot, number, **body)
    assert response.status_code == 201, response.text
    return response.json()["data"]


def give_back(client, headers, use: dict, **body):
    return client.post(f"{URL}/{use['id']}/return", json=body, headers=headers)


def leftover(client, headers, use: dict, quantity: str):
    return client.post(f"{URL}/{use['id']}/leftover", json={"quantity": quantity}, headers=headers)


async def age(session, use: dict, hours: float) -> None:
    await session.execute(
        update(StockLabelUse)
        .where(StockLabelUse.id == uuid.UUID(use["id"]))
        .values(created_at=datetime.now(UTC) - timedelta(hours=hours))
        .execution_options(synchronize_session="fetch")
    )


async def ledger_value(session, item) -> Decimal:
    return sum((v for v in await session.scalars(select(StockMovement.total_value).where(StockMovement.item_id == item.id))), Decimal(0))


async def expire(session, lot) -> None:
    lot.expires_at = lot.produced_at + timedelta(minutes=1)
    await session.flush()


async def test_another_cook_returns_the_portion(client, as_cook, db_session, company_a, sauce, portioned):
    """Case 10."""
    other, _ = await create_member(db_session, company_a, name="João", role="cook")
    use = await used(client, as_cook, portioned, 3)

    response = await give_back(client, bearer(other, company_a, "cook"), use)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert (data["corrected_lot"], data["use"]["actor_name"], data["use"]["remaining_quantity"]) == (None, "Cozinheiro A", "0.000")
    assert [(r["kind"], r["quantity"], r["actor_name"]) for r in data["use"]["returns"]] == [("return", "0.500", "João")]
    assert await status_of(db_session, portioned, 3) == "stored"
    assert [m.movement_type for m in await label_lines(db_session, sauce)] == ["label_use", "label_return"]
    await assert_labels_match(db_session, portioned)
    await used(client, as_cook, portioned, 3)


async def test_c21_part_of_a_whole_lot(client, as_cook, db_session, sauce, whole):
    """Case 11 (agreement C21): reads 2 kg, returns 1 kg."""
    use = await used(client, as_cook, whole, quantity="2")

    response = await give_back(client, as_cook, use, quantity="1")

    assert response.json()["data"]["use"]["remaining_quantity"] == "1.000"
    assert await balances(db_session, sauce, whole) == (Decimal(4000), Decimal(4000))
    assert sum(m.total_value for m in await label_lines(db_session, sauce)) == Decimal("-12.80")


async def test_up_to_what_is_left(client, as_cook, db_session, sauce, whole):
    """Case 12; a pot emptied and returned is stored again."""
    use = await used(client, as_cook, whole, quantity="5")
    assert await status_of(db_session, whole) == "used"

    missing = await give_back(client, as_cook, use)
    too_much = await give_back(client, as_cook, use, quantity="5.001")
    first = await give_back(client, as_cook, use, quantity="2")
    over = await give_back(client, as_cook, use, quantity="3.001")
    second = await give_back(client, as_cook, use, quantity="3")
    again = await give_back(client, as_cook, use, quantity="0.001")

    assert [error(r)["code"] for r in (missing, too_much, over, again)] == [
        "LABEL_QUANTITY_REQUIRED", "LABEL_RETURN_EXCEEDS_USE", "LABEL_RETURN_EXCEEDS_USE", "LABEL_RETURN_NOT_ALLOWED",
    ]  # fmt: skip
    assert (first.status_code, second.status_code, await status_of(db_session, whole)) == (201, 201, "stored")


async def test_after_twelve_hours(client, as_cook, as_stockist, admin_password, db_session, portioned):
    """Case 13 (decisions 124 and 139)."""
    use = await used(client, as_cook, portioned)
    await age(db_session, use, 12.1)
    admin = admin_password["headers"]

    refused = [
        await give_back(client, as_cook, use, password=ADMIN_PASSWORD, justification=REASON),
        await give_back(client, as_stockist, use),
        await give_back(client, admin, use),
        await give_back(client, admin, use, password=ADMIN_PASSWORD),
        await give_back(client, admin, use, justification=REASON),
    ]
    wrong = await give_back(client, admin, use, password="errada-123", justification=REASON)
    done = await give_back(client, admin, use, password=ADMIN_PASSWORD, justification=REASON)

    assert {error(r)["code"] for r in refused} == {"LABEL_RETURN_EXPIRED"}
    assert (wrong.status_code, error(wrong)["code"]) == (422, "INVALID_PASSWORD")
    assert done.status_code == 201, done.text
    assert done.json()["data"]["use"]["returns"][0]["justification"] == REASON


async def test_within_twelve_hours_no_password(client, as_cook, db_session, portioned):
    """Case 13: the limit is inclusive."""
    use = await used(client, as_cook, portioned)
    await age(db_session, use, 11.9)

    assert (await give_back(client, as_cook, use)).status_code == 201


async def test_never_returned(client, as_cook, admin_password, db_session, portioned):
    """Case 14: everyone, admins included."""
    with_leftover = await used(client, as_cook, portioned, 1)
    await leftover(client, as_cook, with_leftover, "0.2")
    returned = await used(client, as_cook, portioned, 2)
    await give_back(client, as_cook, returned)
    old = await used(client, as_cook, portioned, 3)
    await give_back(client, as_cook, old)
    await used(client, as_cook, portioned, 3)
    late = await used(client, as_cook, portioned, 4)
    admin = {"password": ADMIN_PASSWORD, "justification": REASON}

    for use in (with_leftover, returned, old):
        assert error(await give_back(client, admin_password["headers"], use, **admin))["code"] == "LABEL_RETURN_NOT_ALLOWED"
    await expire(db_session, portioned)
    assert error(await give_back(client, admin_password["headers"], late, **admin))["code"] == "LABEL_LOT_EXPIRED"


async def test_counted_after_the_reading(client, as_cook, admin_password, db_session, sauce, portioned):
    """Case 15: the count wins, also for the admin."""
    use = await used(client, as_cook, portioned)
    await db_session.execute(update(InventoryItem).where(InventoryItem.id == sauce.id).values(last_counted_at=datetime.now(UTC)))
    later = await used(client, as_cook, portioned, 2)

    cook = await give_back(client, as_cook, use)
    admin = await give_back(client, admin_password["headers"], use, password=ADMIN_PASSWORD, justification=REASON)

    assert [error(r)["code"] for r in (cook, admin)] == ["LABEL_RETURN_COUNTED"] * 2
    assert (await give_back(client, as_cook, later)).status_code == 201


async def test_c23_at_the_cost_of_the_moment(client, as_cook, db_session, sauce, portioned, make_lot):
    """Case 16 (agreement C23): the value of the lines stays balance × average, to the cent."""
    use = await used(client, as_cook, portioned, 1)
    await make_lot(sauce, code="OP-2026-095", quantity=5000, portions=(10, "500"), cost="0.02")
    await used(client, as_cook, portioned, 2)

    await give_back(client, as_cook, use)

    last = (await label_lines(db_session, sauce))[-1]
    assert (last.movement_type, last.total_value) == ("label_return", (Decimal(500) * last.unit_cost).quantize(Decimal("0.01")))
    assert last.unit_cost != Decimal("0.0128")
    assert abs(await ledger_value(db_session, sauce) - last.balance_after * last.average_cost_after) <= Decimal("0.02")


@pytest.fixture
async def order(db_session, make_item, make_lot):
    """A completed order: its lot of Base, whose reference the readings carry."""
    base = await make_item(name="Base", kind="semi_prepared")
    lot = await make_lot(base, code="OP-2026-100", quantity=4000, expires_in=48)
    return {"item": base, "lot": lot, "reference": StockReference(origin=StockOrigin.PRODUCTION, id=lot.reference_id, code=lot.code)}


async def read_in_order(session, ctx, lot, number, reference) -> dict:
    out = await use_label(session, ctx, LabelUseRequest(lot_id=lot.id, portion_number=number), reference=reference)
    return {"id": str(out.id)}


async def test_a_reading_of_a_completed_order(client, as_cook, db_session, count_ctx, portioned, order):
    """Case 17 (decision 125)."""
    use = await read_in_order(db_session, count_ctx, portioned, 1, order["reference"])
    before = (order["lot"].expires_at, await ledger_value(db_session, order["item"]))

    response = await give_back(client, as_cook, use)

    assert response.json()["data"]["corrected_lot"]["code"] == "OP-2026-100"
    lot = (await client.get(f"/api/v1/inventory/lots/{order['lot'].id}", headers=as_cook)).json()["data"]
    assert lot["origin_corrected"] is True
    assert (order["lot"].expires_at, await ledger_value(db_session, order["item"])) == before
    back = (await label_lines(db_session, await db_session.get(InventoryItem, portioned.item_id)))[-1]
    assert (back.movement_type, back.origin, back.reference_code) == ("label_return", "production", "OP-2026-100")


@pytest.mark.parametrize(("expires_in", "alerts"), [(24, 1), (96, 0)])
async def test_the_right_label(client, as_cook, db_session, count_ctx, sauce, portioned, order, make_lot, expires_in, alerts):
    """Case 18: the warning only when it expires before the lot of the order (48 h)."""
    wrong = await read_in_order(db_session, count_ctx, portioned, 1, order["reference"])
    await give_back(client, as_cook, wrong)
    right = await make_lot(sauce, code="OP-2026-101", quantity=1000, portions=(2, "500"), expires_in=expires_in)

    response = await read(client, as_cook, right, 1, corrects_use_id=wrong["id"])

    assert response.status_code == 201, response.text
    found = await list_expiry_alerts(db_session, count_ctx)
    assert len(found) == alerts
    if alerts:
        assert (found[0].lot_code, found[0].label_lot_code, found[0].actor_name) == ("OP-2026-100", "OP-2026-101", "Cozinheiro A")


async def test_invalid_corrections(client, as_cook, db_session, count_ctx, admin_b, company_b, portioned, order, make_item, make_lot):
    """Case 19."""
    not_order = await used(client, as_cook, portioned, 1)
    await give_back(client, as_cook, not_order)
    not_returned = await read_in_order(db_session, count_ctx, portioned, 2, order["reference"])
    returned = await read_in_order(db_session, count_ctx, portioned, 3, order["reference"])
    await give_back(client, as_cook, returned)
    other_item = await make_item(name="Outro", kind="semi_prepared")
    other_lot = await make_lot(other_item, code="OP-2026-110", quantity=1000, portions=(2, "500"))

    responses = [
        await read(client, as_cook, portioned, 5, corrects_use_id=not_order["id"]),
        await read(client, as_cook, portioned, 5, corrects_use_id=not_returned["id"]),
        await read(client, as_cook, other_lot, 1, corrects_use_id=returned["id"]),
        await read(client, as_cook, portioned, 5, corrects_use_id=str(uuid.uuid4())),
    ]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(422, "LABEL_CORRECTION_INVALID")] * 4
    assert await status_of(db_session, portioned, 5) == "stored"


async def test_another_company(client, as_cook, as_admin_b, portioned):
    """Case 20."""
    use = await used(client, as_cook, portioned)

    responses = [await give_back(client, as_admin_b, use), await leftover(client, as_admin_b, use, "0.1")]

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(404, "LABEL_USE_NOT_FOUND")] * 2


# --- leftover ------------------------------------------------------------------------------------


async def test_c13_a_leftover(client, as_cook, db_session, sauce, make_lot):
    """Case 21 (agreement C13): 1 kg read, 0.4 kg labelled."""
    lot = await make_lot(sauce, code="OP-2026-120", quantity=2000, portions=(2, "1000"), cost="0.0128")
    use = await used(client, as_cook, lot, 1)

    response = await leftover(client, as_cook, use, "0.4")

    assert response.status_code == 201, response.text
    portion = response.json()["data"]["portion"]
    assert (portion["label"], portion["quantity"], portion["status"], portion["kind"]) == ("Sobra da Porção 1", "0.400", "label_pending", "leftover")
    assert await status_of(db_session, lot, 1) == "replaced"
    assert sum(m.total_value for m in await label_lines(db_session, sauce)) == Decimal("-7.68")
    assert await db_session.scalar(select(StockLot.expires_at).where(StockLot.id == lot.id)) == lot.expires_at
    await assert_labels_match(db_session, lot)
    await assert_lot_invariants(db_session, sauce)


async def test_invalid_leftovers(client, as_cook, db_session, portioned, whole):
    """Case 22."""
    use = await used(client, as_cook, portioned, 1)
    pot = await used(client, as_cook, whole, quantity="1")
    returned = await used(client, as_cook, portioned, 2)
    await give_back(client, as_cook, returned)

    responses = [
        await leftover(client, as_cook, use, "0.5"),
        await leftover(client, as_cook, pot, "0.5"),
        await leftover(client, as_cook, returned, "0.2"),
    ]
    assert (await leftover(client, as_cook, use, "0.2")).status_code == 201
    responses.append(await leftover(client, as_cook, use, "0.1"))

    assert [(r.status_code, error(r)["code"]) for r in responses] == [(422, "LABEL_LEFTOVER_INVALID")] * 4
    assert len(list(await db_session.scalars(select(StockLabelReturn).where(StockLabelReturn.kind == "leftover")))) == 1


async def test_a_leftover_of_an_expired_lot(client, as_cook, db_session, portioned):
    """Case 23."""
    use = await used(client, as_cook, portioned, 1)
    await expire(db_session, portioned)

    assert error(await leftover(client, as_cook, use, "0.2"))["code"] == "LABEL_LOT_EXPIRED"


async def test_c17_the_balance_follows_the_labels(client, as_cook, db_session, count_ctx, sauce, portioned):
    """Case 24 (agreement C17): reads 2, returns 1, labels 0.2 kg and one is missing in the count."""
    first, second = await used(client, as_cook, portioned, 1), await used(client, as_cook, portioned, 2)
    await give_back(client, as_cook, second)
    await leftover(client, as_cook, first, "0.2")
    missing = await db_session.scalar(select(StockLotPortion).where(StockLotPortion.lot_id == portioned.id, StockLotPortion.number == 7))

    await post(db_session, count_ctx, line(sauce, missing_portions=(missing.id,)))

    assert await balances(db_session, sauce, portioned) == (Decimal(4200), Decimal(4200))
    await assert_labels_match(db_session, portioned)
    await assert_lot_invariants(db_session, sauce)
    await set_status(db_session, portioned, 11, "stored")
    await used(client, as_cook, portioned, 11)
    await assert_labels_match(db_session, portioned)
