"""Reverse a validated count (Stock-Count 17 §10)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import InventoryItem, StockLot, StockMovement
from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.inventory.label_helpers import legacy_pot_read, used
from tests.modules.inventory.test_label_use_api import assert_labels_match
from tests.modules.production.conftest import ORDERS_URL, kitchen, open_order  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.stock_count.conftest import error, start_count, unit
from tests.modules.stock_count.test_count_labels_api import read
from tests.modules.stock_count.test_count_markers_api import live, submit
from tests.modules.stock_count.write_off_helpers import (
    EXECUTIONS_URL,
    count_lines,
    measured,
    pendings,
    portion_id,
    portion_status,
    read_all,
    validate,
)

pytestmark = pytest.mark.anyio

REASON = "Contagem lançada errada"


def reverse(client, headers, execution, *, password: str = ADMIN_PASSWORD, reason: str = REASON):
    return client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/reversal", json={"password": password, "reason": reason}, headers=headers
    )


async def counted(client, headers, item, quantity: str, **body) -> tuple[dict, dict]:
    """A raw item counted and validated: (execution, count item)."""
    execution, [row] = await start_count(client, headers, [item])
    await measured(client, headers, execution, row, unit(quantity, "kg"))
    await submit(client, headers, execution)
    response = await validate(client, headers, execution, **body)
    assert response.status_code == 200, response.text
    return execution, row


async def balance_of(db_session, item) -> Decimal:
    return await db_session.scalar(
        select(StockMovement.balance_after)
        .where(StockMovement.item_id == item.id)
        .order_by(StockMovement.entry_number.desc())
        .limit(1)
        .execution_options(populate_existing=True)
    )


async def counted_at(db_session, item):
    return await db_session.scalar(
        select(InventoryItem.last_counted_at).where(InventoryItem.id == item.id).execution_options(populate_existing=True)
    )


async def reversals(db_session, item) -> list[StockMovement]:
    return [line for line in await count_lines(db_session, item) if line.movement_type == "reversal"]


@pytest.fixture
async def tomato(make_item, with_cost):
    """10 kg at R$ 20.00/kg."""
    item = await make_item(name="Tomate")
    await with_cost(item, 10000, "0.02")
    return item


@pytest.fixture
def manager(admin_password):  # noqa: F811
    return admin_password["headers"]


async def test_a_raw_item(client, as_admin, manager, db_session, tomato):
    """Case 01."""
    execution, row = await counted(client, as_admin, tomato, "7")
    cut = (await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)).cut  # Stock-Count 51

    response = await reverse(client, manager, execution)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["status"], data["reversed_by_name"], data["reversal_reason"]) == ("completed", "Gerente A", REASON)
    assert data["reversed_at"] is not None
    [line] = await reversals(db_session, tomato)
    assert (line.quantity, line.total_value, line.effective_at) == (Decimal(3000), Decimal("60.00"), cut)
    assert line.reason == f"Estorno da contagem {execution['code']}: {REASON}"
    assert await balance_of(db_session, tomato) == Decimal(10000)
    event = await db_session.scalar(
        select(StockCountEvent).where(
            StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == "reversed"
        )
    )
    assert (event.actor_name, event.reason, event.details) == ("Gerente A", REASON, {"items": 1, "lines": 1})


async def test_a_count_without_difference(client, as_admin, manager, db_session, tomato):
    """Case 02."""
    execution, _ = await counted(client, as_admin, tomato, "10")
    assert await counted_at(db_session, tomato) is not None

    response = await reverse(client, manager, execution)

    assert response.status_code == 200, response.text
    assert await reversals(db_session, tomato) == []
    assert await counted_at(db_session, tomato) is None


async def test_the_last_count_goes_back(client, as_admin, manager, db_session, tomato):
    """Case 03: back to the previous count; past a reversed one, to the one before it."""
    first, first_row = await counted(client, as_admin, tomato, "9")
    second, _ = await counted(client, as_admin, tomato, "8")

    assert (await reverse(client, manager, second)).status_code == 200
    assert await counted_at(db_session, tomato) == (await live(db_session, first_row)).marked_at
    assert (await reverse(client, manager, first)).status_code == 200
    assert await counted_at(db_session, tomato) is None
    assert await balance_of(db_session, tomato) == Decimal(10000)


@pytest.fixture
async def sauce(make_item):
    return await make_item(name="Molho", kind="semi_prepared")


@pytest.fixture
async def portioned(sauce, make_lot):
    """5 kg in 10 portions of 0.5 kg, R$ 12.80/kg."""
    return await make_lot(sauce, code="OP-2026-084", quantity=5000, portions=(10, "500"), cost="0.0128")


async def found_and_missing(client, as_admin, as_stockist, db_session, sauce, portioned) -> dict:
    """C24: portion 10 left by an earlier count (not found there) and is found in this one; portion 9 is not read here."""
    earlier, [row] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, earlier, row, portioned, range(1, 10))
    await submit(client, as_admin, earlier)
    ten, nine = await portion_id(db_session, portioned, 10), await portion_id(db_session, portioned, 9)
    assert (await validate(client, as_admin, earlier, unread_labels=[{"portion_id": ten}])).status_code == 200
    execution, [item] = await start_count(client, as_admin, [sauce])
    await read_all(client, as_admin, execution, item, portioned, [*range(1, 9), 10])
    await submit(client, as_admin, execution)
    response = await validate(
        client, as_admin, execution, found_labels=[{"portion_id": ten, "action": "return"}], unread_labels=[{"portion_id": nine}]
    )
    assert response.status_code == 200, response.text
    return execution


async def test_c24_the_labels_come_back(client, as_admin, as_stockist, manager, db_session, sauce, portioned):
    """Case 04."""
    execution = await found_and_missing(client, as_admin, as_stockist, db_session, sauce, portioned)
    assert (await portion_status(db_session, portioned, 9), await portion_status(db_session, portioned, 10)) == ("used", "stored")

    response = await reverse(client, manager, execution)

    assert response.status_code == 200, response.text
    assert (await portion_status(db_session, portioned, 9), await portion_status(db_session, portioned, 10)) == ("stored", "used")
    assert sorted(line.quantity for line in await reversals(db_session, sauce)) == [Decimal(-500), Decimal(500)]
    await assert_labels_match(db_session, portioned)


async def test_c25_a_returned_label_read_again(client, as_admin, as_cook, manager, db_session, sauce, portioned, as_stockist):
    """Case 05."""
    execution = await found_and_missing(client, as_admin, as_stockist, db_session, sauce, portioned)
    await used(client, as_stockist, portioned, 10)

    response = await reverse(client, manager, execution)

    assert (response.status_code, error(response)["code"]) == (409, "COUNT_REVERSAL_LABELS")
    assert [d["message"] for d in error(response)["details"]] == ["Molho: OP-2026-084-10"]
    assert await reversals(db_session, sauce) == []


async def test_a_surplus_already_used(client, as_admin, as_cook, manager, db_session, sauce, make_lot):
    """Case 06: the pot weighed 0.5 kg above, then read to the end."""
    whole = await make_lot(sauce, code="OP-2026-085", quantity=5000, cost="0.0128")
    execution, [item] = await start_count(client, as_admin, [sauce])
    assert (await read(client, as_admin, execution, item, whole, weight="5.5", weight_unit="kg")).status_code == 201
    await submit(client, as_admin, execution)
    pot = [{"portion_id": await portion_id(db_session, whole, 1), "reason": "Pote mais cheio que o registrado", "reissue_label": False}]
    assert (await validate(client, as_admin, execution, irregular_pots=pot)).status_code == 200
    await legacy_pot_read(db_session, whole, "5.5")
    assert await db_session.scalar(select(StockLot.balance).where(StockLot.id == whole.id).execution_options(populate_existing=True)) == 0

    response = await reverse(client, manager, execution)

    assert (response.status_code, error(response)["code"]) == (409, "COUNT_REVERSAL_BALANCE")
    assert [d["message"] for d in error(response)["details"]] == ["Molho"]


@pytest.mark.parametrize("later", ["6", "7"])
async def test_a_later_count(client, as_admin, manager, db_session, tomato, later):
    """Cases 07 and 08 (D1): with a line or without one; reversed first, it goes."""
    first, _ = await counted(client, as_admin, tomato, "7")
    second, _ = await counted(client, as_admin, tomato, later)

    refused = await reverse(client, manager, first)
    assert (await reverse(client, manager, second)).status_code == 200
    accepted = await reverse(client, manager, first)

    assert (refused.status_code, error(refused)["code"]) == (409, "COUNT_SUPERSEDED")
    assert [d["message"] for d in error(refused)["details"]] == ["Tomate"]
    assert accepted.status_code == 200, accepted.text
    assert await balance_of(db_session, tomato) == Decimal(10000)


async def test_password_and_reason(client, as_admin, manager, db_session, tomato):
    """Case 09."""
    execution, _ = await counted(client, as_admin, tomato, "7")

    wrong = await reverse(client, manager, execution, password="Errada@2026")
    short = await reverse(client, manager, execution, reason="ab")

    assert (wrong.status_code, error(wrong)["code"], error(wrong)["field"]) == (422, "INVALID_PASSWORD", "password")
    assert (short.status_code, error(short)["code"]) == (422, "VALIDATION_ERROR")
    assert await reversals(db_session, tomato) == []


async def test_status(client, as_admin, manager, tomato):
    """Case 10."""
    open_, [row] = await start_count(client, as_admin, [tomato])
    not_completed = await reverse(client, manager, open_)
    await measured(client, as_admin, open_, row, unit("7", "kg"))
    await submit(client, as_admin, open_)
    await validate(client, as_admin, open_)
    assert (await reverse(client, manager, open_)).status_code == 200

    again = await reverse(client, manager, open_)

    assert (not_completed.status_code, error(not_completed)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert (again.status_code, error(again)["code"]) == (409, "COUNT_ALREADY_REVERSED")


async def test_roles_and_tenants(client, as_admin, as_stockist, as_admin_b, tomato):
    """Case 11."""
    execution, _ = await counted(client, as_admin, tomato, "7")

    answers = [await reverse(client, headers, execution) for headers in (as_stockist, as_admin_b)]

    assert [answer.status_code for answer in answers] == [403, 404]


async def test_list_and_detail(client, as_admin, manager, tomato):
    """Case 12."""
    execution, _ = await counted(client, as_admin, tomato, "7")
    await reverse(client, manager, execution)

    detail = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]
    listed = (await client.get(EXECUTIONS_URL, params={"status": "completed"}, headers=as_admin)).json()["data"]

    assert (detail["reversed_by_name"], detail["reversal_reason"]) == ("Gerente A", REASON)
    [row] = [row for row in listed if row["id"] == execution["id"]]
    assert row["reversed_at"] == detail["reversed_at"] is not None
    assert "reversal_reason" not in row


async def test_the_consumption_window(client, as_admin, manager, kitchen, open_order):  # noqa: F811
    """Case 13: past a reversed count, the window starts at the count before it."""
    tomato = kitchen["tomate"]
    await counted(client, as_admin, tomato, "50")
    order = await open_order(kitchen["molho"], "15")
    response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": "15"}, headers=as_admin)
    assert response.status_code == 200, response.text
    second, _ = await counted(client, as_admin, tomato, "50")
    assert (await reverse(client, manager, second)).status_code == 200

    third, [row] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, third, row, unit("50", "kg"))
    await submit(client, as_admin, third)

    kinds = [warning["kind"] for warning in (await pendings(client, as_admin, third))["warnings"]]
    assert "consumption_below_estimate" in kinds


async def test_a_count_open_while_reversing(client, as_admin, manager, tomato):
    """Case 14: the reversal moved the ledger after its marker."""
    first, _ = await counted(client, as_admin, tomato, "7")
    second, [row] = await start_count(client, as_admin, [tomato])
    await measured(client, as_admin, second, row, unit("7", "kg"))
    assert (await reverse(client, manager, first)).status_code == 200
    await submit(client, as_admin, second)

    [pending] = (await pendings(client, as_admin, second))["required"]

    assert (pending["kind"], pending["reason"]) == ("recount", "reversal")
