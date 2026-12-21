"""Occurrences of the routines and the execution lists (Stock-Count 04 §10, cases 31 to 58)."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import (
    StockCountCounter,
    StockCountEvent,
    StockCountExecution,
    StockCountExecutionGroup,
    StockCountItem,
    StockCountMeasurement,
    StockCountRound,
)
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, cancelled, committed_item, completed, error, today
from tests.modules.team.conftest import create_member

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def occurrences_url(routine) -> str:
    return f"{STOCK_COUNT_URL}/routines/{routine.id}/occurrences"


def days_ago(days: int):
    return today() - timedelta(days=days)


async def start(client, headers, routine, day=None, **extra):
    return await client.post(
        occurrences_url(routine), json={"scheduled_for": (day or today()).isoformat(), **extra}, headers=headers
    )


async def cancel_day(client, headers, routine, day=None, reason: str = "Feriado municipal"):
    return await client.post(
        f"{occurrences_url(routine)}/cancel",
        json={"scheduled_for": (day or today()).isoformat(), "reason": reason},
        headers=headers,
    )


@pytest.fixture
async def stocked(make_item, make_group, make_routine):
    """A daily routine starting 5 days ago with one group of two items."""
    items = [await make_item(name="Arroz"), await make_item(name="Feijão")]
    group = await make_group("Secos", items=items)
    routine = await make_routine("Diária", groups=[group], starts_on=days_ago(5), instructions="Contar a despensa")
    return {"routine": routine, "group": group, "items": items}


async def test_start_today(client, as_admin, stocked, db_session):
    """Case 31."""
    response = await start(client, as_admin, stocked["routine"])

    data = response.json()["data"]
    assert response.status_code == 201
    assert (data["status"], data["scope"], data["scheduled_for"]) == ("in_progress", "routine", today().isoformat())
    assert data["routine"] == {"id": str(stocked["routine"].id), "name": "Diária"}
    assert data["instructions"] == "Contar a despensa"
    rounds = await db_session.scalars(
        select(StockCountRound).join(StockCountItem).where(StockCountItem.execution_id == uuid.UUID(data["id"]))
    )
    assert [r.status for r in rounds] == ["open", "open"]


async def test_start_the_overdue(client, as_admin, stocked):
    """Case 32 (the overdue is the latest missed date after the last recorded one, Stock-Count 03 D1)."""
    response = await start(client, as_admin, stocked["routine"], days_ago(1))

    assert response.status_code == 201
    assert response.json()["data"]["scheduled_for"] == days_ago(1).isoformat()


async def test_dates_that_cannot_start(client, as_admin, make_routine, stocked):
    """Case 33."""
    weekly = await make_routine("Semanal", frequency="weekly", weekdays=[days_ago(3).isoweekday()], starts_on=days_ago(20))

    future = await start(client, as_admin, stocked["routine"], today() + timedelta(days=1))
    not_expected = await start(client, as_admin, weekly, days_ago(1))
    old = await start(client, as_admin, stocked["routine"], days_ago(3))

    for response in (future, not_expected, old):
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "OCCURRENCE_INVALID_DATE", "scheduled_for",
        )  # fmt: skip


async def test_starting_twice(client, as_admin, stocked, db_session):
    """Case 34."""
    first = await start(client, as_admin, stocked["routine"])
    second = await start(client, as_admin, stocked["routine"])

    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json()["data"]["id"] == second.json()["data"]["id"]


async def test_two_simultaneous_clicks(committed_stock_count_company):
    """Case 35."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    company = committed_stock_count_company
    item = await committed_item(company, "Arroz")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        headers = company["admin"]
        group = (await client.post(f"{STOCK_COUNT_URL}/groups", json={"name": "Secos", "item_ids": [str(item.id)]}, headers=headers)).json()["data"]
        routine = (
            await client.post(
                f"{STOCK_COUNT_URL}/routines",
                json={
                    "name": "Diária", "default_responsible_id": str(company["admin_id"]), "frequency": "daily",
                    "scheduled_time": "08:00", "group_ids": [group["id"]],
                },  # fmt: skip
                headers=headers,
            )
        ).json()["data"]
        url = f"{STOCK_COUNT_URL}/routines/{routine['id']}/occurrences"
        answers = await asyncio.gather(
            client.post(url, json={"scheduled_for": today().isoformat()}, headers=headers),
            client.post(url, json={"scheduled_for": today().isoformat()}, headers=headers),
        )
    async with company["factory"]() as session:
        rows = await session.scalar(
            select(func.count()).select_from(StockCountExecution).where(StockCountExecution.routine_id == uuid.UUID(routine["id"]))
        )

    assert sorted(answer.status_code for answer in answers) == [200, 201]
    assert len({answer.json()["data"]["id"] for answer in answers}) == 1
    assert rows == 1


