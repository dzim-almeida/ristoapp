"""Validate and write off (Stock-Count 16 §10, cases 01 to 29)."""

import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import InventoryItem, StockLot, StockLotPortion, StockMovement
from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution, StockCountItem, StockCountLabel
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.inventory.label_helpers import expire, legacy_pot_read, legacy_return, used
from tests.modules.inventory.test_label_use_api import assert_labels_match
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, unit
from tests.modules.stock_count.test_count_labels_api import read
from tests.modules.stock_count.test_count_markers_api import item_url, live, save, submit

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"
REASON = "Sobra conferida na prateleira"


async def validate(client, headers, execution, **body):
    body = {"purchases_attested": True} | body
    return await client.post(f"{EXECUTIONS_URL}/{execution['id']}/validate", json=body, headers=headers)


async def pendings(client, headers, execution) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/pendings", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def measured(client, headers, execution, item, *parts) -> dict:
    response = await save(client, headers, execution, item, *parts)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def count_lines(db_session, item) -> list[StockMovement]:
    stmt = (
        select(StockMovement)
        .where(StockMovement.item_id == item.id, StockMovement.origin == "stock_count")
        .order_by(StockMovement.entry_number)
    )
    return list(await db_session.scalars(stmt.execution_options(populate_existing=True)))


async def stored_item(db_session, item: dict) -> StockCountItem:
    return await db_session.get(StockCountItem, uuid.UUID(item["id"]), populate_existing=True)


async def label_row(db_session, item: dict, lot, number: int) -> StockCountLabel:
    round_ = await live(db_session, item)
    return await db_session.scalar(
        select(StockCountLabel)
        .join(StockLotPortion, StockLotPortion.id == StockCountLabel.portion_id)
        .where(StockCountLabel.round_id == round_.id, StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
        .execution_options(populate_existing=True)
    )


async def portion_status(db_session, lot, number: int) -> str:
    return await db_session.scalar(
        select(StockLotPortion.status)
        .where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number)
        .execution_options(populate_existing=True)
    )


@pytest.fixture
async def tomato(make_item, with_cost):
    """10 kg at R$ 20.00/kg."""
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.02")
    return item


@pytest.fixture
def buy(add_movement):
    async def factory(item, grams: int, received_at):
        return await add_movement(
            item, movement_type="purchase", quantity=str(grams), input_unit="g", total_value=Decimal(grams) * Decimal("0.02"),
            unit_cost=Decimal("0.02"), average_cost_after=Decimal("0.02"), effective_at=received_at,
        )  # fmt: skip

    return factory


@pytest.fixture
async def sauce(make_item):
    return await make_item(name="Molho", kind="semi_prepared")


@pytest.fixture
async def portioned(sauce, make_lot):
    """5 kg in 10 portions of 0.5 kg, R$ 12.80/kg."""
    return await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"), cost="0.0128")


@pytest.fixture
async def whole(sauce, make_lot):
    return await make_lot(sauce, code="OP-2026-085", quantity=5000, cost="0.0128")


async def read_all(client, headers, execution, item, lot, numbers) -> None:
    for number in numbers:
        response = await read(client, headers, execution, item, lot, number)
        assert response.status_code == 201, response.text


# --- raw items ----------------------------------------------------------------------------------


async def test_a_shortage_of_a_raw_item(client, as_admin, db_session, tomato):
    """Case 01."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("7", "kg"))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    [line] = await count_lines(db_session, tomato)
    round_ = await live(db_session, item)
    assert (line.movement_type, line.quantity, line.total_value) == ("count_consumption", Decimal(-3000), Decimal("-60.00"))
    assert (line.effective_at, line.reference_code) == (round_.submitted_at, data["code"])
    assert data["cut_at"] is not None and data["completeness"] == "complete" and data["missing_items"] == 0
    stored = await stored_item(db_session, item)
    assert (stored.written_quantity, stored.written_value, stored.surplus_status) == (Decimal(-3000), Decimal("-60.00"), None)
    counted_at = await db_session.scalar(
        select(InventoryItem.last_counted_at).where(InventoryItem.id == tomato.id).execution_options(populate_existing=True)
    )
    assert counted_at == round_.marked_at


async def test_no_difference(client, as_admin, db_session, tomato):
    """Case 02."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("10", "kg"))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    assert await count_lines(db_session, tomato) == []
    stored = await stored_item(db_session, item)
    assert (stored.written_quantity, stored.written_value) == (0, 0)
    counted_at = await db_session.scalar(
        select(InventoryItem.last_counted_at).where(InventoryItem.id == tomato.id).execution_options(populate_existing=True)
    )
    assert counted_at == (await live(db_session, item)).marked_at
    summary = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)).json()["data"]
    assert (summary["items_without_difference"], summary["labels_missing"]) == (1, 0)


