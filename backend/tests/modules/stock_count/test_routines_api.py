"""Routines: register, edit, pause, list, preview and responsibles (Stock-Count 03 §10, cases 15 to
36 and 53 to 62)."""

import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import event, func, select

from src.modules.stock_count.database.model import (
    StockCountExecution,
    StockCountGroup,
    StockCountRoutine,
    StockCountRoutineGroup,
)
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, committed_item, error, today
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

ROUTINES_URL = f"{STOCK_COUNT_URL}/routines"


def routine_body(groups, responsible, name: str = "Contagem diária", **extra) -> dict:
    return {
        "name": name,
        "default_responsible_id": str(responsible[0].id),
        "frequency": "daily",
        "scheduled_time": "08:00",
        "group_ids": [str(group.id) for group in groups],
        **extra,
    }


async def create(client, headers, payload) -> dict:
    response = await client.post(ROUTINES_URL, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


@pytest.fixture
async def two_groups(make_group):
    return [await make_group("Câmara fria"), await make_group("Secos")]


async def test_admin_creates_a_daily_routine(client, as_admin, admin_a, two_groups):
    """Case 15."""
    data = await create(client, as_admin, routine_body([two_groups[1], two_groups[0]], admin_a))

    assert "code" not in data
    assert data["starts_on"] == today().isoformat()
    assert [group["name"] for group in data["groups"]] == ["Secos", "Câmara fria"]
    assert all(set(group) == {"id", "name", "is_active"} for group in data["groups"])
    assert data["last_changed_by_name"] == "Admin A"
    assert data["default_responsible"] == {"id": str(admin_a[0].id), "name": "Admin A"}
    assert (data["modality"], data["status"], data["timezone"]) == ("blind", "active", "America/Sao_Paulo")


async def test_the_name_is_unique(client, as_admin, admin_a, two_groups):
    """Case 16."""
    await create(client, as_admin, routine_body(two_groups, admin_a, name="Contagem Diária"))

    response = await client.post(ROUTINES_URL, json=routine_body(two_groups, admin_a, name="contagem diaria"), headers=as_admin)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (409, "ROUTINE_NAME_TAKEN", "name")


async def test_invalid_responsibles(client, as_admin, cook_a, admin_b, two_groups, db_session, company_a):
    """Case 17."""
    inactive = await create_member(db_session, company_a, name="Inativo", role="stockist", is_active=False)

    for responsible in (cook_a, inactive, admin_b):
        response = await client.post(ROUTINES_URL, json=routine_body(two_groups, responsible), headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (422, "ROUTINE_RESPONSIBLE_INVALID")
        assert error(response)["field"] == "default_responsible_id"


async def test_invalid_groups(client, as_admin, admin_a, make_group, company_b):
    """Case 18."""
    theirs = await make_group("Deles", company=company_b, items=[])
    inactive = await make_group("Inativo", is_active=False)
    unknown = type("Unknown", (), {"id": uuid.uuid4()})()

    for group in (unknown, theirs, inactive):
        response = await client.post(ROUTINES_URL, json=routine_body([group], admin_a, name=f"R {group.id}"), headers=as_admin)
        assert (response.status_code, error(response)["code"]) == (422, "ROUTINE_GROUP_INVALID")


async def test_only_inactive_groups_left(client, as_admin, admin_a, two_groups, db_session):
    """Case 19."""
    routine = await create(client, as_admin, routine_body(two_groups, admin_a))
    for group in two_groups:
        group.is_active = False
    await db_session.flush()

    response = await client.patch(
        f"{ROUTINES_URL}/{routine['id']}", json={"group_ids": [str(group.id) for group in two_groups]}, headers=as_admin
    )

    assert (response.status_code, error(response)["code"]) == (422, "ROUTINE_NO_ACTIVE_GROUPS")


@pytest.mark.parametrize(
    "calendar",
    [
        {"frequency": "weekly"},
        {"frequency": "daily", "weekdays": [1]},
        {"frequency": "monthly"},
        {"frequency": "weekly", "weekdays": [1, 1]},
    ],
)
async def test_incoherent_calendars(client, as_admin, admin_a, two_groups, calendar):
    """Case 20."""
    response = await client.post(ROUTINES_URL, json=routine_body(two_groups, admin_a, **calendar), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


@pytest.mark.parametrize("count", [0, 21])
async def test_group_list_size(client, as_admin, admin_a, count):
    """Case 21."""
    payload = routine_body([], admin_a) | {"group_ids": [str(uuid.uuid4()) for _ in range(count)]}

    response = await client.post(ROUTINES_URL, json=payload, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_roles(client, as_stockist, as_cook, stockist_a, two_groups):
    """Case 22."""
    stockist_creates = await client.post(ROUTINES_URL, json=routine_body(two_groups, stockist_a), headers=as_stockist)
    cook_lists = await client.get(ROUTINES_URL, headers=as_cook)

    assert (stockist_creates.status_code, error(stockist_creates)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (cook_lists.status_code, error(cook_lists)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.get(ROUTINES_URL, headers=as_stockist)).status_code == 200


async def test_patch_of_the_name_keeps_the_start(client, as_admin, admin_a, two_groups):
    """Case 23."""
    start = (today() - timedelta(days=10)).isoformat()
    routine = await create(client, as_admin, routine_body(two_groups, admin_a, starts_on=start))

    response = await client.patch(f"{ROUTINES_URL}/{routine['id']}", json={"name": "Outro nome"}, headers=as_admin)

    assert response.json()["data"]["starts_on"] == start


async def test_patch_of_the_calendar_restarts_today(client, as_admin, admin_a, two_groups):
    """Case 24."""
    start = (today() - timedelta(days=10)).isoformat()
    routine = await create(client, as_admin, routine_body(two_groups, admin_a, starts_on=start))

    response = await client.patch(
        f"{ROUTINES_URL}/{routine['id']}", json={"frequency": "weekly", "weekdays": [1, 3]}, headers=as_admin
    )

    assert response.json()["data"]["starts_on"] == today().isoformat()
    assert response.json()["data"]["weekdays"] == [1, 3]


async def test_patch_of_the_calendar_with_an_explicit_start(client, as_admin, admin_a, two_groups):
    """Case 25."""
    routine = await create(client, as_admin, routine_body(two_groups, admin_a))
    start = (today() + timedelta(days=3)).isoformat()

    response = await client.patch(
        f"{ROUTINES_URL}/{routine['id']}", json={"frequency": "monthly", "month_day": 5, "starts_on": start}, headers=as_admin
    )

    assert response.json()["data"]["starts_on"] == start
    assert (response.json()["data"]["frequency"], response.json()["data"]["month_day"]) == ("monthly", 5)


async def test_patch_that_leaves_a_weekly_without_days(client, as_admin, admin_a, two_groups):
    """Case 26."""
    routine = await create(client, as_admin, routine_body(two_groups, admin_a, frequency="weekly", weekdays=[1]))
    url = f"{ROUTINES_URL}/{routine['id']}"

    cleared = await client.patch(url, json={"weekdays": None}, headers=as_admin)
    switched = await client.patch(url, json={"frequency": "daily"}, headers=as_admin)
    back = await client.patch(url, json={"frequency": "weekly"}, headers=as_admin)

    assert (cleared.status_code, error(cleared)["code"]) == (422, "VALIDATION_ERROR")
    assert switched.status_code == 200 and switched.json()["data"]["weekdays"] is None
    assert (back.status_code, error(back)["code"]) == (422, "VALIDATION_ERROR")


async def test_an_inactive_group_already_linked_may_stay(client, as_admin, admin_a, two_groups, db_session):
    """Case 27."""
    routine = await create(client, as_admin, routine_body(two_groups, admin_a))
    two_groups[0].is_active = False
    await db_session.flush()

    response = await client.patch(
        f"{ROUTINES_URL}/{routine['id']}", json={"group_ids": [str(group.id) for group in two_groups]}, headers=as_admin
    )

    assert response.status_code == 200
    assert [group["is_active"] for group in response.json()["data"]["groups"]] == [False, True]


async def test_patch_leaves_recorded_executions_alone(client, as_admin, admin_a, stockist_a, two_groups, make_execution, db_session):
    """Case 28."""
    routine = await create(client, as_admin, routine_body(two_groups, admin_a, instructions="Contar tudo"))
    stored = await db_session.get(StockCountRoutine, uuid.UUID(routine["id"]))
    execution = await make_execution(routine=stored, instructions="Contar tudo")

    await client.patch(
        f"{ROUTINES_URL}/{routine['id']}",
        json={"name": "Outro nome", "instructions": "Nova", "default_responsible_id": str(stockist_a[0].id)},
        headers=as_admin,
    )
    await db_session.refresh(execution)

    assert (execution.routine_name, execution.instructions, execution.responsible_name) == (
        "Contagem diária", "Contar tudo", "Admin A",
    )  # fmt: skip


async def test_pause_and_resume(client, as_admin, admin_a, two_groups):
    """Case 29."""
    start = (today() - timedelta(days=10)).isoformat()
    routine = await create(client, as_admin, routine_body(two_groups, admin_a, starts_on=start))
    url = f"{ROUTINES_URL}/{routine['id']}/status"

    answers = [
        await client.patch(url, json={"status": "paused"}, headers=as_admin),
        await client.patch(url, json={"status": "paused"}, headers=as_admin),
        await client.patch(url, json={"status": "active"}, headers=as_admin),
    ]

    assert [answer.status_code for answer in answers] == [200, 200, 200]
    assert [answer.json()["data"]["status"] for answer in answers] == ["paused", "paused", "active"]
    assert answers[1].json()["data"]["starts_on"] == start
    assert answers[2].json()["data"]["starts_on"] == today().isoformat()


async def test_default_list_order(client, as_admin, make_routine):
    """Case 30."""
    await make_routine("Bebidas")
    await make_routine("Açougue", status="paused")
    await make_routine("Carnes")

    response = await client.get(ROUTINES_URL, headers=as_admin)

    assert [routine["name"] for routine in response.json()["data"]] == ["Bebidas", "Carnes", "Açougue"]
    assert response.json()["meta"]["total_items"] == 3


async def test_filters(client, as_admin, make_routine, stockist_a):
    """Case 31."""
    await make_routine("Pausada", status="paused")
    await make_routine("Semanal", frequency="weekly", weekdays=[1])
    await make_routine("Do estoquista", responsible=stockist_a)

    async def names(**params) -> list[str]:
        return [r["name"] for r in (await client.get(ROUTINES_URL, params=params, headers=as_admin)).json()["data"]]

    assert await names(status="paused") == ["Pausada"]
    assert await names(frequency="weekly") == ["Semanal"]
    assert await names(responsible_id=str(stockist_a[0].id)) == ["Do estoquista"]


async def test_search(client, as_admin, make_routine, make_group, make_item):
    """Case 32."""
    cheese = await make_item(name="Queijo Muçarela")
    await make_routine("Fechamento", groups=[await make_group("Laticínios", items=[cheese])])
    await make_routine("Abertura", groups=[await make_group("Hortifrúti")])

    async def names(search: str) -> list[str]:
        return [r["name"] for r in (await client.get(ROUTINES_URL, params={"search": search}, headers=as_admin)).json()["data"]]

    assert "code" not in (await client.get(ROUTINES_URL, headers=as_admin)).json()["data"][0]
    assert await names("fecha") == ["Fechamento"]
    assert await names("hortifruti") == ["Abertura"]
    assert await names("mucarela") == ["Fechamento"]


async def test_unique_items_count_once(client, as_admin, make_routine, make_group, make_item):
    """Case 33."""
    shared, other = await make_item(name="Arroz"), await make_item(name="Feijão")
    await make_routine("Dupla", groups=[await make_group("A", items=[shared]), await make_group("B", items=[shared, other])])

    [routine] = (await client.get(ROUTINES_URL, headers=as_admin)).json()["data"]

    assert routine["unique_item_count"] == 2


async def test_another_company_s_routine(client, as_admin_b, make_routine):
    """Case 34."""
    routine = await make_routine()
    url = f"{ROUTINES_URL}/{routine.id}"

    answers = [
        await client.get(url, headers=as_admin_b),
        await client.patch(url, json={"name": "Minha"}, headers=as_admin_b),
        await client.patch(f"{url}/status", json={"status": "paused"}, headers=as_admin_b),
    ]

    assert [(answer.status_code, error(answer)["code"]) for answer in answers] == [(404, "ROUTINE_NOT_FOUND")] * 3


async def test_simultaneous_creations(committed_stock_count_company):
    """Case 35."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    company = committed_stock_count_company
    item = await committed_item(company, "Arroz")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        group = (
            await client.post(f"{STOCK_COUNT_URL}/groups", json={"name": "Secos", "item_ids": [str(item.id)]}, headers=company["admin"])
        ).json()["data"]
        payload = {
            "name": "Corrida", "default_responsible_id": str(company["admin_id"]), "frequency": "daily",
            "scheduled_time": "08:00", "group_ids": [group["id"]],
        }  # fmt: skip
        answers = await asyncio.gather(
            client.post(ROUTINES_URL, json=payload, headers=company["admin"]),
            client.post(ROUTINES_URL, json=payload, headers=company["admin"]),
        )

    assert sorted(answer.status_code for answer in answers) == [201, 409]


async def test_the_list_runs_a_fixed_number_of_queries(client, as_admin, make_routine, make_group, make_execution, db_session):
    """Case 36."""
    group = await make_group()

    async def statements_of_the_list() -> int:
        statements: list[str] = []

        def count(conn, cursor, statement, *args):
            statements.append(statement)

        sync = db_session.bind.sync_engine if hasattr(db_session.bind, "sync_engine") else db_session.bind
        event.listen(sync, "before_cursor_execute", count)
        try:
            response = await client.get(ROUTINES_URL, params={"page_size": 100}, headers=as_admin)
        finally:
            event.remove(sync, "before_cursor_execute", count)
        assert response.status_code == 200
        return len(statements)

    for number in range(5):
        routine = await make_routine(f"R{number:02d}", groups=[group])
        await make_execution(routine=routine, scheduled_for=today() - timedelta(days=1))
    few = await statements_of_the_list()
    for number in range(5, 50):
        routine = await make_routine(f"R{number:02d}", groups=[group])
        await make_execution(routine=routine, scheduled_for=today() - timedelta(days=1))
    many = await statements_of_the_list()

    assert few == many


async def test_group_filter(client, as_admin, make_routine, make_group, company_b):
    """Case 53."""
    group, other = await make_group("Alvo"), await make_group("Outro")
    theirs = await make_group("Deles", company=company_b, items=[])
    await make_routine("Um", groups=[group])
    await make_routine("Dois", groups=[other, group])
    await make_routine("Fora", groups=[other])

    async def names(group_id) -> list[str]:
        params = {"group_id": str(group_id)}
        return [r["name"] for r in (await client.get(ROUTINES_URL, params=params, headers=as_admin)).json()["data"]]

    assert await names(group.id) == ["Dois", "Um"]
    assert await names(theirs.id) == []


async def test_startable_date_and_can_start(client, as_admin, as_stockist, stockist_a, make_routine, make_execution):
    """Case 54."""
    yesterday = today() - timedelta(days=1)
    daily = await make_routine("Diária hoje")
    late = await make_routine("Atrasada", frequency="weekly", weekdays=[yesterday.isoweekday()], starts_on=yesterday)
    paused = await make_routine("Pausada", status="paused", starts_on=yesterday)
    blocked = await make_routine("Bloqueada", starts_on=yesterday)
    open_one = await make_execution(routine=blocked, scheduled_for=yesterday)
    mine = await make_routine("Minha", responsible=stockist_a)

    async def rows(headers) -> dict:
        return {r["name"]: r for r in (await client.get(ROUTINES_URL, headers=headers)).json()["data"]}

    admin, stockist = await rows(as_admin), await rows(as_stockist)

    assert (admin["Diária hoje"]["startable_date"], admin["Diária hoje"]["can_start"]) == (today().isoformat(), True)
    assert (admin["Atrasada"]["startable_date"], admin["Atrasada"]["can_start"]) == (yesterday.isoformat(), True)
    assert (admin["Pausada"]["startable_date"], admin["Pausada"]["can_start"]) == (None, False)
    assert admin["Bloqueada"]["can_start"] is False
    assert admin["Bloqueada"]["open_execution"] == {"id": str(open_one.id), "code": "CT-0001", "status": "in_progress"}
    assert (stockist["Minha"]["can_start"], stockist["Diária hoje"]["can_start"]) == (True, False)
    assert daily.id and late.id and paused.id and mine.id


async def test_modality_lock(client, as_admin, admin_a, make_routine, make_execution, make_group):
    """Case 55."""
    group = await make_group()
    new = await make_routine("Nova", groups=[group])
    started = await make_routine("Iniciada", groups=[group])
    await make_execution(routine=started)
    day_off = await make_routine("Dia cancelado", groups=[group])
    from tests.modules.stock_count.conftest import cancelled

    await make_execution(routine=day_off, **cancelled(admin_a, started=False))

    async def change(routine, modality: str):
        return await client.patch(f"{ROUTINES_URL}/{routine.id}", json={"modality": modality}, headers=as_admin)

    assert (await change(new, "open")).status_code == 200
    locked = await change(started, "open")
    assert (locked.status_code, error(locked)["code"], error(locked)["field"]) == (409, "ROUTINE_MODALITY_LOCKED", "modality")
    assert error(locked)["message"] == "Esta rotina já iniciou contagens. A modalidade não muda depois disso."
    assert (await change(day_off, "open")).status_code == 200
    assert (await change(started, "blind")).status_code == 200


async def test_modality_locked_flag(client, as_admin, make_routine, make_execution):
    """Case 56."""
    routine = await make_routine()
    url = f"{ROUTINES_URL}/{routine.id}"

    before = (await client.get(url, headers=as_admin)).json()["data"]["modality_locked"]
    await make_execution(routine=routine)
    after = (await client.get(url, headers=as_admin)).json()["data"]["modality_locked"]

    assert (before, after) == (False, True)


async def test_last_changed_by_name(client, as_admin, admin_a, two_groups, db_session, company_a):
    """Case 57."""
    other, _ = await create_member(db_session, company_a, name="Marcos Silva", role="admin")
    as_other = bearer(other, company_a, "admin")
    routine = await create(client, as_admin, routine_body(two_groups, admin_a))
    url = f"{ROUTINES_URL}/{routine['id']}"

    renamed = await client.patch(url, json={"name": "Nova"}, headers=as_other)
    paused = await client.patch(f"{url}/status", json={"status": "paused"}, headers=as_admin)

    assert routine["last_changed_by_name"] == "Admin A"
    assert renamed.json()["data"]["last_changed_by_name"] == "Marcos Silva"
    assert paused.json()["data"]["last_changed_by_name"] == "Admin A"


async def test_preview_of_a_weekly_routine(client, as_admin, make_group, make_item):
    """Case 58."""
    items = [await make_item(name=name) for name in ("Arroz", "Feijão", "Milho")]
    first, second = await make_group("A", items=items), await make_group("B", items=items)

    response = await client.post(
        f"{ROUTINES_URL}/preview",
        json={"frequency": "weekly", "weekdays": [1], "group_ids": [str(first.id), str(second.id)]},
        headers=as_admin,
    )

    data = response.json()["data"]
    mondays = [day for day in (today() + timedelta(days=n) for n in range(21)) if day.isoweekday() == 1][:3]
    assert data["next_dates"] == [day.isoformat() for day in mondays]
    assert (data["group_count"], data["unique_item_count"], data["shared_item_count"]) == (2, 3, 3)


async def test_preview_variations(client, as_admin, as_stockist):
    """Case 59."""
    start = today() + timedelta(days=10)
    future = await client.post(
        f"{ROUTINES_URL}/preview", json={"frequency": "daily", "starts_on": start.isoformat()}, headers=as_admin
    )
    incoherent = await client.post(f"{ROUTINES_URL}/preview", json={"frequency": "weekly"}, headers=as_admin)
    stockist = await client.post(f"{ROUTINES_URL}/preview", json={"frequency": "daily"}, headers=as_stockist)

    assert future.json()["data"]["next_dates"] == [(start + timedelta(days=n)).isoformat() for n in range(3)]
    assert (future.json()["data"]["group_count"], future.json()["data"]["unique_item_count"]) == (0, 0)
    assert (incoherent.status_code, error(incoherent)["code"]) == (422, "VALIDATION_ERROR")
    assert (stockist.status_code, error(stockist)["code"]) == (403, "FORBIDDEN_ROLE")


async def _row_counts(db_session) -> list[int]:
    models = (StockCountRoutine, StockCountRoutineGroup, StockCountGroup, StockCountExecution)
    return [await db_session.scalar(select(func.count()).select_from(model)) for model in models]


async def test_preview_writes_nothing(client, as_admin, make_group, db_session):
    """Case 60."""
    group = await make_group()
    before = await _row_counts(db_session)

    await client.post(f"{ROUTINES_URL}/preview", json={"frequency": "daily", "group_ids": [str(group.id)]}, headers=as_admin)

    assert await _row_counts(db_session) == before


async def test_responsibles(client, as_admin, admin_a, stockist_a, cook_a, admin_b, db_session, company_a):
    """Case 61."""
    await create_member(db_session, company_a, name="Antigo", role="stockist", is_active=False)

    response = await client.get(f"{STOCK_COUNT_URL}/responsibles", headers=as_admin)

    assert response.json()["data"] == [
        {"id": str(admin_a[0].id), "name": "Admin A", "role": "admin"},
        {"id": str(stockist_a[0].id), "name": "Estoquista A", "role": "stockist"},
    ]
    assert cook_a and admin_b


async def test_responsibles_roles_and_messages(client, as_admin, as_stockist, admin_a, make_group, db_session):
    """Case 62."""
    group = await make_group()
    stockist = await client.get(f"{STOCK_COUNT_URL}/responsibles", headers=as_stockist)
    await create(client, as_admin, routine_body([group], admin_a, name="Única"))
    taken = await client.post(ROUTINES_URL, json=routine_body([group], admin_a, name="Única"), headers=as_admin)
    group.is_active = False
    await db_session.flush()
    created = (await client.get(ROUTINES_URL, headers=as_admin)).json()["data"][0]
    no_active = await client.patch(
        f"{ROUTINES_URL}/{created['id']}", json={"group_ids": [str(group.id)]}, headers=as_admin
    )

    assert (stockist.status_code, error(stockist)["code"]) == (403, "FORBIDDEN_ROLE")
    assert error(taken)["message"] == "Já existe uma rotina com este nome. Escolha outro nome."
    assert error(no_active)["message"] == "Adicione ao menos um grupo ativo com insumos para salvar a rotina."
