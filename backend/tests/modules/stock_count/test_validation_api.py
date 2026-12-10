"""Recount, validation, correction and the stockist's result (Stock-Count 06 §10, cases 35 to 72)."""

import asyncio
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution, StockCountItem, StockCountRound
from tests.modules.stock_count.conftest import (
    STOCK_COUNT_URL,
    committed_item,
    counted,
    error,
    save_parts,
    start_count,
    unit,
)
from tests.modules.team.conftest import create_member

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def keys_of(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in keys_of(child)}
    if isinstance(value, list):
        return {key for child in value for key in keys_of(child)}
    return set()


def item_url(execution: dict, item: dict) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}"


async def recount(client, headers, execution, item, *, version: int = 2, reason: str = "Conferir de novo", **extra):
    return await client.post(
        f"{item_url(execution, item)}/recount", json={"version": version, "reason": reason, **extra}, headers=headers
    )


async def validate(client, headers, execution, **body):
    """Stock-Count 16: the purchases are attested unless the test says otherwise."""
    body = {"purchases_attested": True} | body
    return await client.post(f"{EXECUTIONS_URL}/{execution['id']}/validate", json=body, headers=headers)


def accept_cheese(submitted) -> dict:
    """The 1 kg surplus of Queijo is above its tolerance (Stock-Count 16 §6.5)."""
    return {"accepted_surpluses": [{"item_id": submitted["items"][1]["id"], "reason": "Sobra conferida na prateleira"}]}


async def events(db_session, execution, event_type: str) -> list[StockCountEvent]:
    stmt = select(StockCountEvent).where(
        StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == event_type
    )
    return list(await db_session.scalars(stmt))


async def rounds_of(db_session, item) -> list[StockCountRound]:
    stmt = select(StockCountRound).where(StockCountRound.count_item_id == uuid.UUID(item["id"])).order_by(StockCountRound.number)
    return list(await db_session.scalars(stmt.execution_options(populate_existing=True)))


@pytest.fixture
async def pantry(make_item, with_cost):
    meat, cheese, rice = (await make_item(name="Carne"), await make_item(name="Queijo"), await make_item(name="Arroz"))
    await with_cost(meat, 10000, "0.08")
    await with_cost(cheese, 12000, "0.04")
    await with_cost(rice, 5000, "0.005")
    return {"meat": meat, "cheese": cheese, "rice": rice}


@pytest.fixture
async def submitted(client, as_admin, pantry):
    plan = [(pantry["meat"], [unit("8", "kg")]), (pantry["cheese"], [unit("13", "kg")]), (pantry["rice"], [unit("5", "kg")])]
    execution, items = await counted(client, as_admin, plan)
    return {"execution": execution, "items": items}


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
    assert detail["responsible"]["name"] == "Estoquista A"
    [event] = await events(db_session, submitted["execution"], "assigned")
    assert event.details == {"from": "Admin A", "to": "Estoquista A"}


async def test_an_invalid_recount_responsible(client, as_admin, cook_a, submitted, db_session, company_a):
    """Case 40."""
    gone, _ = await create_member(db_session, company_a, name="Saiu", role="stockist", is_active=False)

    for person in (cook_a[0], gone):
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
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)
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
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)

    response = await recount_batch(client, as_admin, execution, items)

    assert (response.status_code, error(response)["code"]) == (409, "RECOUNT_NOT_ALLOWED")
    assert len(await rounds_of(db_session, items[0])) == 1


async def test_a_batch_recount_reassigns_once(client, as_admin, stockist_a, submitted, db_session):
    execution, items = submitted["execution"], submitted["items"]

    response = await recount_batch(client, as_admin, execution, items, responsible_id=str(stockist_a[0].id))

    assert response.status_code == 200
    detail = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]
    assert detail["responsible"]["id"] == str(stockist_a[0].id)
    assert len(await events(db_session, execution, "assigned")) == 1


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


async def test_validate(client, as_admin, submitted, db_session):
    """Case 46 (Stock-Count 16: the details of the event changed)."""
    response = await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    data = response.json()["data"]
    assert (response.status_code, data["status"], data["validated_by_name"]) == (200, "completed", "Admin A")
    [event] = await events(db_session, submitted["execution"], "validated")
    assert event.details == {
        "items": 3, "lines": 2, "purchases_attested": True, "completeness": "complete",
        "accepted_surpluses": 1, "found_returned": 0, "found_justified": 0,
    }  # fmt: skip


