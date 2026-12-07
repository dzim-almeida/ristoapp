"""Pots weighed above their balance (Stock-Count 31 §10, cases 10 to 17; count decision 153)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLot
from src.modules.stock_count.database.model import StockCountEvent
from tests.modules.stock_count.conftest import error, start_count, unit
from tests.modules.stock_count.test_count_labels_api import read
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.test_write_off_api import (  # noqa: F401
    EXECUTIONS_URL,
    count_lines,
    label_row,
    measured,
    pendings,
    portion_id,
    portion_status,
    sauce,
    validate,
)

pytestmark = pytest.mark.anyio

LOTS_URL = "/api/v1/inventory/lots"
REASON = "Pote reenchido na câmara"


@pytest.fixture
async def pot(sauce, make_lot):  # noqa: F811
    """A pot of 2 kg, R$ 12.80/kg."""
    return await make_lot(sauce, code="OP-2026-086", quantity=2000, cost="0.0128")


async def weighed(client, headers, sauce, pot, kilos: str):  # noqa: F811
    """A count with the pot weighed, submitted."""
    execution, [item] = await start_count(client, headers, [sauce])
    response = await read(client, headers, execution, item, pot, weight=kilos, weight_unit="kg")
    assert response.status_code == 201, response.text
    await submit(client, headers, execution)
    return execution, item


def accept(portion: str, **fields) -> dict:
    return {"portion_id": portion, "reason": REASON} | fields


async def test_a_pot_up_to_five_percent_above_is_not_a_pendency(client, as_admin, db_session, sauce, pot):  # noqa: F811
    """Case 10: 2 kg weighed 2.1 kg."""
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.1")

    data = await pendings(client, as_admin, execution)
    response = await validate(client, as_admin, execution)

    assert data["required"] == [] and data["unread_labels"] == []
    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert (line.movement_type, line.quantity) == ("count_surplus", Decimal(100))


async def test_a_pot_more_than_five_percent_above_is_a_pendency(client, as_admin, db_session, sauce, pot):  # noqa: F811
    """Case 11: 2.2 kg is 0.2 kg above, and the tolerance is 0.1 kg."""
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.2")

    [pending] = (await pendings(client, as_admin, execution))["required"]

    assert (pending["kind"], pending["quantity"], pending["tolerance"]) == ("pot_irregular", "0.200", "0.100")
    assert (pending["label"]["label_code"], pending["item"]["name"]) == ("OP-2026-086-1", "Molho")


async def test_validating_without_resolving_the_pot_is_refused(client, as_admin, db_session, sauce, pot):  # noqa: F811
    """Case 12."""
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.2")

    response = await validate(client, as_admin, execution)

    assert (response.status_code, error(response)["code"]) == (409, "VALIDATION_PENDINGS")
    assert [(d["field"], d["message"]) for d in error(response)["details"]] == [("pot_irregular", "Molho: OP-2026-086-1")]
    assert await count_lines(db_session, sauce) == []


async def test_accepting_the_pot_with_a_new_label(client, as_admin, db_session, sauce, pot):  # noqa: F811
    """Case 13: the surplus is written, the label waits for the print, the trail has the event."""
    execution, item = await weighed(client, as_admin, sauce, pot, "2.2")

    response = await validate(client, as_admin, execution, irregular_pots=[accept(await portion_id(db_session, pot, 1))])

    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert (line.movement_type, line.quantity) == ("count_surplus", Decimal(200))
    assert await portion_status(db_session, pot, 1) == "label_pending"
    row = await label_row(db_session, item, pot, 1)
    assert (row.outcome, row.outcome_quantity, row.outcome_reason, row.label_reissued) == ("pot", Decimal(200), REASON, True)
    [event] = (
        await db_session.scalars(
            select(StockCountEvent).where(StockCountEvent.event_type == "pot_accepted").execution_options(populate_existing=True)
        )
    ).all()
    assert event.reason == REASON
    assert event.details == {
        "lot_code": "OP-2026-086", "label": row.label, "weight": "2.200", "balance": "2.000", "unit": "kg", "reissue_label": True,
    }  # fmt: skip
    assert await db_session.scalar(select(StockLot.balance).where(StockLot.id == pot.id).execution_options(populate_existing=True)) == 2200


async def test_accepting_the_pot_without_a_new_label(client, as_admin, db_session, sauce, pot):  # noqa: F811
    """Case 14."""
    execution, item = await weighed(client, as_admin, sauce, pot, "2.2")

    response = await validate(
        client, as_admin, execution, irregular_pots=[accept(await portion_id(db_session, pot, 1), reissue_label=False)]
    )

    assert response.status_code == 200, response.text
    assert await portion_status(db_session, pot, 1) == "stored"
    assert (await label_row(db_session, item, pot, 1)).label_reissued is False


async def test_a_pot_that_is_not_irregular_cannot_be_accepted(client, as_admin, db_session, sauce, pot):  # noqa: F811
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.1")

    response = await validate(client, as_admin, execution, irregular_pots=[accept(await portion_id(db_session, pot, 1))])

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "PENDING_ITEM_INVALID", "irregular_pots",
    )  # fmt: skip
    assert await count_lines(db_session, sauce) == []


@pytest.mark.parametrize("bad", [{"reason": "curto"}, {"unknown": 1}], ids=["short_reason", "extra_field"])
async def test_the_acceptance_needs_a_reason(client, as_admin, db_session, sauce, pot, bad):  # noqa: F811
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.2")

    response = await validate(client, as_admin, execution, irregular_pots=[accept(await portion_id(db_session, pot, 1), **bad)])

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert await count_lines(db_session, sauce) == []


async def test_a_recount_takes_the_pot_off_the_list(client, as_admin, db_session, sauce, pot, add_movement):  # noqa: F811
    """Case 15: an item that must be counted again is a "recount" pendency only: its pot is not listed (nothing else counts)."""
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read(client, as_admin, execution, item, pot, weight="2.2", weight_unit="kg")
    await submit(client, as_admin, execution)
    before = [pending["kind"] for pending in (await pendings(client, as_admin, execution))["required"]]
    await add_movement(
        sauce, movement_type="count_consumption", origin="stock_count", reference_id=uuid.uuid4(), reference_code="CT-9999",
        quantity="-500", reason="Contagem CT-9999",
    )  # fmt: skip

    data = await pendings(client, as_admin, execution)

    assert before == ["pot_irregular"]
    assert [(pending["kind"], pending["reason"]) for pending in data["required"]] == [("recount", "other_count")]


async def test_only_the_unlotted_part_has_the_surplus_tolerance(client, as_admin, db_session, sauce, pot, add_movement):  # noqa: F811
    """Case 16 (49 and 50): 1 kg unlotted, 2 kg in the pot; "Sem lote" 40 g above, tolerance 30 g, pot within 5%."""
    await add_movement(sauce, quantity="1000", total_value=Decimal("12.80"), unit_cost=Decimal("0.0128"), average_cost_after=Decimal("0.0128"))
    execution, [item] = await start_count(client, as_admin, [sauce])
    await measured(client, as_admin, execution, item, unit("1.04", "kg"))
    await read(client, as_admin, execution, item, pot, weight="2.1", weight_unit="kg")
    await submit(client, as_admin, execution)

    [pending] = (await pendings(client, as_admin, execution))["required"]

    assert (pending["kind"], pending["quantity"], pending["tolerance"]) == ("surplus_above_tolerance", "0.040", "0.030")


async def test_the_surplus_of_a_pot_is_not_a_surplus_above_the_tolerance(
    client, as_admin, db_session, sauce, pot, add_movement  # noqa: F811
):
    """Case 16 (49 and 50; §6.3): "Sem lote" 20 g above, tolerance 30 g, and the pot 100 g above (within 5%)."""
    await add_movement(sauce, quantity="1000", total_value=Decimal("12.80"), unit_cost=Decimal("0.0128"), average_cost_after=Decimal("0.0128"))
    execution, [item] = await start_count(client, as_admin, [sauce])
    await measured(client, as_admin, execution, item, unit("1.02", "kg"))
    await read(client, as_admin, execution, item, pot, weight="2.1", weight_unit="kg")
    await submit(client, as_admin, execution)

    data = await pendings(client, as_admin, execution)
    response = await validate(client, as_admin, execution)

    assert data["required"] == []
    assert response.status_code == 200, response.text
    assert sorted(line.quantity for line in await count_lines(db_session, sauce)) == [Decimal(20), Decimal(100)]


async def test_keeping_the_current_stock_does_not_reissue_the_label(  # noqa: F811
    client, as_admin, db_session, sauce, pot, add_movement
):
    """"Manter o estoque atual" writes neither the "Sem lote" nor the pots: no new label, and the row says so."""
    await add_movement(sauce, quantity="1000", total_value=Decimal("12.80"), unit_cost=Decimal("0.0128"), average_cost_after=Decimal("0.0128"))
    execution, [item] = await start_count(client, as_admin, [sauce])
    await measured(client, as_admin, execution, item, unit("1.2", "kg"))
    await read(client, as_admin, execution, item, pot, weight="2.2", weight_unit="kg")
    await submit(client, as_admin, execution)

    response = await validate(
        client, as_admin, execution, kept_surpluses=[item["id"]], irregular_pots=[accept(await portion_id(db_session, pot, 1))]
    )

    assert response.status_code == 200, response.text
    assert await portion_status(db_session, pot, 1) == "stored"
    assert (await label_row(db_session, item, pot, 1)).label_reissued is False
    assert await db_session.scalar(select(StockLot.balance).where(StockLot.id == pot.id).execution_options(populate_existing=True)) == 2000


async def test_a_pot_below_its_balance_is_consumption(client, as_admin, db_session, sauce, pot):  # noqa: F811
    """Case 17."""
    execution, _ = await weighed(client, as_admin, sauce, pot, "1.5")

    data = await pendings(client, as_admin, execution)
    response = await validate(client, as_admin, execution)

    assert data["required"] == []
    assert response.status_code == 200, response.text
    [line] = await count_lines(db_session, sauce)
    assert (line.movement_type, line.quantity) == ("count_consumption", Decimal(-500))


async def test_a_validation_repeated_after_accepting_a_pot_writes_once(client, as_admin, db_session, sauce, pot):  # noqa: F811
    """Case 26 (T15): the second answer is the completed count. The simultaneous case is test_two_simultaneous_validations
    of the validation: the lock is on the execution, before the plan, whatever the item."""
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.2")
    body = {"irregular_pots": [accept(await portion_id(db_session, pot, 1))]}

    answers = [await validate(client, as_admin, execution, **body), await validate(client, as_admin, execution, **body)]

    assert [answer.status_code for answer in answers] == [200, 200]
    assert len(await count_lines(db_session, sauce)) == 1
    events = await db_session.scalars(select(StockCountEvent).where(StockCountEvent.event_type == "pot_accepted"))
    assert len(events.all()) == 1


async def events_of(client, headers, execution, event_type: str) -> list[dict]:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/events", headers=headers)
    assert response.status_code == 200, response.text
    return [event for event in response.json()["data"] if event["event_type"] == event_type]


async def test_the_pot_event_says_the_new_label_waits_for_the_print_until_it_is_printed(  # noqa: F811
    client, as_admin, db_session, sauce, pot
):
    """Stock-Count 32 §10.4: `label_pending` follows the label of the lot, read when the trail is read."""
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.2")
    portion = await portion_id(db_session, pot, 1)
    validated = await validate(client, as_admin, execution, irregular_pots=[accept(portion)])
    assert validated.status_code == 200, validated.text

    [before] = await events_of(client, as_admin, execution, "pot_accepted")
    printed = await client.post(f"{LOTS_URL}/{pot.id}/label-prints", json={"portion_ids": [portion]}, headers=as_admin)
    [after] = await events_of(client, as_admin, execution, "pot_accepted")

    assert printed.status_code == 201, printed.text
    assert (before["details"]["reissue_label"], before["details"]["label_pending"]) == (True, True)
    assert (after["details"]["reissue_label"], after["details"]["label_pending"]) == (True, False)


async def test_the_pot_event_has_no_pending_label_when_none_was_asked(client, as_admin, db_session, sauce, pot):  # noqa: F811
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.2")

    response = await validate(
        client, as_admin, execution, irregular_pots=[accept(await portion_id(db_session, pot, 1), reissue_label=False)]
    )
    [event] = await events_of(client, as_admin, execution, "pot_accepted")

    assert response.status_code == 200, response.text
    assert (event["details"]["reissue_label"], event["details"]["label_pending"]) == (False, False)


async def test_other_events_do_not_get_the_label_state(client, as_admin, db_session, sauce, pot):  # noqa: F811
    execution, _ = await weighed(client, as_admin, sauce, pot, "2.2")
    await validate(client, as_admin, execution, irregular_pots=[accept(await portion_id(db_session, pot, 1))])

    [validated] = await events_of(client, as_admin, execution, "validated")

    assert "label_pending" not in validated["details"]
