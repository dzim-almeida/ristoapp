"""Edit, pause and resume a routine (Stock-Count 03 §10)."""

import uuid
from datetime import timedelta

import pytest

from src.modules.stock_count.database.model import StockCountRoutine
from tests.modules.stock_count.conftest import error, today
from tests.modules.stock_count.routine_helpers import (  # noqa: F401
    ROUTINES_URL,
    create,
    routine_body,
    two_groups,
)


pytestmark = pytest.mark.anyio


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
