"""Recount of one item and of a batch (Stock-Count 06 §10)."""

import uuid

import pytest

from tests.modules.stock_count.conftest import error, save_parts, start_count, submit_count, unit
from tests.modules.team.conftest import create_member
from tests.modules.stock_count.test_validation_api.helpers import (  # noqa: F401
    EXECUTIONS_URL,
    events,
    item_url,
    keys_of,
    pantry,
    recount,
    rounds_of,
    submitted,
)


pytestmark = pytest.mark.anyio


async def test_a_recount(client, as_admin, submitted, db_session):
    """Case 35."""
    execution, items = submitted["execution"], submitted["items"]

    response = await recount(client, as_admin, execution, items[0])

    data = response.json()["data"]
    assert (response.status_code, data["status"], data["version"], data["measurements"]) == (200, "pending", 3, [])
    first, second = await rounds_of(db_session, items[0])
    assert (first.status, second.status, second.kind, second.request_reason) == ("superseded", "open", "recount", "Conferir de novo")
    detail = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]
    assert detail["status"] == "in_progress"
    [event] = await events(db_session, execution, "recount_requested")
    assert (event.count_item_id, event.reason, event.details) == (
        uuid.UUID(items[0]["id"]), "Conferir de novo", {"round": 2, "responsible": "Admin A"},
    )  # fmt: skip


async def test_the_new_round_has_a_new_reference(client, as_admin, submitted, pantry, add_movement, db_session):
    """Case 36."""
    line = await add_movement(pantry["meat"], movement_type="stock_adjustment", reason="Perda", quantity="-500", input_unit="g")

    await recount(client, as_admin, submitted["execution"], submitted["items"][0])

    first, second = await rounds_of(db_session, submitted["items"][0])
    assert (second.reference_balance, second.ledger_marker_start) == (9500, line.entry_number)
    assert first.reference_balance == 10000


async def test_only_the_recounted_item_is_pending(client, as_admin, submitted):
    """Case 37."""
    await recount(client, as_admin, submitted["execution"], submitted["items"][0])

    detail = (await client.get(f"{EXECUTIONS_URL}/{submitted['execution']['id']}", headers=as_admin)).json()["data"]

    assert detail["progress"] == {"total": 3, "counted": 2, "pending": 1, "excluded": 0}


async def test_the_whole_set_is_measured_again(client, as_admin, submitted, db_session):
    """Case 38."""
    item = (await recount(client, as_admin, submitted["execution"], submitted["items"][0])).json()["data"]

    data = await save_parts(client, as_admin, submitted["execution"], item, unit("7", "kg"))

    assert [part["quantity"] for part in data["measurements"]] == ["7.000"]
    rounds = (await client.get(f"{item_url(submitted['execution'], item)}/rounds", headers=as_admin)).json()["data"]
    assert [[part["quantity"] for part in round_["measurements"]] for round_ in rounds] == [["7.000"], ["8.000"]]


async def test_a_recount_reassigns(client, as_admin, stockist_a, submitted, db_session):
    """Case 39."""
    await recount(client, as_admin, submitted["execution"], submitted["items"][0], responsible_id=str(stockist_a[0].id))

    detail = (await client.get(f"{EXECUTIONS_URL}/{submitted['execution']['id']}", headers=as_admin)).json()["data"]
    [card] = detail["groups"]  # the recount reassigns the card of the item, not the count (Stock-Count 51)
    assert (detail["responsible"]["name"], card["responsible"]["name"]) == ("Admin A", "Estoquista A")
    [event] = await events(db_session, submitted["execution"], "assigned")
    assert event.details == {"card": card["name"], "from": "Admin A", "to": "Estoquista A"}


async def test_an_invalid_recount_responsible(client, as_admin, cook_a, submitted, db_session, company_a):
    """Case 40: a cook can hold a card now (Stock-Count 51), an inactive person cannot."""
    gone, _ = await create_member(db_session, company_a, name="Saiu", role="stockist", is_active=False)

    for person in (gone,):
        response = await recount(client, as_admin, submitted["execution"], submitted["items"][0], responsible_id=str(person.id))
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "RECOUNT_RESPONSIBLE_INVALID", "responsible_id",
        )  # fmt: skip