async def test_a_purchase_received_before_the_marker(client, as_admin, db_session, tomato, buy):
    """Case 03 (C10): received before the marker and entered after it."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("12", "kg"))
    marked_at = (await live(db_session, item)).marked_at
    await buy(tomato, 2000, marked_at - timedelta(minutes=30))
    await submit(client, as_admin, execution)

    seen = await pendings(client, as_admin, execution)
    response = await validate(client, as_admin, execution)

    assert (seen["required"], [w["kind"] for w in seen["warnings"]]) == ([], [])
    assert response.status_code == 200, response.text
    assert await count_lines(db_session, tomato) == []


async def test_a_purchase_received_after_the_marker(client, as_admin, db_session, tomato, buy):
    """Case 04 (C26): it stays for the next count."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("10", "kg"))
    marked_at = (await live(db_session, item)).marked_at
    await buy(tomato, 2000, marked_at + timedelta(seconds=1))
    await submit(client, as_admin, execution)

    [warning] = (await pendings(client, as_admin, execution))["warnings"]
    response = await validate(client, as_admin, execution)

    assert (warning["kind"], warning["item"]["name"], warning["real"]) == ("purchase_after_marker", "Tomate", "2.000")
    assert warning["received_at"] is not None
    assert response.status_code == 200
    assert await count_lines(db_session, tomato) == []


@pytest.mark.parametrize("kind", ["other_count", "reversal", "unexplained_line"])
async def test_lines_that_ask_for_a_recount(client, as_admin, db_session, tomato, add_movement, kind):
    """Cases 05 (C11) and 06; D1."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("9", "kg"))
    if kind == "other_count":
        await add_movement(
            tomato, movement_type="count_consumption", origin="stock_count", reference_id=uuid.uuid4(), reference_code="CT-9999",
            quantity="-500", reason="Contagem CT-9999",
        )  # fmt: skip
    elif kind == "reversal":
        purchase = await add_movement(tomato, movement_type="purchase", quantity="1000", total_value=Decimal("20.00"))
        await add_movement(tomato, movement_type="reversal", reversal_of_id=purchase.id, quantity="-1000", reason="Compra errada")
    else:
        await add_movement(tomato, movement_type="stock_adjustment", quantity="-100", reason="Ajuste antigo")
    await submit(client, as_admin, execution)

    [pending] = (await pendings(client, as_admin, execution))["required"]
    response = await validate(client, as_admin, execution)

    assert (pending["kind"], pending["reason"], pending["item"]["name"]) == ("recount", kind, "Tomate")
    assert (response.status_code, error(response)["code"]) == (409, "VALIDATION_PENDINGS")
    assert [(d["field"], d["message"]) for d in error(response)["details"]] == [("recount", "Tomate")]
    assert [line.reference_code for line in await count_lines(db_session, tomato)] == (["CT-9999"] if kind == "other_count" else [])


async def test_a_round_without_a_marker(client, as_admin, db_session, tomato):
    """Case 07 (D2)."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("9", "kg"))
    await submit(client, as_admin, execution)
    round_ = await live(db_session, item)
    round_.marked_at = round_.marker_balance = round_.marker_entry = round_.marker_average_cost = None
    await db_session.flush()

    [pending] = (await pendings(client, as_admin, execution))["required"]

    assert (pending["kind"], pending["reason"]) == ("recount", "no_marker")


async def test_the_tolerance(client, as_admin, db_session, make_item, with_cost):
    """Case 08: 1% of 1 kg is 10 g; 200 g needs an acceptance."""
    small, big = await make_item(name="Sal"), await make_item(name="Farinha")
    await with_cost(small, 1000, "0.002")
    await with_cost(big, 1000, "0.004")
    execution, items = await start_count(client, as_admin, [small, big])
    await measured(client, as_admin, execution, items[0], unit("1.009", "kg"))
    await measured(client, as_admin, execution, items[1], unit("1.2", "kg"))
    await submit(client, as_admin, execution)

    [pending] = (await pendings(client, as_admin, execution))["required"]
    refused = await validate(client, as_admin, execution)
    short = await validate(client, as_admin, execution, accepted_surpluses=[{"item_id": items[1]["id"], "reason": "curto"}])
    accepted = await validate(client, as_admin, execution, accepted_surpluses=[{"item_id": items[1]["id"], "reason": REASON}])

    assert (pending["kind"], pending["item"]["name"], pending["quantity"], pending["tolerance"]) == (
        "surplus_above_tolerance", "Farinha", "0.200", "0.010",
    )  # fmt: skip
    assert (refused.status_code, error(refused)["code"], error(refused)["details"][0]["field"]) == (
        409, "VALIDATION_PENDINGS", "surplus_above_tolerance",
    )  # fmt: skip
    assert (short.status_code, error(short)["code"]) == (422, "VALIDATION_ERROR")
    assert accepted.status_code == 200, accepted.text
    rows = [await stored_item(db_session, row) for row in items]
    assert [(row.tolerance, row.surplus_status, row.surplus_reason) for row in rows] == [
        (Decimal(10), "within_tolerance", None), (Decimal(10), "accepted", REASON),
    ]  # fmt: skip
    assert [line.movement_type for line in await count_lines(db_session, big)] == ["count_surplus"]
    result = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=as_admin)).json()["data"]
    assert [(r["written_quantity"], r["written_value"], r["surplus_status"]) for r in result] == [
        ("0.009", "0.02", "within_tolerance"), ("0.200", "0.80", "accepted"),
    ]  # fmt: skip


