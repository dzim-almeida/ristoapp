"""Exclusion of items and the submission (Stock-Count 05 §10, cases 31 to 50)."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import (
    StockCountEvent,
    StockCountExecution,
    StockCountMeasurement,
    StockCountRound,
)
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, cancelled, completed, error, start_count, unit, submit_count, send_cards

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def item_url(execution: dict, item: dict) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}"


async def save(client, headers, execution, item, *measurements, version: int | None = None):
    return await client.patch(
        item_url(execution, item), json={"version": version or item["version"], "measurements": list(measurements)}, headers=headers
    )


async def exclude(client, headers, execution, item, *, version: int | None = None, reason: str = "Fora do estoque hoje"):
    return await client.post(
        f"{item_url(execution, item)}/exclude", json={"version": version or item["version"], "reason": reason}, headers=headers
    )


async def submit(client, headers, execution):
    """The finalization after sending the cards that are left (Stock-Count 51); a card with a pending item
    answers ITEMS_PENDING."""
    return await submit_count(client, headers, execution)


async def finalize_raw(client, headers, execution):
    """The finalization alone, for who may call it."""
    return await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=headers)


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
    items = [await make_item(name=name) for name in ("Arroz", "Feijão", "Milho")]
    for item in items:
        await with_cost(item, 10000, "0.010")
    return items


async def test_exclude(client, as_admin, pantry, db_session):
    """Case 31."""
    execution, items = await start_count(client, as_admin, pantry)

    response = await exclude(client, as_admin, execution, items[1])

    data = response.json()["data"]
    assert (data["status"], data["version"], data["excluded"]["by"], data["excluded"]["reason"]) == (
        "excluded", 2, "Admin A", "Fora do estoque hoje",
    )  # fmt: skip
    [event] = await events(db_session, execution, "item_excluded")
    assert (event.count_item_id, event.reason, event.details) == (uuid.UUID(items[1]["id"]), "Fora do estoque hoje", {"name": "Feijão"})


async def test_a_stockist_cannot_exclude(client, as_admin, as_stockist, stockist_a, pantry):
    """Case 32."""
    execution, items = await start_count(client, as_admin, pantry, responsible_id=str(stockist_a[0].id))

    response = await exclude(client, as_stockist, execution, items[0])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_exclude_errors(client, as_admin, pantry):
    """Case 33."""
    execution, items = await start_count(client, as_admin, pantry)
    await save(client, as_admin, execution, items[0], unit("1", "kg"))

    short = await exclude(client, as_admin, execution, items[0], version=2, reason="curto")
    stale = await exclude(client, as_admin, execution, items[0], version=1)

    assert (short.status_code, error(short)["code"]) == (422, "VALIDATION_ERROR")
    assert (stale.status_code, error(stale)["code"]) == (409, "ITEM_VERSION_CONFLICT")


async def test_exclude_twice(client, as_admin, pantry, db_session):
    """Case 34."""
    execution, items = await start_count(client, as_admin, pantry)
    await exclude(client, as_admin, execution, items[0])

    again = await exclude(client, as_admin, execution, items[0], version=2)

    assert again.status_code == 200
    assert len(await events(db_session, execution, "item_excluded")) == 1


async def test_exclude_while_awaiting_validation(client, as_admin, pantry):
    """Case 35."""
    execution, items = await start_count(client, as_admin, pantry)
    for item in items:
        await save(client, as_admin, execution, item, unit("1", "kg"))
    await submit(client, as_admin, execution)

    response = await exclude(client, as_admin, execution, items[0], version=2)

    assert response.status_code == 200


async def test_the_last_item_cannot_be_excluded_in_the_review(client, as_admin, pantry):
    """Pending item 13: with one item left in the review, excluding it would leave nothing to validate."""
    execution, items = await start_count(client, as_admin, pantry)
    for item in items:
        await save(client, as_admin, execution, item, unit("1", "kg"))
    await submit(client, as_admin, execution)
    assert (await exclude(client, as_admin, execution, items[0], version=2)).status_code == 200
    assert (await exclude(client, as_admin, execution, items[1], version=2)).status_code == 200

    response = await exclude(client, as_admin, execution, items[2], version=2)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "LAST_ITEM_CANNOT_BE_EXCLUDED"


async def test_exclusion_keeps_parts_and_rounds(client, as_admin, pantry, db_session):
    """Case 36."""
    execution, items = await start_count(client, as_admin, pantry)
    await save(client, as_admin, execution, items[0], unit("1", "kg"))
    await exclude(client, as_admin, execution, items[0], version=2)

    parts = await db_session.scalar(select(func.count()).select_from(StockCountMeasurement))
    assert (parts, len(await rounds_of(db_session, items[0]))) == (1, 1)


async def test_submit(client, as_admin, pantry, db_session):
    """Case 37."""
    execution, items = await start_count(client, as_admin, pantry)
    for item in items:
        await save(client, as_admin, execution, item, unit("10", "kg"))

    response = await submit(client, as_admin, execution)

    data = response.json()["data"]
    assert (response.status_code, data["status"]) == (200, "awaiting_validation") and data["submitted_at"]
    for item in items:
        [round_] = await rounds_of(db_session, item)
        assert (round_.status, round_.ledger_marker_end, round_.moved_during_count) == (
            "submitted", round_.ledger_marker_start, False,
        )  # fmt: skip


async def test_submit_with_a_pending_item(client, as_admin, pantry):
    """Case 38."""
    execution, items = await start_count(client, as_admin, pantry)
    await save(client, as_admin, execution, items[0], unit("1", "kg"))

    response = await submit(client, as_admin, execution)

    assert (response.status_code, error(response)["code"]) == (422, "ITEMS_PENDING")
    assert [detail["message"] for detail in error(response)["details"]] == ["Feijão", "Milho"]
    assert error(response)["message"] == "Há itens sem medição. Conte todos ou peça ao administrador para excluir."


async def test_submit_with_the_pending_item_excluded(client, as_admin, pantry):
    """Case 39."""
    execution, items = await start_count(client, as_admin, pantry)
    await save(client, as_admin, execution, items[0], unit("1", "kg"))
    await save(client, as_admin, execution, items[1], unit("1", "kg"))
    await exclude(client, as_admin, execution, items[2])

    assert (await submit(client, as_admin, execution)).status_code == 200


async def test_submit_with_every_item_excluded(client, as_admin, pantry):
    """Case 40."""
    execution, items = await start_count(client, as_admin, pantry)
    for item in items:
        await exclude(client, as_admin, execution, item)

    response = await submit(client, as_admin, execution)

    assert (response.status_code, error(response)["code"]) == (422, "ALL_ITEMS_EXCLUDED")
    assert error(response)["message"] == "Todos os itens foram excluídos. Cancele a contagem."


async def test_submit_twice(client, as_admin, pantry, db_session):
    """Case 41."""
    execution, items = await start_count(client, as_admin, pantry)
    for item in items:
        await save(client, as_admin, execution, item, unit("1", "kg"))
    await submit(client, as_admin, execution)
    before = [(r.submitted_at, r.ledger_marker_end) for item in items for r in await rounds_of(db_session, item)]

    again = await submit(client, as_admin, execution)

    assert (again.status_code, again.json()["data"]["id"]) == (200, execution["id"])
    assert [(r.submitted_at, r.ledger_marker_end) for item in items for r in await rounds_of(db_session, item)] == before


async def test_who_submits(client, as_admin, as_stockist, stockist_a, pantry, db_session, company_a):
    """Case 42."""
    from tests.modules.team.conftest import bearer, create_member

    other, _ = await create_member(db_session, company_a, name="Outro", role="stockist")
    execution, items = await start_count(client, as_admin, pantry, responsible_id=str(stockist_a[0].id))
    for item in items:
        await save(client, as_stockist, execution, item, unit("1", "kg"))

    refused = [
        await finalize_raw(client, bearer(other, company_a, "stockist"), execution),
        await finalize_raw(client, as_stockist, execution),  # even the responsible: only the admin finalizes (Stock-Count 51)
    ]
    by_admin = await submit(client, as_admin, execution)

    assert [(r.status_code, error(r)["code"]) for r in refused] == [(403, "FORBIDDEN_ROLE")] * 2
    assert by_admin.status_code == 200


async def test_a_movement_marks_the_item(client, as_admin, pantry, add_movement, db_session):
    """Case 43."""
    execution, items = await start_count(client, as_admin, pantry)
    for item in items:
        await save(client, as_admin, execution, item, unit("1", "kg"))
    await add_movement(pantry[1], movement_type="stock_adjustment", reason="Quebra", quantity="-500", input_unit="g")

    await submit(client, as_admin, execution)

    moved = [(await rounds_of(db_session, item))[0].moved_during_count for item in items]
    assert moved == [False, True, False]


async def test_the_same_balance_after_an_entry_and_an_exit(client, as_admin, pantry, add_movement, db_session):
    """Case 44 (T21)."""
    execution, items = await start_count(client, as_admin, pantry[:1])
    await save(client, as_admin, execution, items[0], unit("10", "kg"))
    await add_movement(pantry[0], movement_type="stock_adjustment", reason="Entrada", quantity="2000", input_unit="g")
    await add_movement(pantry[0], movement_type="stock_adjustment", reason="Saída", quantity="-2000", input_unit="g")

    await submit(client, as_admin, execution)

    [round_] = await rounds_of(db_session, items[0])
    assert round_.moved_during_count is True and round_.ledger_marker_end > round_.ledger_marker_start


async def test_submit_in_the_wrong_status(client, as_admin, admin_a, pantry, db_session):
    """Case 45."""
    draft = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": [str(pantry[0].id)]}, headers=as_admin)).json()["data"]
    assert (await submit(client, as_admin, draft)).status_code == 409
    for columns in (completed(admin_a), cancelled(admin_a)):
        execution, _ = await start_count(client, as_admin, pantry[:1])
        stored = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]))
        if columns["status"] == "completed":
            columns = columns | {"submitted_at": datetime.now(UTC)}
        for column, value in columns.items():
            setattr(stored, column, value)
        await db_session.flush()
        response = await submit(client, as_admin, execution)
        assert (response.status_code, error(response)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_a_failure_closing_the_rounds_leaves_everything_open(client, as_admin, pantry, db_session, monkeypatch):
    """Case 46."""
    from src.modules.stock_count.services import measurements

    execution, items = await start_count(client, as_admin, pantry)
    for item in items:
        await save(client, as_admin, execution, item, unit("1", "kg"))

    real = measurements.record_event

    async def broken(*args, **kwargs):
        raise RuntimeError("simulated failure after closing the rounds")

    assert await send_cards(client, as_admin, execution) is None  # the cards close their rounds (Stock-Count 50)
    monkeypatch.setattr(measurements, "record_event", broken)
    with pytest.raises(RuntimeError):
        await finalize_raw(client, as_admin, execution)
    monkeypatch.setattr(measurements, "record_event", real)

    stored = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]), populate_existing=True)
    assert (stored.status, stored.submitted_at, stored.cut_at) == ("in_progress", None, None)


async def test_packages_of_the_item(client, as_admin, pantry, make_package):
    """Case 47."""
    box = await make_package(pantry[0], name="Caixa", factor="5000")
    bag = await make_package(pantry[0], name="Saco", factor="1000")
    await make_package(pantry[0], name="Antiga", factor="2000", is_active=False)

    execution, items = await start_count(client, as_admin, pantry[:1])

    assert items[0]["item"]["base_unit"] == "g"
    assert items[0]["item"]["packages"] == [
        {"id": str(box.id), "name": "Caixa", "factor": "5000.0000"},
        {"id": str(bag.id), "name": "Saco", "factor": "1000.0000"},
    ]


async def test_a_package_created_after_the_freeze(client, as_admin, pantry, make_package, db_session):
    """Case 48."""
    execution, items = await start_count(client, as_admin, pantry[:1])
    new = await make_package(pantry[0], name="Fardo", factor="3000")
    pantry[0].name = "Arroz Novo"
    await db_session.flush()

    current = (await client.get(item_url(execution, items[0]), headers=as_admin)).json()["data"]

    assert current["item"]["packages"] == [{"id": str(new.id), "name": "Fardo", "factor": "3000.0000"}]
    assert (current["item"]["name"], current["item"]["unit"]) == ("Arroz", "kg")


async def test_the_submitted_event(client, as_admin, make_item, db_session):
    """Case 49."""
    items = [await make_item(name=f"Insumo {n:02d}") for n in range(15)]
    execution, rows = await start_count(client, as_admin, items)
    await exclude(client, as_admin, execution, rows[0])
    for row in rows[1:]:
        await save(client, as_admin, execution, row, unit("1", "kg"))

    await submit(client, as_admin, execution)
    await submit(client, as_admin, execution)

    [event] = [e for e in await events(db_session, execution, "submitted") if "card" not in e.details]
    assert event.details == {"items": 14, "excluded": 1, "cards": 1}


async def test_groups_of_the_item(client, as_admin, pantry):
    """Case 50: the item lists the card (the frozen group) it belongs to."""
    execution, [item] = await start_count(client, as_admin, pantry[:1])
    [card] = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=as_admin)).json()["data"]["groups"]

    assert item["groups"] == [{"id": card["id"], "name": card["name"]}]