async def test_another_date_while_one_is_open(client, as_admin, stocked, make_execution, db_session):
    """Case 36."""
    for status in ("in_progress", "awaiting_validation"):
        execution = await make_execution(
            routine=stocked["routine"], scheduled_for=days_ago(1), status=status,
            submitted_at=datetime.now(UTC) if status != "in_progress" else None,
        )  # fmt: skip
        response = await start(client, as_admin, stocked["routine"])
        assert (response.status_code, error(response)["code"]) == (409, "OCCURRENCE_BLOCKED_BY_OPEN")
        assert execution.code in error(response)["message"]
        await db_session.delete(execution)
        await db_session.flush()


async def test_another_date_after_the_first_is_closed(client, as_admin, admin_a, stocked, make_execution):
    """Case 37."""
    await make_execution(routine=stocked["routine"], scheduled_for=days_ago(2), **completed(admin_a))
    await make_execution(routine=stocked["routine"], scheduled_for=days_ago(1), **cancelled(admin_a))

    assert (await start(client, as_admin, stocked["routine"])).status_code == 201


async def test_a_paused_routine(client, as_admin, stocked, db_session):
    """Case 38."""
    stocked["routine"].status = "paused"
    await db_session.flush()

    response = await start(client, as_admin, stocked["routine"])

    assert (response.status_code, error(response)["code"]) == (409, "ROUTINE_PAUSED")


async def test_only_inactive_groups(client, as_admin, stocked, db_session):
    """Case 39."""
    stocked["group"].is_active = False
    await db_session.flush()

    response = await start(client, as_admin, stocked["routine"])

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "ROUTINE_NO_ACTIVE_GROUPS", None,
    )  # fmt: skip


async def test_inactive_groups_and_items_are_skipped(client, as_admin, stocked, make_group, make_item, db_session):
    """Case 40."""
    extra = await make_group("Inativo", items=[await make_item(name="Milho")], is_active=False)
    from src.modules.stock_count.database.model import StockCountRoutineGroup

    db_session.add(StockCountRoutineGroup(company_id=extra.company_id, routine_id=stocked["routine"].id, group_id=extra.id, position=1))
    stocked["items"][1].is_active = False
    await db_session.flush()

    data = (await start(client, as_admin, stocked["routine"])).json()["data"]

    names = await db_session.scalars(
        select(StockCountItem.item_name).where(StockCountItem.execution_id == uuid.UUID(data["id"]))
    )
    assert list(names) == ["Arroz"]
    assert [group["name"] for group in data["groups"]] == ["Secos"]


async def test_who_starts_an_occurrence(client, as_stockist, stockist_a, make_routine, make_group):
    """Case 41."""
    group = await make_group()
    mine = await make_routine("Minha", groups=[group], responsible=stockist_a)
    other = await make_routine("Do admin", groups=[group])

    assert (await start(client, as_stockist, mine)).status_code == 201
    response = await start(client, as_stockist, other)
    assert (response.status_code, error(response)["code"]) == (403, "NOT_RESPONSIBLE")


async def test_a_deactivated_default_responsible(client, as_admin, admin_a, make_routine, make_group, db_session, company_a):
    """Case 42."""
    gone, member = await create_member(db_session, company_a, name="Saiu", role="stockist")
    group = await make_group()
    routine = await make_routine(groups=[group], responsible=(gone, member))
    member.is_active = False
    await db_session.flush()

    refused = await start(client, as_admin, routine)
    accepted = await start(client, as_admin, routine, responsible_id=str(admin_a[0].id))

    assert (refused.status_code, error(refused)["code"]) == (422, "RESPONSIBLE_INVALID")
    assert error(refused)["message"] == "O responsável padrão foi desativado. Escolha outro."
    assert accepted.status_code == 201