async def test_the_floor_of_the_tolerance_and_units(client, as_admin, db_session, make_item, with_cost):
    """Cases 08 and 09: the floor is 5 g; units have none."""
    salt = await make_item(name="Sal")
    eggs = await make_item(name="Ovo", base_unit="un", unit="un", min_stock=Decimal(1), max_stock=Decimal(60))
    await with_cost(salt, 100, "0.002")
    await with_cost(eggs, 30, "0.9")
    execution, items = await start_count(client, as_admin, [salt, eggs])
    await measured(client, as_admin, execution, items[0], unit("0.104", "kg"))
    await measured(client, as_admin, execution, items[1], unit("31", "un"))
    await submit(client, as_admin, execution)

    required = (await pendings(client, as_admin, execution))["required"]

    assert [(p["item"]["name"], p["tolerance"]) for p in required] == [("Ovo", "0.000")]


async def test_a_surplus_without_cost(client, as_admin, db_session, make_item):
    """Case 10."""
    bare = await make_item(name="Orégano")
    execution, [item] = await start_count(client, as_admin, [bare])
    await measured(client, as_admin, execution, item, unit("1", "kg"))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution, accepted_surpluses=[{"item_id": item["id"], "reason": REASON}])

    assert (response.status_code, error(response)["code"]) == (409, "SURPLUS_WITHOUT_COST")
    assert [d["message"] for d in error(response)["details"]] == ["Orégano"]
    assert (await stored_item(db_session, item)).written_quantity is None


async def test_the_purchases_must_be_attested(client, as_admin, tomato):
    """Case 11."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("10", "kg"))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution, purchases_attested=False)

    assert (response.status_code, error(response)["code"]) == (422, "PURCHASES_NOT_ATTESTED")


# --- semi-prepared items ----------------------------------------------------------------------


async def test_a_label_that_left_without_a_reading(client, as_admin, db_session, sauce, portioned):
    """Case 12 (C2)."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution, unread_labels=unread(await portion_id(db_session, portioned, 10)))

    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert (line.movement_type, line.quantity, line.total_value) == ("count_consumption", Decimal(-500), Decimal("-6.40"))
    assert await portion_status(db_session, portioned, 10) == "used"
    row = await label_row(db_session, item, portioned, 10)
    assert (row.outcome, row.outcome_quantity, row.returned_by_name) == ("missing", Decimal(-500), None)
    await assert_labels_match(db_session, portioned)
    summary = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)).json()["data"]
    assert summary["labels_missing"] == 1


async def portion_id(db_session, lot, number: int) -> str:
    return str(
        await db_session.scalar(select(StockLotPortion.id).where(StockLotPortion.lot_id == lot.id, StockLotPortion.number == number))
    )


def unread(*portions: str) -> list[dict]:
    """"Saída sem leitura" for the labels not found (Stock-Count 31, Q4C)."""
    return [{"portion_id": portion} for portion in portions]


def discard(portion: str, **fields) -> dict:
    return {"portion_id": portion, "cause": "Estragou", "reason": "Pote com cheiro azedo"} | fields


async def test_d4_a_label_not_found_is_discarded(client, as_admin, db_session, sauce, portioned):
    """Revision 7 (D4, decisions 171 and 172): the discard is a WASTE line of the count, not a "missing"."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution, discards=[discard(await portion_id(db_session, portioned, 10))])

    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert (line.movement_type, line.quantity, line.total_value) == ("waste", Decimal(-500), Decimal("-6.40"))
    assert (line.reference_id, line.reason) == (uuid.UUID(execution["id"]), "Estragou: Pote com cheiro azedo")
    assert await portion_status(db_session, portioned, 10) == "used"
    assert (await label_row(db_session, item, portioned, 10)).outcome is None
    assert (await stored_item(db_session, item)).written_quantity == Decimal(-500)
    summary = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)).json()["data"]
    assert summary["labels_missing"] == 0
    await assert_labels_match(db_session, portioned)


async def test_d4_only_the_labels_discarded_leave_as_waste(client, as_admin, db_session, sauce, portioned):
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 9))
    await submit(client, as_admin, execution)

    response = await validate(
        client, as_admin, execution, discards=[discard(await portion_id(db_session, portioned, 10))],
        unread_labels=unread(await portion_id(db_session, portioned, 9)),
    )  # fmt: skip

    assert response.status_code == 200, response.text
    lines = await count_lines(db_session, sauce)
    assert sorted((line.movement_type, line.quantity) for line in lines) == [
        ("count_consumption", Decimal(-500)), ("waste", Decimal(-500)),
    ]  # fmt: skip
    assert (await label_row(db_session, item, portioned, 9)).outcome == "missing"
    assert (await label_row(db_session, item, portioned, 10)).outcome is None
    await assert_labels_match(db_session, portioned)


async def test_d4_a_discard_that_is_not_a_label_not_found(client, as_admin, db_session, sauce, portioned):
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)

    read_one = await validate(client, as_admin, execution, discards=[discard(await portion_id(db_session, portioned, 1))])
    foreign = await validate(client, as_admin, execution, discards=[discard(str(uuid.uuid4()))])

    assert [(r.status_code, error(r)["code"], error(r)["field"]) for r in (read_one, foreign)] == [
        (422, "PENDING_ITEM_INVALID", "discards"), (422, "PENDING_ITEM_INVALID", "discards"),
    ]  # fmt: skip
    assert await count_lines(db_session, sauce) == []  # nothing written


@pytest.mark.parametrize(
    "bad",
    [{"reason": "curto"}, {"cause": " "}, {"reason": " " * 12}, {"unknown": 1}],
    ids=["short_reason", "blank_cause", "blank_reason", "extra_field"],
)
async def test_d4_the_discard_needs_a_cause_and_a_reason(client, as_admin, db_session, sauce, portioned, bad):
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution, discards=[discard(await portion_id(db_session, portioned, 10), **bad)])

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert await count_lines(db_session, sauce) == []


async def test_d4_a_label_is_discarded_once(client, as_admin, db_session, sauce, portioned):
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)
    one = discard(await portion_id(db_session, portioned, 10))

    response = await validate(client, as_admin, execution, discards=[one, one])

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_d4_the_discard_is_in_the_same_transaction(client, as_admin, db_session, sauce, portioned):
    """All or nothing: a validation refused after the plan writes no waste line."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)

    refused = await validate(
        client, as_admin, execution, purchases_attested=False, discards=[discard(await portion_id(db_session, portioned, 10))]
    )

    assert (refused.status_code, error(refused)["code"]) == (422, "PURCHASES_NOT_ATTESTED")
    assert await count_lines(db_session, sauce) == []
    assert await portion_status(db_session, portioned, 10) == "stored"


