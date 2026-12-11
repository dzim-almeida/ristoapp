"""Validate: moved items, causes, concurrency and the completed count (Stock-Count 06 §10)."""

import uuid

import asyncio
import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution, StockCountItem
from tests.modules.stock_count.conftest import committed_item, counted, error, save_parts, start_count, unit
from tests.modules.stock_count.test_validation_api.helpers import (  # noqa: F401
    EXECUTIONS_URL,
    accept_cheese,
    events,
    item_url,
    moved,
    pantry,
    recount,
    submitted,
    validate,
)


pytestmark = pytest.mark.anyio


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