async def test_the_routine_edited_after_start(client, as_admin, stocked):
    """Case 43."""
    data = (await start(client, as_admin, stocked["routine"])).json()["data"]
    await client.patch(
        f"{STOCK_COUNT_URL}/routines/{stocked['routine'].id}", json={"name": "Renomeada", "instructions": "Nova"}, headers=as_admin
    )

    detail = (await client.get(f"{EXECUTIONS_URL}/{data['id']}", headers=as_admin)).json()["data"]

    assert (detail["routine"]["name"], detail["instructions"]) == ("Diária", "Contar a despensa")


async def test_cancel_days(client, as_admin, stocked, db_session):
    """Case 44."""
    for day in (days_ago(1), today(), today() + timedelta(days=3)):  # the overdue first: after today it is no longer one
        response = await cancel_day(client, as_admin, stocked["routine"], day)
        data = response.json()["data"]
        assert (response.status_code, data["status"], data["cancel_reason"]) == (201, "cancelled", "Feriado municipal")
        assert data["progress"]["total"] == 0 and data["day_cancelled"] is True
    events = await db_session.scalars(select(StockCountEvent.event_type))
    assert list(events) == ["day_cancelled"] * 3
    row = (await client.get(f"{STOCK_COUNT_URL}/routines/{stocked['routine'].id}", headers=as_admin)).json()["data"]
    assert row["overdue_date"] is None and row["startable_date"] is None


async def test_cancel_a_day_twice(client, as_admin, stocked):
    """Case 45."""
    await cancel_day(client, as_admin, stocked["routine"])

    assert (await cancel_day(client, as_admin, stocked["routine"])).status_code == 200


async def test_days_that_cannot_be_cancelled(client, as_admin, stocked):
    """Case 46."""
    await start(client, as_admin, stocked["routine"])

    started = await cancel_day(client, as_admin, stocked["routine"])
    old = await cancel_day(client, as_admin, stocked["routine"], days_ago(3))
    far = await cancel_day(client, as_admin, stocked["routine"], today() + timedelta(days=40))

    assert (started.status_code, error(started)["code"]) == (409, "OCCURRENCE_ALREADY_STARTED")
    for response in (old, far):
        assert (response.status_code, error(response)["code"]) == (422, "OCCURRENCE_INVALID_DATE")


async def test_start_a_cancelled_day(client, as_admin, stocked):
    """Case 47."""
    await cancel_day(client, as_admin, stocked["routine"])

    response = await start(client, as_admin, stocked["routine"])

    assert (response.status_code, error(response)["code"]) == (409, "OCCURRENCE_CANCELLED")


async def test_a_stockist_cannot_cancel_a_day(client, as_stockist, stocked):
    """Case 48."""
    response = await cancel_day(client, as_stockist, stocked["routine"])

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_a_failing_item_leaves_nothing(client, as_admin, stocked, db_session, monkeypatch, company_a):
    """Case 49: an item vanished between the composition and the insert."""
    from src.modules.stock_count.services.executions import occurrences

    real = occurrences.compose_routine

    async def with_a_ghost(*args, **kwargs):
        composition = await real(*args, **kwargs)
        composition.items.append(_ghost(composition.items[-1]))
        return composition

    monkeypatch.setattr(occurrences, "compose_routine", with_a_ghost)
    failed = await start(client, as_admin, stocked["routine"])
    monkeypatch.setattr(occurrences, "compose_routine", real)
    ok = await start(client, as_admin, stocked["routine"])

    assert (failed.status_code, error(failed)["code"]) == (422, "SELECTION_INVALID")
    assert ok.json()["data"]["code"] == "CT-0001"
    total = select(func.count()).select_from(StockCountExecution).where(StockCountExecution.company_id == company_a.id)
    assert await db_session.scalar(total) == 1
    counter = await db_session.scalar(select(StockCountCounter.last_number).where(StockCountCounter.company_id == company_a.id))
    assert counter == 1


def _ghost(info):
    from dataclasses import replace

    return replace(info, id=uuid.uuid4())


async def test_isolation(client, as_admin_b, stocked, make_execution):
    """Case 50."""
    execution = await make_execution(routine=stocked["routine"], scheduled_for=days_ago(1))
    answers = [
        await start(client, as_admin_b, stocked["routine"]),
        await cancel_day(client, as_admin_b, stocked["routine"]),
        await client.get(f"{EXECUTIONS_URL}/{execution.id}", headers=as_admin_b),
        await client.post(f"{EXECUTIONS_URL}/{execution.id}/cancel", json={"reason": "Não é minha"}, headers=as_admin_b),
        await client.post(f"{EXECUTIONS_URL}/{execution.id}/start", headers=as_admin_b),
    ]

    assert [answer.status_code for answer in answers] == [404] * 5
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