async def test_d4_a_discard_that_fails_writes_nothing(client, as_admin, db_session, sauce, portioned, monkeypatch):
    """Decision 171, "all or nothing": the WASTE line of the discard is written, then the discard fails. Nothing of
    the count stays: no movement (the "Saída sem leitura" of the count included), no label, no outcome, no
    "validated" record, and the count is still waiting for its validation."""
    from src.modules.inventory.public import CountBalanceNegativeError, StockShortage
    from src.modules.stock_count.services import validation

    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 9))
    await submit(client, as_admin, execution)
    nine, ten = await portion_id(db_session, portioned, 9), await portion_id(db_session, portioned, 10)
    real, written = validation.post_count_discards, []

    async def written_then_failed(session, ctx, reference, discards, *, cut_at):
        posting = await real(session, ctx, reference, discards, cut_at=cut_at)
        written.extend(posting.lines)  # the discard was really posted before it failed
        raise CountBalanceNegativeError([StockShortage(item_id=sauce.id, required=Decimal(500), available=Decimal(0))])

    monkeypatch.setattr(validation, "post_count_discards", written_then_failed)

    response = await validate(client, as_admin, execution, unread_labels=unread(nine), discards=[discard(ten)])

    assert (response.status_code, error(response)["code"]) == (409, "COUNT_BALANCE_NEGATIVE")
    assert [line.quantity for line in written] == [Decimal(-500)]
    await db_session.refresh(sauce)
    await db_session.refresh(portioned)
    assert await count_lines(db_session, sauce) == []  # neither the waste line nor the "Saída sem leitura"
    assert [await portion_status(db_session, portioned, number) for number in (9, 10)] == ["stored", "stored"]
    assert [(await label_row(db_session, item, portioned, number)).outcome for number in (9, 10)] == [None, None]
    stored = await stored_item(db_session, item)
    assert (stored.written_quantity, stored.written_value, stored.surplus_status) == (None, None, None)
    assert await status_of_count(db_session, execution) == "awaiting_validation"
    stored_execution = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)
    assert (stored_execution.validated_at, stored_execution.validated_by) == (None, None)
    events = await db_session.scalars(
        select(StockCountEvent.event_type).where(StockCountEvent.execution_id == stored_execution.id).execution_options(populate_existing=True)
    )
    assert "validated" not in set(events)
    await assert_labels_match(db_session, portioned)
    # Nothing was left behind that blocks the next try: the same count validates once the failure is gone
    monkeypatch.setattr(validation, "post_count_discards", real)
    retried = await validate(client, as_admin, execution, unread_labels=unread(nine), discards=[discard(ten)])
    assert retried.status_code == 200, retried.text
    assert sorted((line.movement_type, line.quantity) for line in await count_lines(db_session, sauce)) == [
        ("count_consumption", Decimal(-500)), ("waste", Decimal(-500)),
    ]  # fmt: skip


