"""Labels that left without a reading and the labels not found discarded in the validation
(Stock-Count 16 §10 and Revision 7, D4)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution
from tests.modules.inventory.conftest import admin_password  # noqa: F401
from tests.modules.inventory.test_label_use_api import assert_labels_match
from tests.modules.stock_count.test_reversal_api import reverse
from tests.modules.stock_count.conftest import error, start_count
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    EXECUTIONS_URL,
    count_lines,
    discard,
    label_row,
    portion_id,
    manager,
    pendings,
    portion_status,
    portioned,
    read_all,
    sauce,
    status_of_count,
    stored_item,
    unread,
    validate,
    whole,
)


pytestmark = pytest.mark.anyio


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


async def pot_not_found(client, headers, sauce, portioned):
    """A count that read every portion and not the pot."""
    execution, [item] = await start_count(client, headers, [sauce])
    await read_all(client, headers, execution, item, portioned, range(1, 11))
    await submit(client, headers, execution)
    return execution, item


async def test_d4_a_pot_not_found_is_discarded(client, as_admin, db_session, sauce, portioned, whole):
    """Stock-Count 63: what is left of the pot leaves once, as a WASTE line of the count, not as consumption."""
    execution, item = await pot_not_found(client, as_admin, sauce, portioned)

    response = await validate(client, as_admin, execution, discards=[discard(await portion_id(db_session, whole, 1))])

    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert (line.movement_type, line.quantity, line.total_value) == ("waste", Decimal(-5000), Decimal("-64.00"))
    assert (line.reference_id, line.reason) == (uuid.UUID(execution["id"]), "Estragou: Pote com cheiro azedo")
    await db_session.refresh(whole)
    assert whole.balance == 0
    assert await portion_status(db_session, whole, 1) == "used"
    assert (await label_row(db_session, item, whole, 1)).outcome is None
    assert (await stored_item(db_session, item)).written_quantity == Decimal(-5000)
    report = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/report", headers=as_admin)).json()["data"]
    [row] = [row for row in report["items"] if row["item"]["name"] == "Molho"]
    assert row["semi"] == {"read": "0.000", "without_reading": "0.000", "discarded": "5.000", "surplus": "0.000"}


async def test_d4_the_reversal_undoes_the_discard_of_a_pot(client, manager, db_session, sauce, portioned, whole):
    execution, _ = await pot_not_found(client, manager, sauce, portioned)
    assert (await validate(client, manager, execution, discards=[discard(await portion_id(db_session, whole, 1))])).status_code == 200

    response = await reverse(client, manager, execution)

    assert response.status_code == 200, response.text
    await db_session.refresh(whole)
    assert whole.balance == Decimal(5000)
    assert await portion_status(db_session, whole, 1) == "stored"
    assert [line.movement_type for line in await count_lines(db_session, sauce)] == ["waste", "reversal"]


async def test_d4_an_empty_pot_is_not_discarded(client, as_admin, db_session, sauce, portioned, make_lot):
    """Nothing left to discard: the pot is not listed and a discard for it is refused."""
    empty = await make_lot(sauce, code="OP-2026-086", quantity=5000, cost="0.0128")
    empty.balance = Decimal(0)
    await db_session.flush()
    execution, _ = await pot_not_found(client, as_admin, sauce, portioned)

    assert (await pendings(client, as_admin, execution))["unread_labels"] == []
    response = await validate(client, as_admin, execution, discards=[discard(await portion_id(db_session, empty, 1))])

    assert (response.status_code, error(response)["code"]) == (422, "PENDING_ITEM_INVALID")
    assert await count_lines(db_session, sauce) == []


async def test_d4_a_pot_of_another_company_is_not_discarded(client, as_admin, db_session, sauce, portioned, whole, as_admin_b):
    """Tenant isolation: company B cannot reach the count, nor its pot through a count of its own."""
    execution, _ = await pot_not_found(client, as_admin, sauce, portioned)
    pot = await portion_id(db_session, whole, 1)

    other = await validate(client, as_admin_b, execution, discards=[discard(pot)])

    assert other.status_code == 404
    assert await count_lines(db_session, sauce) == []
    assert await portion_status(db_session, whole, 1) == "stored"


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
