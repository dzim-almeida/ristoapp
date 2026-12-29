"""The execution lists and the end of the occurrences (Stock-Count 04 §10, cases 50 to 56; Stock-Count 52 case 19).

The routes that opened a count from a routine occurrence were removed in Stock-Count 52: the cases that
exercised them left with them. The lists below keep reading the executions that routines opened in the past."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import (
    StockCountEvent,
    StockCountExecution,
    StockCountItem,
    StockCountMeasurement,
    StockCountRound,
)
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, cancelled, completed, error, today

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def occurrences_url(routine) -> str:
    return f"{STOCK_COUNT_URL}/routines/{routine.id}/occurrences"


def days_ago(days: int):
    return today() - timedelta(days=days)


@pytest.fixture
async def stocked(make_item, make_group, make_routine):
    """A daily routine starting 5 days ago with one group of two items."""
    items = [await make_item(name="Arroz"), await make_item(name="Feijão")]
    group = await make_group("Secos", items=items)
    routine = await make_routine("Diária", groups=[group], starts_on=days_ago(5), instructions="Contar a despensa")
    return {"routine": routine, "group": group, "items": items}


async def test_the_occurrence_routes_are_gone(client, as_admin, stocked):
    """Case 19 (Stock-Count 52): opening and cancelling a day of a routine no longer exist."""
    opened = await client.post(occurrences_url(stocked["routine"]), json={"scheduled_for": today().isoformat()}, headers=as_admin)
    cancel = await client.post(
        f"{occurrences_url(stocked['routine'])}/cancel",
        json={"scheduled_for": today().isoformat(), "reason": "Feriado municipal"},
        headers=as_admin,
    )

    assert (opened.status_code, cancel.status_code) == (404, 404)
    assert (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"] == []


async def test_isolation(client, as_admin_b, stocked, make_execution):
    """Case 50."""
    execution = await make_execution(routine=stocked["routine"], scheduled_for=days_ago(1))
    answers = [
        await client.get(f"{EXECUTIONS_URL}/{execution.id}", headers=as_admin_b),
        await client.post(f"{EXECUTIONS_URL}/{execution.id}/cancel", json={"reason": "Não é minha"}, headers=as_admin_b),
        await client.post(f"{EXECUTIONS_URL}/{execution.id}/start", headers=as_admin_b),
    ]

    assert [answer.status_code for answer in answers] == [404] * 3
    assert (await client.get(EXECUTIONS_URL, headers=as_admin_b)).json()["data"] == []


async def test_origin_filter(client, as_admin, admin_a, stocked, make_execution):
    """Case 51."""
    from_routine = await make_execution(routine=stocked["routine"], scheduled_for=days_ago(1))
    original = await make_execution(**completed(admin_a))
    correction = await make_execution(corrects_execution_id=original.id)

    async def codes(origin: str) -> set[str]:
        rows = (await client.get(EXECUTIONS_URL, params={"origin": origin}, headers=as_admin)).json()["data"]
        assert all(row["origin"] == origin for row in rows)
        return {row["code"] for row in rows}

    assert await codes("routine") == {from_routine.code}
    assert await codes("ad_hoc") == {original.code}
    assert await codes("correction") == {correction.code}
    rows = {row["code"]: row for row in (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"]}
    assert rows[correction.code]["corrects"] == {"id": str(original.id), "code": original.code}
    assert rows[original.code]["corrected_by"] == {"id": str(correction.id), "code": correction.code}


async def test_day_cancelled_flag(client, as_admin, admin_a, stocked, make_execution):
    """Case 53."""
    day_off = await make_execution(routine=stocked["routine"], scheduled_for=days_ago(2), **cancelled(admin_a, started=False))
    started = await make_execution(routine=stocked["routine"], scheduled_for=days_ago(1), **cancelled(admin_a))
    ad_hoc = await make_execution(**cancelled(admin_a))

    rows = {row["code"]: row["day_cancelled"] for row in (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"]}

    assert (rows[day_off.code], rows[started.code], rows[ad_hoc.code]) == (True, False, False)


async def test_overlaps_with_open_executions(client, as_admin, admin_a, make_item, db_session):
    """Case 54."""
    rice, beans, corn = [await make_item(name=name) for name in ("Arroz", "Feijão", "Milho")]
    ids = lambda *items: [str(item.id) for item in items]  # noqa: E731
    mine = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": ids(rice, beans, corn), "start": True}, headers=as_admin)).json()["data"]
    other = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": ids(rice, beans)}, headers=as_admin)).json()["data"]
    done = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": ids(corn)}, headers=as_admin)).json()["data"]
    stored = await db_session.get(StockCountExecution, uuid.UUID(done["id"]))
    for column, value in (completed(admin_a) | {"started_at": datetime.now(UTC)}).items():
        setattr(stored, column, value)
    await db_session.flush()

    detail = (await client.get(f"{EXECUTIONS_URL}/{mine['id']}", headers=as_admin)).json()["data"]

    assert detail["overlaps"] == [{"execution": {"id": other["id"], "code": other["code"]}, "item_count": 2}]


async def test_last_saved_at(client, as_admin, admin_a, make_item, db_session):
    """Case 55."""
    item = await make_item(name="Arroz")
    data = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": [str(item.id)], "start": True}, headers=as_admin)).json()["data"]
    before = (await client.get(f"{EXECUTIONS_URL}/{data['id']}", headers=as_admin)).json()["data"]["last_saved_at"]
    round_ = await db_session.scalar(select(StockCountRound).join(StockCountItem).where(StockCountItem.execution_id == uuid.UUID(data["id"])))
    measurement = StockCountMeasurement(
        company_id=round_.company_id, created_by=admin_a[0].id, round_id=round_.id, position=0, input_quantity=Decimal(1),
        input_unit="kg", applied_factor=Decimal(1000), base_quantity=Decimal(1000), created_by_name="Admin A",
    )  # fmt: skip
    db_session.add(measurement)
    await db_session.flush()
    await db_session.refresh(measurement)

    after = (await client.get(f"{EXECUTIONS_URL}/{data['id']}", headers=as_admin)).json()["data"]["last_saved_at"]

    assert before is None
    assert datetime.fromisoformat(after) == measurement.created_at


async def test_moved_count(client, as_admin, make_item, db_session):
    """Case 52."""
    items = [await make_item(name="Arroz"), await make_item(name="Feijão")]
    data = (
        await client.post(
            EXECUTIONS_URL,
            json={"name": "Contagem de teste", "scope": "items", "item_ids": [str(item.id) for item in items], "start": True},
            headers=as_admin,
        )
    ).json()["data"]
    before = [row for row in (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"] if row["id"] == data["id"]]
    rounds = list(
        await db_session.scalars(select(StockCountRound).join(StockCountItem).where(StockCountItem.execution_id == uuid.UUID(data["id"])))
    )
    for round_ in rounds:
        round_.status, round_.submitted_at, round_.moved_during_count = "submitted", datetime.now(UTC), True
    await db_session.flush()

    after = [row for row in (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"] if row["id"] == data["id"]]

    assert (before[0]["moved_count"], after[0]["moved_count"]) == (0, 2)


async def test_started_event(client, as_admin, make_item, db_session):
    """Case 56; Stock-Count 14 case 1: the responsible when the count starts."""
    item = await make_item(name="Milho")
    draft = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": [str(item.id)]}, headers=as_admin)).json()["data"]
    await client.post(f"{EXECUTIONS_URL}/{draft['id']}/start", headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{draft['id']}/start", headers=as_admin)

    events = [
        (event.event_type, event.details)
        for event in await db_session.scalars(select(StockCountEvent).where(StockCountEvent.execution_id == uuid.UUID(draft["id"])))
    ]

    assert events == [("started", {"scope": "items", "modality": "blind", "items": 1, "responsible": draft["responsible"]["name"]})]