async def test_a_label_read_by_the_kitchen_after_the_marker(client, as_admin, as_cook, db_session, sauce, portioned, as_stockist):
    """Case 13 (C14)."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await used(client, as_stockist, portioned, 10)
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    assert await count_lines(db_session, sauce) == []
    assert (await label_row(db_session, item, portioned, 10)).outcome is None


async def test_a_returned_label_not_found(client, as_admin, as_cook, db_session, sauce, portioned, as_stockist):
    """Case 14 (decision 128)."""
    use = await used(client, as_stockist, portioned, 10)
    await legacy_return(db_session, use)
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 10))
    await submit(client, as_admin, execution)

    await validate(client, as_admin, execution, unread_labels=unread(await portion_id(db_session, portioned, 10)))

    row = await label_row(db_session, item, portioned, 10)
    assert (row.outcome, row.returned_by_name) == ("missing", "Cozinheiro A")


async def test_a_weighed_pot(client, as_admin, as_cook, db_session, sauce, whole):
    """Case 15 (C15): 5 kg, 1 kg read, weighed 3.5 kg."""
    await legacy_pot_read(db_session, whole, "1")
    execution, [item] = await start_count(client, as_admin, [sauce])
    response = await read(client, as_admin, execution, item, whole, weight="3.5", weight_unit="kg")
    assert response.status_code == 201, response.text
    await submit(client, as_admin, execution)

    await validate(client, as_admin, execution)

    [line] = await count_lines(db_session, sauce)
    assert (line.quantity, line.total_value) == (Decimal(-500), Decimal("-6.40"))
    assert await db_session.scalar(select(StockLot.balance).where(StockLot.id == whole.id).execution_options(populate_existing=True)) == 3500
    row = await label_row(db_session, item, whole, 1)
    assert (row.outcome, row.outcome_quantity) == ("pot", Decimal(-500))


async def test_a_pot_not_read(client, as_admin, db_session, sauce, portioned, whole):
    """Case 16: what is left of it leaves."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)

    await validate(client, as_admin, execution, unread_labels=unread(await portion_id(db_session, whole, 1)))

    [line] = await count_lines(db_session, sauce)
    assert line.quantity == Decimal(-5000)
    assert (await label_row(db_session, item, whole, 1)).outcome == "pot"
    summary = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)).json()["data"]
    assert summary["labels_missing"] == 1


@pytest.fixture
async def found(client, as_admin, as_cook, sauce, portioned, as_stockist):
    """Portion 10 read by the kitchen, then found in the fridge during the count (C16)."""
    use = await used(client, as_stockist, portioned, 10)
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)
    portion_id = (await client.get(f"{item_url(execution, item)}/labels", headers=as_admin)).json()["data"][-1]["portion_id"]
    return {"execution": execution, "item": item, "use": use, "portion_id": portion_id}


@pytest.fixture
async def found_after_a_count(client, as_admin, db_session, sauce, portioned):
    """Portion 10 written off by an earlier count (not found there), then found in this one: "return" is for
    the labels that left by a count or a discard (Stock-Count 31; decisions 155 and 174)."""
    earlier, [row] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, earlier, row, portioned, range(1, 10))
    await submit(client, as_admin, earlier)
    response = await validate(client, as_admin, earlier, unread_labels=unread(await portion_id(db_session, portioned, 10)))
    assert response.status_code == 200, response.text
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, range(1, 11))
    await submit(client, as_admin, execution)
    return {"execution": execution, "item": item, "portion_id": await portion_id(db_session, portioned, 10)}


async def test_a_used_label_found_and_returned(client, as_admin, db_session, sauce, portioned, found_after_a_count):
    """Case 17 (C16), for a label that left by a count (Stock-Count 31)."""
    found = found_after_a_count
    [pending] = (await pendings(client, as_admin, found["execution"]))["required"]
    refused = await validate(client, as_admin, found["execution"])
    response = await validate(
        client, as_admin, found["execution"], found_labels=[{"portion_id": found["portion_id"], "action": "return"}]
    )

    assert (pending["kind"], pending["label"]["label_code"], pending["quantity"]) == ("used_label_found", "OP-2026-084-10", "0.500")
    assert (refused.status_code, error(refused)["details"][0]["field"]) == (409, "used_label_found")
    assert response.status_code == 200, response.text
    [line] = [line for line in await count_lines(db_session, sauce) if line.reference_id == uuid.UUID(found["execution"]["id"])]
    assert (line.movement_type, line.quantity) == ("count_surplus", Decimal(500))
    assert await portion_status(db_session, portioned, 10) == "stored"
    assert (await label_row(db_session, found["item"], portioned, 10)).outcome == "found_returned"
    await assert_labels_match(db_session, portioned)


async def test_a_used_label_found_and_justified(client, as_admin, db_session, sauce, portioned, found):
    """Case 18."""
    without = await validate(
        client, as_admin, found["execution"], found_labels=[{"portion_id": found["portion_id"], "action": "justify"}]
    )
    response = await validate(
        client, as_admin, found["execution"],
        found_labels=[{"portion_id": found["portion_id"], "action": "justify", "reason": "Pote vazio na geladeira"}],
    )  # fmt: skip

    assert (without.status_code, error(without)["code"]) == (422, "VALIDATION_ERROR")
    assert response.status_code == 200, response.text
    assert await count_lines(db_session, sauce) == []
    row = await label_row(db_session, found["item"], portioned, 10)
    assert (row.outcome, row.outcome_quantity, row.outcome_reason) == ("found_justified", 0, "Pote vazio na geladeira")


async def test_sc28_a_returned_label_in_the_trail(client, as_admin, sauce, portioned, found_after_a_count):
    """Stock-Count 28, case 07 (the label part)."""
    found = found_after_a_count
    response = await validate(
        client, as_admin, found["execution"], found_labels=[{"portion_id": found["portion_id"], "action": "return"}]
    )
    assert response.status_code == 200, response.text

    data = (await client.get(f"{EXECUTIONS_URL}/{found['execution']['id']}/events", headers=as_admin)).json()["data"]

    assert [event["event_type"] for event in data[:2]] == ["validated", "label_returned"]
    returned = data[1]
    assert (returned["item"]["name"], returned["actor_name"], returned["reason"]) == ("Molho", "Admin A", None)
    assert returned["details"] == {"lot_code": "OP-2026-084", "label": "Porção 10 de 10", "quantity": "0.500", "unit": "kg"}


