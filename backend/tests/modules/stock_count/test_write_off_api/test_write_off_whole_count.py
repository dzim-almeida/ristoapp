"""The whole count: complete or partial, causes, idempotency, roles, trail and the cut
(Stock-Count 16 §10)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountEvent
from tests.modules.stock_count.conftest import error, start_count, unit
from tests.modules.stock_count.test_count_markers_api import item_url, submit
from tests.modules.stock_count.write_off_helpers import (  # noqa: F401
    EXECUTIONS_URL,
    REASON,
    count_lines,
    measured,
    pendings,
    tomato,
    validate,
)


pytestmark = pytest.mark.anyio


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