@pytest.fixture
async def moved(client, as_admin, pantry, add_movement):
    """A count whose Carne moved after it was measured (Stock-Count 15: before it would be the marker)."""
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    for row, quantity in zip(items, ("9.5", "5"), strict=True):
        await save_parts(client, as_admin, execution, row, unit(quantity, "kg"))
    await add_movement(pantry["meat"], movement_type="stock_adjustment", reason="Perda", quantity="-500", input_unit="g")
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)
    return {"execution": execution, "items": items}


async def test_a_moved_item_must_be_counted_again(client, as_admin, moved, db_session):
    """Case 47 (Stock-Count 16: a line the count cannot explain asks for a recount, D1)."""
    response = await validate(client, as_admin, moved["execution"])

    assert (response.status_code, error(response)["code"]) == (409, "VALIDATION_PENDINGS")
    assert [(d["field"], d["message"]) for d in error(response)["details"]] == [("recount", "Carne")]
    stored = await db_session.get(StockCountExecution, uuid.UUID(moved["execution"]["id"]), populate_existing=True)
    assert stored.status == "awaiting_validation"


async def test_moved_items_are_no_longer_accepted(client, as_admin, moved):
    """Case 48 (Stock-Count 16: the field left the body)."""
    response = await validate(client, as_admin, moved["execution"], accepted_moved_item_ids=[moved["items"][0]["id"]])

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_a_movement_after_the_submission(client, as_admin, submitted, pantry, add_movement):
    """Case 49."""
    await add_movement(pantry["rice"], movement_type="stock_adjustment", reason="Perda", quantity="-100", input_unit="g")

    refused = await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    assert (refused.status_code, error(refused)["code"]) == (409, "VALIDATION_PENDINGS")
    assert [d["message"] for d in error(refused)["details"]] == ["Arroz"]


async def test_the_same_balance_after_an_entry_and_an_exit(client, as_admin, submitted, pantry, add_movement):
    """Case 50 (T21)."""
    await add_movement(pantry["cheese"], movement_type="stock_adjustment", reason="Entrada", quantity="1000", input_unit="g")
    await add_movement(pantry["cheese"], movement_type="stock_adjustment", reason="Saída", quantity="-1000", input_unit="g")

    response = await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    assert (response.status_code, [d["message"] for d in error(response)["details"]]) == (409, ["Queijo"])


async def test_causes(client, as_admin, submitted, pantry, db_session):
    """Case 51."""
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    await save_parts(client, as_admin, execution, items[0], unit("8", "kg"))
    await client.post(f"{item_url(execution, items[1])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)

    on_excluded = await validate(client, as_admin, execution, causes=[{"item_id": items[1]["id"], "cause": "waste"}])
    from_another = await validate(client, as_admin, execution, causes=[{"item_id": submitted["items"][0]["id"], "cause": "waste"}])
    unknown_code = await validate(client, as_admin, execution, causes=[{"item_id": items[0]["id"], "cause": "theft"}])
    ok = await validate(
        client, as_admin, submitted["execution"], **accept_cheese(submitted),
        causes=[{"item_id": submitted["items"][0]["id"], "cause": "breakage"}, {"item_id": submitted["items"][1]["id"], "cause": "unidentified"}],
    )  # fmt: skip

    for response in (on_excluded, from_another):
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "CAUSE_ITEM_INVALID", "causes")
    assert (unknown_code.status_code, error(unknown_code)["code"]) == (422, "VALIDATION_ERROR")
    assert ok.status_code == 200
    causes = await db_session.scalars(
        select(StockCountItem.cause).where(StockCountItem.execution_id == uuid.UUID(submitted["execution"]["id"])).order_by(StockCountItem.position)
    )
    assert list(causes) == ["breakage", "unidentified", None]


async def test_validate_without_causes(client, as_admin, submitted, db_session):
    """Case 52."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    causes = await db_session.scalars(select(StockCountItem.cause).where(StockCountItem.execution_id == uuid.UUID(submitted["execution"]["id"])))
    assert set(causes) == {None}


async def test_validate_twice(client, as_admin, submitted, db_session):
    """Case 53 (T15)."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))
    again = await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    assert (again.status_code, again.json()["data"]["status"]) == (200, "completed")
    assert len(await events(db_session, submitted["execution"], "validated")) == 1


