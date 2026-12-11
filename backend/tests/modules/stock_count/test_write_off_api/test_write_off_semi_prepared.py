"""Semi-prepared items: labels read by the kitchen, pots, used labels found in the count and the
unlotted part (Stock-Count 16 §10 and Stock-Count 28)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import StockLot
from tests.modules.inventory.label_helpers import expire, legacy_pot_read, legacy_return, used
from tests.modules.inventory.test_label_use_api import assert_labels_match
from tests.modules.stock_count.conftest import error, start_count, unit
from tests.modules.stock_count.test_count_labels_api import read
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    EXECUTIONS_URL,
    count_lines,
    found,
    found_after_a_count,
    label_row,
    measured,
    pendings,
    portion_id,
    portion_status,
    portioned,
    read_all,
    sauce,
    unread,
    validate,
    whole,
)


pytestmark = pytest.mark.anyio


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
