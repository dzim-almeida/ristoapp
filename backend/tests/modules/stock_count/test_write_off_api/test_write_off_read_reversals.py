"""Reversal of a reading in the validation, with the password (Stock-Count 16, Revision 8, D5)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountEvent
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.inventory.test_label_use_api import assert_labels_match
from tests.modules.stock_count.conftest import error
from tests.modules.stock_count.test_count_markers_api import item_url
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    count_lines,
    found,
    label_row,
    manager,
    pendings,
    portion_status,
    portioned,
    reversal_lines,
    sauce,
    status_of_count,
    validate,
)


pytestmark = pytest.mark.anyio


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