async def test_two_simultaneous_validations(committed_stock_count_company):
    """Case 54."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    company = committed_stock_count_company
    rice = await committed_item(company, "Arroz")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        execution, _ = await counted(client, company["admin"], [(rice, [unit("0", "kg")])])
        answers = await asyncio.gather(
            validate(client, company["admin"], execution), validate(client, company["admin"], execution)
        )
    async with company["factory"]() as session:
        validated = await session.scalar(
            select(func.count()).select_from(StockCountEvent).where(
                StockCountEvent.execution_id == uuid.UUID(execution["id"]), StockCountEvent.event_type == "validated"
            )
        )

    assert [answer.status_code for answer in answers] == [200, 200]
    assert validated == 1


async def test_validate_without_countable_or_with_pending(client, as_admin, pantry, db_session):
    """Case 55."""
    execution, items = await start_count(client, as_admin, [pantry["meat"]])
    await save_parts(client, as_admin, execution, items[0], unit("8", "kg"))
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)
    stored = await db_session.get(StockCountItem, uuid.UUID(items[0]["id"]))
    stored.status = "pending"
    await db_session.flush()
    pending = await validate(client, as_admin, execution)
    admin_id = (await db_session.get(StockCountExecution, uuid.UUID(execution["id"]))).created_by
    stored.status, stored.excluded_at, stored.excluded_by_name, stored.excluded_reason = "excluded", stored.created_at, "Admin A", "Fora do estoque"
    stored.excluded_by = admin_id
    await db_session.flush()
    nothing = await validate(client, as_admin, execution)

    assert (pending.status_code, error(pending)["code"]) == (422, "ITEMS_PENDING")
    assert (nothing.status_code, error(nothing)["code"]) == (422, "ALL_ITEMS_EXCLUDED")


async def test_validate_outside_awaiting(client, as_admin, pantry):
    """Case 56."""
    execution, _ = await start_count(client, as_admin, [pantry["meat"]])

    response = await validate(client, as_admin, execution)

    assert (response.status_code, error(response)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_a_stockist_cannot_validate(client, as_stockist, submitted, db_session):
    """Case 57 (T16)."""
    response = await validate(client, as_stockist, submitted["execution"])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    stored = await db_session.get(StockCountExecution, uuid.UUID(submitted["execution"]["id"]), populate_existing=True)
    assert stored.status == "awaiting_validation"


async def test_a_completed_count_is_immutable(client, as_admin, admin_a, submitted):
    """Case 58."""
    execution, item = submitted["execution"], submitted["items"][0]
    await validate(client, as_admin, execution, **accept_cheese(submitted))
    url = f"{EXECUTIONS_URL}/{execution['id']}"

    answers = [
        await client.patch(item_url(execution, item), json={"version": 2, "measurements": [unit("1", "kg")]}, headers=as_admin),
        await client.post(f"{item_url(execution, item)}/exclude", json={"version": 2, "reason": "Fora do estoque hoje"}, headers=as_admin),
        await recount(client, as_admin, execution, item),
        await client.post(f"{url}/submit", headers=as_admin),
        await client.post(f"{url}/assign", json={"responsible_id": str(admin_a[0].id)}, headers=as_admin),
        await client.post(f"{url}/cancel", json={"reason": "Contagem errada"}, headers=as_admin),
    ]

    assert [(answer.status_code, error(answer)["code"]) for answer in answers] == [(409, "EXECUTION_STATUS_INVALID")] * 6


async def test_a_correction(client, as_admin, submitted, db_session):
    """Case 59."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    response = await client.post(f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections", json={}, headers=as_admin)

    data = response.json()["data"]
    assert (response.status_code, data["status"], data["scope"], data["origin"]) == (201, "draft", "items", "correction")
    assert data["corrects"] == {"id": submitted["execution"]["id"], "code": submitted["execution"]["code"]}
    assert data["progress"]["total"] == 3
    original = (await client.get(f"{EXECUTIONS_URL}/{submitted['execution']['id']}", headers=as_admin)).json()["data"]
    assert (original["status"], original["corrected_by"]) == ("completed", {"id": data["id"], "code": data["code"]})


