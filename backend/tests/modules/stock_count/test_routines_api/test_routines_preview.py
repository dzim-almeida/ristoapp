"""Who changed last, the preview of the dates and the responsibles (Stock-Count 03 §10, cases 53
to 62)."""

from datetime import timedelta

import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import (
    StockCountExecution,
    StockCountGroup,
    StockCountRoutine,
    StockCountRoutineGroup,
)
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, today
from tests.modules.team.conftest import bearer, create_member
from tests.modules.stock_count.routine_helpers import (  # noqa: F401
    ROUTINES_URL,
    create,
    routine_body,
    two_groups,
)


pytestmark = pytest.mark.anyio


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