async def test_recounts_that_are_not_allowed(client, as_admin, pantry):
    """Case 41 (a completed execution: case 58, EXECUTION_STATUS_INVALID)."""
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    await save_parts(client, as_admin, execution, items[0], unit("8", "kg"))

    not_submitted = await recount(client, as_admin, execution, items[0])
    await client.post(f"{item_url(execution, items[1])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await submit_count(client, as_admin, execution)
    excluded = await recount(client, as_admin, execution, items[1])

    for response in (not_submitted, excluded):
        assert (response.status_code, error(response)["code"]) == (409, "RECOUNT_NOT_ALLOWED")
        assert error(response)["message"] == "Este item não pode ser recontado agora."


async def test_a_stale_version(client, as_admin, submitted):
    """Case 42."""
    response = await recount(client, as_admin, submitted["execution"], submitted["items"][0], version=1)

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_VERSION_CONFLICT")


async def test_a_second_recount_while_in_progress(client, as_admin, submitted):
    """Case 43."""
    await recount(client, as_admin, submitted["execution"], submitted["items"][0])

    assert (await recount(client, as_admin, submitted["execution"], submitted["items"][1])).status_code == 200


async def recount_batch(client, headers, execution, items, *, reason: str = "Conferir de novo", version: int = 2, **extra):
    body = {"items": [{"item_id": item["id"], "version": version} for item in items], "reason": reason, **extra}
    return await client.post(f"{EXECUTIONS_URL}/{execution['id']}/recount", json=body, headers=headers)


async def test_a_batch_recount_asks_every_item_at_once(client, as_admin, submitted, db_session):
    """One request, one reason: the count goes back to in progress once (pending item 16)."""
    execution, items = submitted["execution"], submitted["items"]

    response = await recount_batch(client, as_admin, execution, items[:2])

    data = response.json()["data"]
    assert response.status_code == 200
    # The items come back in id order (the lock order), not in the order of the request
    assert sorted((row["id"], row["status"], row["version"], row["measurements"]) for row in data) == sorted([
        (items[0]["id"], "pending", 3, []), (items[1]["id"], "pending", 3, []),
    ])  # fmt: skip
    for item in items[:2]:
        first, second = await rounds_of(db_session, item)
        assert (first.status, second.status, second.kind, second.request_reason) == ("superseded", "open", "recount", "Conferir de novo")
    detail = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]
    assert (detail["status"], detail["progress"]) == ("in_progress", {"total": 3, "counted": 1, "pending": 2, "excluded": 0})
    registered = await events(db_session, execution, "recount_requested")
    assert {event.count_item_id for event in registered} == {uuid.UUID(items[0]["id"]), uuid.UUID(items[1]["id"])}
    assert {event.reason for event in registered} == {"Conferir de novo"}


async def test_a_batch_recount_is_all_or_nothing(client, as_admin, submitted, db_session):
    """A stale version in the list asks none of the items."""
    execution, items = submitted["execution"], submitted["items"]
    body = {"items": [{"item_id": items[0]["id"], "version": 2}, {"item_id": items[1]["id"], "version": 1}], "reason": "Conferir de novo"}

    response = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/recount", json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_VERSION_CONFLICT")
    assert len(await rounds_of(db_session, items[0])) == 1
    detail = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]
    assert detail["status"] == "awaiting_validation"


async def test_a_batch_recount_refuses_an_item_that_cannot_be_recounted(client, as_admin, pantry, db_session):
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    await save_parts(client, as_admin, execution, items[0], unit("8", "kg"))
    await client.post(f"{item_url(execution, items[1])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await submit_count(client, as_admin, execution)

    response = await recount_batch(client, as_admin, execution, items)

    assert (response.status_code, error(response)["code"]) == (409, "RECOUNT_NOT_ALLOWED")
    assert len(await rounds_of(db_session, items[0])) == 1


async def test_a_batch_recount_reassigns_once(client, as_admin, stockist_a, submitted, db_session):
    execution, items = submitted["execution"], submitted["items"]

    response = await recount_batch(client, as_admin, execution, items, responsible_id=str(stockist_a[0].id))

    assert response.status_code == 200
    detail = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]
    assert [card["responsible"]["id"] for card in detail["groups"]] == [str(stockist_a[0].id)]
    assert len(await events(db_session, execution, "assigned")) == 1  # once per card


async def test_a_batch_recount_needs_items_and_a_known_item(client, as_admin, submitted):
    execution = submitted["execution"]
    empty = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/recount", json={"items": [], "reason": "Conferir de novo"}, headers=as_admin)
    twice = await recount_batch(client, as_admin, execution, [submitted["items"][0], submitted["items"][0]])
    unknown = await recount_batch(client, as_admin, execution, [{"id": str(uuid.uuid4())}])

    assert (empty.status_code, twice.status_code) == (422, 422)
    assert (unknown.status_code, error(unknown)["code"]) == (404, "ITEM_NOT_FOUND")


async def test_a_stockist_cannot_recount_a_batch(client, as_stockist, submitted):
    response = await recount_batch(client, as_stockist, submitted["execution"], submitted["items"])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_a_blind_recount_shows_no_balance(client, as_admin, submitted):
    """Case 44."""
    data = (await recount(client, as_admin, submitted["execution"], submitted["items"][0])).json()

    assert not keys_of(data) & {"expected", "difference", "reference_balance", "estimated_value", "average_cost"}


async def test_a_stockist_cannot_recount(client, as_stockist, submitted):
    """Case 45."""
    response = await recount(client, as_stockist, submitted["execution"], submitted["items"][0])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