async def test_moved_count(client, as_admin, stocked, db_session):
    """Case 52."""
    data = (await start(client, as_admin, stocked["routine"])).json()["data"]
    before = [row for row in (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"] if row["id"] == data["id"]]
    rounds = list(
        await db_session.scalars(select(StockCountRound).join(StockCountItem).where(StockCountItem.execution_id == uuid.UUID(data["id"])))
    )
    for round_ in rounds:
        round_.status, round_.submitted_at, round_.moved_during_count = "submitted", datetime.now(UTC), True
    await db_session.flush()

    after = [row for row in (await client.get(EXECUTIONS_URL, headers=as_admin)).json()["data"] if row["id"] == data["id"]]

    assert (before[0]["moved_count"], after[0]["moved_count"]) == (0, 2)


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


async def test_started_event(client, as_admin, stocked, make_item, db_session):
    """Case 56; Stock-Count 14 case 1: the responsible when the count starts."""
    item = await make_item(name="Milho")
    draft = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": [str(item.id)]}, headers=as_admin)).json()["data"]
    await client.post(f"{EXECUTIONS_URL}/{draft['id']}/start", headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{draft['id']}/start", headers=as_admin)
    occurrence = (await start(client, as_admin, stocked["routine"])).json()["data"]

    events = {
        execution_id: [(event.event_type, event.details) for event in await _events(db_session, execution_id)]
        for execution_id in (draft["id"], occurrence["id"])
    }

    assert events[draft["id"]] == [
        ("started", {"scope": "items", "modality": "blind", "items": 1, "responsible": draft["responsible"]["name"]})
    ]
    assert events[occurrence["id"]] == [
        ("started", {"scope": "routine", "modality": "blind", "items": 2, "responsible": occurrence["responsible"]["name"]})
    ]


async def _events(db_session, execution_id) -> list[StockCountEvent]:
    return list(await db_session.scalars(select(StockCountEvent).where(StockCountEvent.execution_id == uuid.UUID(execution_id))))


async def test_preview_by_groups(client, as_admin, make_group, make_item):
    """Case 57."""
    rice, beans = await make_item(name="Arroz"), await make_item(name="Feijão")
    first, second = await make_group("A", items=[rice, beans]), await make_group("B", items=[rice])

    data = (
        await client.post(
            f"{EXECUTIONS_URL}/preview", json={"scope": "groups", "group_ids": [str(first.id), str(second.id)]}, headers=as_admin
        )
    ).json()["data"]

    assert data["groups"] == [
        {"id": str(first.id), "name": "A", "item_count": 2},
        {"id": str(second.id), "name": "B", "item_count": 1},
    ]
    assert data["item_count"] == 2


async def test_groups_carry_the_frozen_id(client, as_admin, stocked, db_session):
    """Case 58 (the items filter by group arrives with Stock-Count 05)."""
    data = (await start(client, as_admin, stocked["routine"])).json()["data"]

    frozen = await db_session.scalar(
        select(StockCountExecutionGroup).where(StockCountExecutionGroup.execution_id == uuid.UUID(data["id"]))
    )

    assert [group["id"] for group in data["groups"]] == [str(frozen.id)]
    assert frozen.group_id == stocked["group"].id


async def test_a_started_then_cancelled_day_is_cancelled(client, as_admin, admin_a, stocked, make_execution):
    """Case 47 (a day started and then cancelled is cancelled too)."""
    await make_execution(routine=stocked["routine"], scheduled_for=today(), **cancelled(admin_a))

    response = await start(client, as_admin, stocked["routine"])

    assert (response.status_code, error(response)["code"]) == (409, "OCCURRENCE_CANCELLED")


async def test_search_ignores_accents_in_routine_and_group_names(client, as_admin, make_item, make_group, make_routine):
    """Case 27 (search by routine and group name, without accents)."""
    group = await make_group("Câmara fria", items=[await make_item(name="Peixe")])
    routine = await make_routine("Contagem Mensal Pública", groups=[group])
    data = (await start(client, as_admin, routine)).json()["data"]

    async def codes(search: str) -> list[str]:
        return [row["code"] for row in (await client.get(EXECUTIONS_URL, params={"search": search}, headers=as_admin)).json()["data"]]

    assert await codes("camara") == [data["code"]]
    assert await codes("publica") == [data["code"]]