async def test_a_partial_correction(client, as_admin, submitted, pantry):
    """Case 60."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections"
    other, other_items = await start_count(client, as_admin, [pantry["meat"]])

    foreign = await client.post(url, json={"item_ids": [other_items[0]["id"]]}, headers=as_admin)
    subset = await client.post(url, json={"item_ids": [submitted["items"][1]["id"]]}, headers=as_admin)

    assert subset.json()["data"]["progress"]["total"] == 1
    assert (foreign.status_code, error(foreign)["code"]) == (422, "SELECTION_INVALID")


async def test_one_active_correction(client, as_admin, submitted):
    """Case 61."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections"
    first = (await client.post(url, json={}, headers=as_admin)).json()["data"]

    second = await client.post(url, json={}, headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{first['id']}/cancel", json={"reason": "Aberta por engano"}, headers=as_admin)
    third = await client.post(url, json={}, headers=as_admin)

    assert (second.status_code, error(second)["code"]) == (409, "ALREADY_CORRECTED")
    assert error(second)["message"] == f"Esta contagem já foi corrigida por {first['code']}."
    assert third.status_code == 201


async def test_correcting_a_count_awaiting_validation(client, as_admin, submitted):
    """Case 62."""
    response = await client.post(f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections", json={}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "CORRECTION_NOT_ALLOWED")


MONEY_FIELDS = {"estimated_value", "cost_missing", "shortage_value", "surplus_value", "net_value", "items_without_cost"}


async def test_the_stockist_sees_no_money(client, as_admin, as_stockist, submitted):
    """Case 63."""
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}"
    stockist = [(await client.get(f"{url}/result", headers=as_stockist)).json(), (await client.get(f"{url}/result/summary", headers=as_stockist)).json()]
    admin = [(await client.get(f"{url}/result", headers=as_admin)).json(), (await client.get(f"{url}/result/summary", headers=as_admin)).json()]

    assert not keys_of(stockist) & MONEY_FIELDS
    assert MONEY_FIELDS <= keys_of(admin)


async def test_the_stockist_sees_the_counts(client, as_admin, as_stockist, submitted):
    """Case 64."""
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}/result/summary"
    stockist = (await client.get(url, headers=as_stockist)).json()["data"]
    admin = (await client.get(url, headers=as_admin)).json()["data"]

    for field in ("accuracy", "shortage_count", "surplus_count", "items_with_difference"):
        assert stockist[field] == admin[field]


async def test_the_stockist_cannot_filter_by_cost(client, as_stockist, submitted):
    """Case 65."""
    response = await client.get(
        f"{EXECUTIONS_URL}/{submitted['execution']['id']}/result", params={"divergence": "no_cost"}, headers=as_stockist
    )

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "RESULT_FILTER_NOT_ALLOWED", "divergence")
    assert error(response)["message"] == "Este filtro não está disponível para o seu perfil."


async def test_the_summary_of_fifteen_items(client, as_admin, make_item, with_cost):
    """Case 66: 2 shortages, 1 surplus and 11 without difference in 14 counted, 1 excluded."""
    items = [await make_item(name=f"Insumo {n:02d}") for n in range(15)]
    for item in items:
        await with_cost(item, 1000, "0.01")
    execution, rows = await start_count(client, as_admin, items)
    quantities = ["900", "800", "1100"] + ["1000"] * 11
    for row, quantity in zip(rows[:14], quantities, strict=True):
        await save_parts(client, as_admin, execution, row, unit(quantity, "g"))
    await client.post(f"{item_url(execution, rows[14])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)

    data = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)).json()["data"]

    assert (data["shortage_count"], data["surplus_count"], data["items_counted"], data["items_excluded"]) == (2, 1, 14, 1)
    assert (data["items_total"], data["accuracy"]) == (15, "78.57")


async def test_the_result_lists_counted_items_only(client, as_admin, make_item):
    """Case 67."""
    items = [await make_item(name=f"Insumo {n:02d}") for n in range(15)]
    execution, rows = await start_count(client, as_admin, items)
    for row in rows[:14]:
        await save_parts(client, as_admin, execution, row, unit("1", "kg"))
    await client.post(f"{item_url(execution, rows[14])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)

    response = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=as_admin)).json()
    excluded = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", params={"status": "excluded"}, headers=as_admin)).json()

    assert response["meta"]["total_items"] == 14
    assert [row["item"]["name"] for row in excluded["data"]] == ["Insumo 14"]