async def test_sc28_a_justified_label_stays_in_the_details(client, as_admin, sauce, portioned, found):
    """Stock-Count 28, case 09."""
    response = await validate(
        client, as_admin, found["execution"],
        found_labels=[{"portion_id": found["portion_id"], "action": "justify", "reason": "Pote vazio na geladeira"}],
    )  # fmt: skip
    assert response.status_code == 200, response.text

    data = (await client.get(f"{EXECUTIONS_URL}/{found['execution']['id']}/events", headers=as_admin)).json()["data"]

    assert "label_returned" not in [event["event_type"] for event in data]
    assert data[0]["details"]["found_justified"] == 1


async def test_a_found_label_returned_by_the_kitchen(client, as_admin, as_cook, db_session, sauce, portioned, found):
    """Case 19 (C22): the pendency goes away and nothing comes back twice."""
    await legacy_return(db_session, found["use"])

    seen = await pendings(client, as_admin, found["execution"])
    response = await validate(
        client, as_admin, found["execution"], found_labels=[{"portion_id": found["portion_id"], "action": "return"}]
    )

    assert seen["required"] == []
    assert response.status_code == 200, response.text
    assert await count_lines(db_session, sauce) == []
    await assert_labels_match(db_session, portioned)


async def test_the_unlotted_changed(client, as_admin, db_session, sauce, add_movement):
    """Case 20."""
    await add_movement(sauce, quantity="1000", total_value=Decimal("12.80"), unit_cost=Decimal("0.0128"), average_cost_after=Decimal("0.0128"))
    execution, [item] = await start_count(client, as_admin, [sauce])
    await measured(client, as_admin, execution, item, unit("1", "kg"))
    await add_movement(sauce, movement_type="stock_adjustment", quantity="-100", reason="Ajuste antigo")
    await submit(client, as_admin, execution)

    [pending] = (await pendings(client, as_admin, execution))["required"]

    assert (pending["kind"], pending["reason"]) == ("recount", "unlotted_changed")


async def test_the_unlotted_part(client, as_admin, db_session, sauce, add_movement):
    """Case 21."""
    await add_movement(sauce, quantity="1000", total_value=Decimal("12.80"), unit_cost=Decimal("0.0128"), average_cost_after=Decimal("0.0128"))
    execution, [item] = await start_count(client, as_admin, [sauce])
    await measured(client, as_admin, execution, item, unit("0.8", "kg"))
    await submit(client, as_admin, execution)

    await validate(client, as_admin, execution)

    [line] = await count_lines(db_session, sauce)
    assert (line.quantity, line.total_value) == (Decimal(-200), Decimal("-2.56"))


async def test_a_pot_discarded_before_the_validation(client, as_admin, db_session, sauce, whole):
    """Case 22: the weighed shortage would leave a discarded lot negative."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read(client, as_admin, execution, item, whole, weight="4", weight_unit="kg")
    await submit(client, as_admin, execution)
    await expire(db_session, whole)
    assert (await client.post(f"/api/v1/inventory/lots/{whole.id}/discard", json={"justification": "Validade vencida na câmara"}, headers=as_admin)).status_code == 200

    response = await validate(client, as_admin, execution)

    assert (response.status_code, error(response)["code"]) == (409, "COUNT_BALANCE_NEGATIVE")
    assert await count_lines(db_session, sauce) == []


# --- the whole count --------------------------------------------------------------------------


async def test_complete_or_partial(client, as_admin, db_session, tomato, make_item, with_cost):
    """Case 23 (decision 115, R18)."""
    onion = await make_item(name="Cebola")
    await with_cost(onion, 1000, "0.005")
    complete, items = await start_count(client, as_admin, [tomato, onion])
    for row, quantity in zip(items, ("10", "1"), strict=True):
        await measured(client, as_admin, complete, row, unit(quantity, "kg"))
    await submit(client, as_admin, complete)
    seen = await pendings(client, as_admin, complete)
    await make_item(name="Pimenta")  # created after the start: the first count is partial now
    first = await validate(client, as_admin, complete)
    # The second count starts after the first closing is validated (one closing is open at a time)
    excluded, rows = await start_count(client, as_admin, [tomato, onion])
    await measured(client, as_admin, excluded, rows[0], unit("10", "kg"))
    await client.post(f"{item_url(excluded, rows[1])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await submit(client, as_admin, excluded)
    second = await validate(client, as_admin, excluded)

    assert (seen["completeness"], seen["missing_items"]) == ("complete", 0)
    assert [(r.json()["data"]["completeness"], r.json()["data"]["missing_items"]) for r in (first, second)] == [
        ("partial", 1), ("partial", 2),
    ]  # fmt: skip


async def test_an_old_cause_and_a_foreign_resolution(client, as_admin, tomato):
    """Case 24 (decision 53, D4)."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("9", "kg"))
    await submit(client, as_admin, execution)

    old = await validate(client, as_admin, execution, causes=[{"item_id": item["id"], "cause": "count_error"}])
    surplus = await validate(client, as_admin, execution, accepted_surpluses=[{"item_id": str(uuid.uuid4()), "reason": REASON}])
    label = await validate(client, as_admin, execution, found_labels=[{"portion_id": str(uuid.uuid4()), "action": "return"}])
    gone = await validate(client, as_admin, execution, accepted_surpluses=[{"item_id": item["id"], "reason": REASON}])

    assert (old.status_code, error(old)["code"]) == (422, "VALIDATION_ERROR")
    assert [(r.status_code, error(r)["code"], error(r)["field"]) for r in (surplus, label)] == [
        (422, "PENDING_ITEM_INVALID", "accepted_surpluses"), (422, "PENDING_ITEM_INVALID", "found_labels"),
    ]  # fmt: skip
    assert gone.status_code == 200  # an acceptance with nothing to accept is ignored


