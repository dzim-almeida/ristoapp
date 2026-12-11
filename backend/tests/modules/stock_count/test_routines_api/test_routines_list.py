"""List of routines: order, filters, search, tenants, concurrency, queries, start and modality
(Stock-Count 03 §10)."""

import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import event

from tests.modules.stock_count.conftest import STOCK_COUNT_URL, committed_item, error, today
from tests.modules.stock_count.routine_helpers import ROUTINES_URL


pytestmark = pytest.mark.anyio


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