async def test_accuracy_in_the_list(client, as_admin, as_stockist, submitted, pantry):
    """Case 68."""
    awaiting = submitted["execution"]
    done, _ = await counted(client, as_admin, [(pantry["rice"], [unit("5", "kg")])])
    await validate(client, as_admin, done)
    working, _ = await start_count(client, as_admin, [pantry["cheese"]])

    async def accuracies(headers) -> dict[str, str | None]:
        rows = (await client.get(EXECUTIONS_URL, headers=headers)).json()["data"]
        return {row["id"]: row["accuracy"] for row in rows}

    admin, stockist = await accuracies(as_admin), await accuracies(as_stockist)
    assert (admin[awaiting["id"]], admin[done["id"]], admin[working["id"]]) == ("33.33", "100.00", None)
    assert admin == stockist


async def test_the_trail(client, as_admin, pantry):
    """Case 69."""
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    await save_parts(client, as_admin, execution, items[0], unit("8", "kg"))
    await client.post(f"{item_url(execution, items[1])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)
    item = (await recount(client, as_admin, execution, items[0])).json()["data"]
    await save_parts(client, as_admin, execution, item, unit("8", "kg"))
    await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin)
    await validate(client, as_admin, execution)

    data = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/events", headers=as_admin)).json()["data"]

    assert [event["event_type"] for event in data] == [
        "validated", "submitted", "recount_requested", "submitted", "item_excluded", "started",
    ]  # fmt: skip
    assert data[-1]["details"] == {"scope": "items", "modality": "blind", "items": 2, "responsible": "Admin A"}
    assert data[3]["details"] == {"items": 1, "excluded": 1}
    assert data[2]["item"] == {"id": items[0]["id"], "name": "Carne"}


async def test_the_cause_in_the_result(client, as_admin, submitted):
    """Case 70."""
    await validate(client, as_admin, submitted["execution"], causes=[{"item_id": submitted["items"][0]["id"], "cause": "unlogged_consumption"}], **accept_cheese(submitted))

    rows = (await client.get(f"{EXECUTIONS_URL}/{submitted['execution']['id']}/result", headers=as_admin)).json()["data"]

    assert [row["cause"] for row in rows] == ["unlogged_consumption", None, None]


async def test_the_stockist_before_the_submission(client, as_admin, as_stockist, pantry):
    """Case 71."""
    execution, _ = await start_count(client, as_admin, [pantry["meat"]])

    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=as_stockist)

    assert (response.status_code, error(response)["code"]) == (409, "RESULT_NOT_AVAILABLE")


async def test_messages(client, as_admin, moved):
    """Case 72."""
    response = await validate(client, as_admin, moved["execution"])

    assert error(response)["message"] == "Há pendências a resolver antes de validar."


async def trail(client, headers, execution) -> list[dict]:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/events", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_sc28_an_accepted_surplus_in_the_trail(client, as_admin, submitted):
    """Stock-Count 28, case 07 (the surplus part; the returned label is in test_write_off_api)."""
    assert (await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))).status_code == 200

    data = await trail(client, as_admin, submitted["execution"])

    assert [event["event_type"] for event in data[:3]] == ["validated", "surplus_accepted", "submitted"]
    accepted = data[1]
    assert accepted["item"] == {"id": submitted["items"][1]["id"], "name": "Queijo"}
    assert (accepted["reason"], accepted["actor_name"]) == ("Sobra conferida na prateleira", "Admin A")
    assert accepted["details"]["unit"] == "kg" and accepted["details"]["difference"] == "1.000"
    assert set(accepted["details"]) == {"difference", "tolerance", "unit"}
    assert accepted["created_at"] <= data[0]["created_at"]


async def test_sc28_nothing_to_record(client, as_admin, pantry):
    """Stock-Count 28, case 08: no accepted surplus and no found label."""
    plan = [(pantry["meat"], [unit("8", "kg")]), (pantry["rice"], [unit("5", "kg")])]
    execution, _ = await counted(client, as_admin, plan)
    assert (await validate(client, as_admin, execution)).status_code == 200

    types = [event["event_type"] for event in await trail(client, as_admin, execution)]

    assert "surplus_accepted" not in types and "label_returned" not in types
    assert types[0] == "validated"