async def test_validate_twice_writes_once(client, as_admin, db_session, tomato):
    """Case 25."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("7", "kg"))
    await submit(client, as_admin, execution)

    answers = [await validate(client, as_admin, execution), await validate(client, as_admin, execution)]

    assert [answer.status_code for answer in answers] == [200, 200]
    assert len(await count_lines(db_session, tomato)) == 1


async def test_roles_and_tenants(client, as_admin, as_stockist, as_admin_b, tomato):
    """Case 26."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("7", "kg"))
    await submit(client, as_admin, execution)
    url = f"{EXECUTIONS_URL}/{execution['id']}"

    answers = [
        await validate(client, as_stockist, execution),
        await client.get(f"{url}/pendings", headers=as_stockist),
        await validate(client, as_admin_b, execution),
        await client.get(f"{url}/pendings", headers=as_admin_b),
    ]

    assert [answer.status_code for answer in answers] == [403, 403, 404, 404]


async def test_the_trail(client, as_admin, db_session, tomato):
    """Case 27."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("7", "kg"))
    await submit(client, as_admin, execution)

    await validate(client, as_admin, execution)

    event = await db_session.scalar(
        select(StockCountEvent).where(StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == "validated")
    )
    assert event.details == {
        "items": 1, "lines": 1, "purchases_attested": True, "completeness": "complete",
        "accepted_surpluses": 0, "found_returned": 0, "found_justified": 0,
    }  # fmt: skip
    [row] = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=as_admin)).json()["data"]
    assert (row["written_quantity"], row["written_value"]) == ("-3.000", "-60.00")


async def test_an_inactive_item(client, as_admin, db_session, tomato):
    """Case 28."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("7", "kg"))
    await submit(client, as_admin, execution)
    tomato.is_active = False
    await db_session.flush()

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200, response.text
    assert len(await count_lines(db_session, tomato)) == 1


async def test_the_cut_is_the_first_submission(client, as_admin, db_session, tomato):
    """Case 29 (decision 119)."""
    execution, [item] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, execution, item, unit("7", "kg"))
    await submit(client, as_admin, execution)
    first = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]
    recount = await client.post(f"{item_url(execution, item)}/recount", json={"version": 2, "reason": "Conferir de novo"}, headers=as_admin)
    await measured(client, as_admin, execution, recount.json()["data"], unit("8", "kg"))
    await submit(client, as_admin, execution)

    response = await validate(client, as_admin, execution)

    data = response.json()["data"]
    assert data["cut_at"] == first["cut_at"] and data["submitted_at"] != first["submitted_at"]
    [line] = await count_lines(db_session, tomato)
    assert line.effective_at.isoformat().replace("+00:00", "Z")[:19] == first["cut_at"][:19]
    assert line.quantity == Decimal(-2000)


# --- Stock-Count 16, Revision 8 (D5): read_reversals and password --------------------------------------


@pytest.fixture
def manager(admin_password):  # noqa: F811
    """An admin with a real password hash: the reversal of a reading asks for it."""
    return admin_password["headers"]


async def reversal_lines(db_session, item) -> list[StockMovement]:
    stmt = select(StockMovement).where(StockMovement.item_id == item.id, StockMovement.movement_type == "reversal")
    return list(await db_session.scalars(stmt.execution_options(populate_existing=True)))


async def status_of_count(db_session, execution: dict) -> str:
    from src.modules.stock_count.database.model import StockCountExecution

    row = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)
    return row.status


async def test_d5_a_reading_reversed_in_the_validation(client, manager, db_session, sauce, portioned, found):
    """Case 20, right password: the reversal of the reading is written with the validation."""
    response = await validate(
        client, manager, found["execution"], read_reversals=[found["portion_id"]], password=ADMIN_PASSWORD
    )

    assert response.status_code == 200, response.text
    [back] = await reversal_lines(db_session, sauce)
    assert (back.quantity, back.total_value, back.origin) == (Decimal(500), Decimal("6.40"), None)
    assert await count_lines(db_session, sauce) == []  # the count writes nothing for the label
    assert await portion_status(db_session, portioned, 10) == "stored"
    assert (await label_row(db_session, found["item"], portioned, 10)).outcome is None
    await assert_labels_match(db_session, portioned)
    event = await db_session.scalar(
        select(StockCountEvent).where(
            StockCountEvent.execution_id == uuid.UUID(found["execution"]["id"]), StockCountEvent.event_type == "validated"
        )
    )
    assert event.details["read_reversed"] == 1 and event.details["found_returned"] == 0


