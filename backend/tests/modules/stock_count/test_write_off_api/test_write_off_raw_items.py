"""Validate and write off raw items (Stock-Count 16 §10)."""

import uuid
from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.inventory.database.model import InventoryItem
from src.modules.stock_count.database.model import StockCountExecution
from tests.modules.stock_count.conftest import error, start_count, unit
from tests.modules.stock_count.test_count_markers_api import live, submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    EXECUTIONS_URL,
    REASON,
    buy,
    count_lines,
    measured,
    pendings,
    stored_item,
    tomato,
    validate,
)


pytestmark = pytest.mark.anyio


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
    stored = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)
    assert (line.effective_at, line.reference_code) == (stored.cut, data["code"])  # the cut is the finalization (Stock-Count 51)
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