# --- Stock-Count 16, Revision 5 (agreement review 8, D3; decisions 172 and 178): keep the current stock --------


def keep_cheese(submitted) -> dict:
    return {"kept_surpluses": [submitted["items"][1]["id"]]}


async def ledger_of(client, headers, execution) -> dict[str, dict]:
    rows = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=headers)).json()["data"]
    return {row["item"]["name"]: row for row in rows}


async def test_sc16_keep_the_current_stock_writes_no_surplus_and_no_reason(client, as_admin, submitted, db_session):
    """D3: the validator keeps the stock; nothing is written for the difference and no reason is kept."""
    response = await validate(client, as_admin, submitted["execution"], **keep_cheese(submitted))

    assert (response.status_code, response.json()["data"]["status"]) == (200, "completed")
    rows = await ledger_of(client, as_admin, submitted["execution"])
    assert Decimal(rows["Queijo"]["written_quantity"] or 0) == 0
    assert rows["Queijo"]["surplus_status"] is None
    types = [event["event_type"] for event in await trail(client, as_admin, submitted["execution"])]
    assert "surplus_accepted" not in types
    item = await db_session.get(StockCountItem, uuid.UUID(submitted["items"][1]["id"]))
    assert item.surplus_reason is None


async def test_sc16_accepting_still_writes_the_surplus(client, as_admin, submitted):
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    rows = await ledger_of(client, as_admin, submitted["execution"])

    assert Decimal(rows["Queijo"]["written_quantity"]) == Decimal("1.000")


async def test_sc16_a_surplus_with_no_choice_still_blocks(client, as_admin, submitted):
    response = await validate(client, as_admin, submitted["execution"])

    assert (response.status_code, error(response)["code"]) == (409, "VALIDATION_PENDINGS")


async def test_sc16_a_shortage_is_never_a_pendency(client, as_admin, pantry):
    """D3: only a positive difference becomes a pendency."""
    execution, _ = await counted(client, as_admin, [(pantry["meat"], [unit("7", "kg")]), (pantry["rice"], [unit("5", "kg")])])

    response = await validate(client, as_admin, execution)

    assert response.status_code == 200


async def test_sc16_keep_and_accept_the_same_item_is_refused(client, as_admin, submitted):
    response = await validate(client, as_admin, submitted["execution"], **keep_cheese(submitted), **accept_cheese(submitted))

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_sc16_keep_for_an_item_of_another_count(client, as_admin, submitted, pantry):
    response = await validate(client, as_admin, submitted["execution"], kept_surpluses=[str(uuid.uuid4())], **accept_cheese(submitted))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "PENDING_ITEM_INVALID", "kept_surpluses",
    )  # fmt: skip


async def test_sc16_keep_for_an_item_without_a_pendency_is_ignored(client, as_admin, submitted):
    """A pendency that went away is ignored, as for the accepted surpluses."""
    meat = submitted["items"][0]["id"]

    response = await validate(client, as_admin, submitted["execution"], kept_surpluses=[meat], **accept_cheese(submitted))

    assert response.status_code == 200


def test_sc16_keep_drops_the_unlotted_and_the_pots_but_not_the_labels():
    from datetime import UTC, datetime
    from decimal import Decimal as D
    from types import SimpleNamespace

    from src.modules.stock_count.database.model import LabelOutcome
    from src.modules.stock_count.services.write_off import ItemPlan, LabelPlan

    portion, lot = uuid.uuid4(), uuid.uuid4()
    plan = ItemPlan(
        item=SimpleNamespace(item_id=uuid.uuid4()), round=SimpleNamespace(marked_at=datetime.now(UTC)),
        quantity=D(100), lots={lot: D(50)},
        labels=[LabelPlan(row=SimpleNamespace(portion_id=portion), outcome=LabelOutcome.MISSING, quantity=D(-30))],
    )  # fmt: skip

    kept, normal = plan.line(set(), keep=True), plan.line(set())

    assert (kept.quantity, kept.lots, kept.missing_portions) == (0, (), (portion,))
    assert (normal.quantity, len(normal.lots)) == (100, 1)