async def test_d5_the_pendency_goes_away_without_a_recount(
    client, manager, db_session, sauce, portioned, found
):
    """The pendency goes away with the reversal and the item is not sent to a recount."""
    seen = await pendings(client, manager, found["execution"])
    response = await validate(
        client, manager, found["execution"], read_reversals=[found["portion_id"]], password=ADMIN_PASSWORD
    )

    assert [pending["kind"] for pending in seen["required"]] == ["used_label_found"]
    assert response.status_code == 200, response.text
    assert response.json()["data"]["status"] == "completed"


async def test_d5_a_wrong_password_writes_nothing(client, manager, db_session, sauce, portioned, found):
    """Case 20, wrong password: the whole validation is refused."""
    response = await validate(
        client, manager, found["execution"], read_reversals=[found["portion_id"]], password="Errada@2026"
    )

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "INVALID_PASSWORD", "password")
    assert await reversal_lines(db_session, sauce) == []
    assert await count_lines(db_session, sauce) == []
    assert await portion_status(db_session, portioned, 10) == "used"
    assert await status_of_count(db_session, found["execution"]) == "awaiting_validation"


async def test_d5_the_two_fields_come_together(client, manager, found):
    """`read_reversals` without `password`, and `password` without `read_reversals`, are refused."""
    only_list = await validate(client, manager, found["execution"], read_reversals=[found["portion_id"]])
    only_password = await validate(client, manager, found["execution"], password=ADMIN_PASSWORD)

    assert [(r.status_code, error(r)["code"]) for r in (only_list, only_password)] == [(422, "VALIDATION_ERROR")] * 2


async def test_d5_a_label_once_and_not_also_found_labels(client, manager, found):
    twice = await validate(
        client, manager, found["execution"], read_reversals=[found["portion_id"]] * 2, password=ADMIN_PASSWORD
    )
    both = await validate(
        client, manager, found["execution"], read_reversals=[found["portion_id"]], password=ADMIN_PASSWORD,
        found_labels=[{"portion_id": found["portion_id"], "action": "return"}],
    )  # fmt: skip

    assert [(r.status_code, error(r)["code"]) for r in (twice, both)] == [(422, "VALIDATION_ERROR")] * 2


async def test_d5_only_a_used_label_found_in_this_count(client, manager, db_session, sauce, portioned, found):
    """A label of this count that is in stock, and one that is not of the count: nothing is written."""
    stored = (await client.get(f"{item_url(found['execution'], found['item'])}/labels", headers=manager)).json()["data"][0]["portion_id"]

    for portion_id in (stored, str(uuid.uuid4())):
        response = await validate(client, manager, found["execution"], read_reversals=[portion_id], password=ADMIN_PASSWORD)

        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "PENDING_ITEM_INVALID", "read_reversals",
        )  # fmt: skip
    assert await reversal_lines(db_session, sauce) == []


async def test_d5_a_label_that_left_by_another_line_is_refused(client, manager, db_session, sauce, portioned, found, monkeypatch):
    """The exit is a loss, not a reading: there is no reading to reverse (the admin reverses the loss)."""
    from src.modules.inventory.public import LabelExit, LabelExitKind
    from src.modules.stock_count.services import validation

    real = validation.get_label_exits

    async def as_loss(session, ctx, portion_ids):
        return {key: LabelExit(LabelExitKind.LOSS, None, value.movement_id) for key, value in (await real(session, ctx, portion_ids)).items()}

    monkeypatch.setattr(validation, "get_label_exits", as_loss)

    response = await validate(client, manager, found["execution"], read_reversals=[found["portion_id"]], password=ADMIN_PASSWORD)

    assert (response.status_code, error(response)["code"]) == (422, "PENDING_ITEM_INVALID")
    assert await reversal_lines(db_session, sauce) == []
    assert await portion_status(db_session, portioned, 10) == "used"


async def test_d5_a_refused_validation_keeps_the_reading(client, manager, db_session, sauce, portioned, found):
    """Another refusal of the validation (here, the purchases not attested) undoes nothing and writes nothing."""
    response = await validate(
        client, manager, found["execution"], read_reversals=[found["portion_id"]], password=ADMIN_PASSWORD, purchases_attested=False
    )

    assert response.status_code == 422
    assert await reversal_lines(db_session, sauce) == []
    assert await portion_status(db_session, portioned, 10) == "used"


async def test_d5_a_refusal_after_the_reversal_undoes_it(client, manager, db_session, sauce, portioned, found, monkeypatch):
    """All or nothing: the reversal was written, then something refused; nothing stays."""
    from src.modules.inventory import errors as inventory_errors
    from src.modules.stock_count.services import validation

    real = validation.reverse_label_reading

    async def written_then_refused(session, ctx, use_id, *, reason):
        await real(session, ctx, use_id, reason=reason)
        raise inventory_errors.label_reversal_not_allowed()

    monkeypatch.setattr(validation, "reverse_label_reading", written_then_refused)

    response = await validate(client, manager, found["execution"], read_reversals=[found["portion_id"]], password=ADMIN_PASSWORD)

    assert response.status_code >= 400
    await db_session.refresh(sauce)  # the savepoint rollback expired what the session holds
    await db_session.refresh(portioned)
    assert await reversal_lines(db_session, sauce) == []
    assert await portion_status(db_session, portioned, 10) == "used"
    assert await status_of_count(db_session, found["execution"]) == "awaiting_validation"
