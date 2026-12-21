"""The overview, the responsibles and the routes that left (Stock-Count 53 §10, cases 01 to 08)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from src.modules.stock_count.database.model import StockCountExecutionGroup
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, completed, error, today
from tests.modules.team.conftest import create_member

pytestmark = pytest.mark.anyio

OVERVIEW_URL = f"{STOCK_COUNT_URL}/overview"
EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def keys_of(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in keys_of(child)}
    if isinstance(value, list):
        return {key for child in value for key in keys_of(child)}
    return set()


async def test_the_overview_has_no_routine_indicator(client, as_admin):
    """Case 01."""
    response = await client.get(OVERVIEW_URL, headers=as_admin)

    data = response.json()["data"]
    assert response.status_code == 200, response.text
    assert set(data) == {"today", "in_progress", "awaiting_validation", "completed_this_month", "last_complete_count_at"}
    assert not keys_of(data) & {"scheduled_today", "overdue"}


async def test_the_counters(client, as_admin, admin_a, make_execution):
    """Case 02."""
    await make_execution()
    await make_execution()
    await make_execution(status="awaiting_validation", submitted_at=datetime.now(UTC))
    await make_execution(**completed(admin_a))
    first_of_month = today().replace(day=1)
    last_month = datetime(first_of_month.year, first_of_month.month, 1, 12, tzinfo=UTC) - timedelta(days=2)
    await make_execution(**(completed(admin_a) | {"validated_at": last_month, "submitted_at": last_month}))

    data = (await client.get(OVERVIEW_URL, headers=as_admin)).json()["data"]

    assert (data["in_progress"], data["awaiting_validation"], data["completed_this_month"]) == (2, 1, 1)
    assert data["today"] == today().isoformat()


async def test_the_last_complete_count_is_the_cut_of_the_last_one_not_reversed(client, as_admin, admin_a, make_execution):
    """Case 03 (R19)."""
    now = datetime.now(UTC)
    older = await make_execution(**(completed(admin_a) | {"completeness": "complete", "missing_items": 0, "cut_at": now - timedelta(days=3)}))
    await make_execution(**(completed(admin_a) | {"completeness": "complete", "missing_items": 0, "cut_at": now - timedelta(days=1), "reversed_at": now, "reversed_by": admin_a[0].id, "reversed_by_name": "Admin A", "reversal_reason": "Contagem lançada errada"}))
    await make_execution(**(completed(admin_a) | {"completeness": "partial", "missing_items": 2, "cut_at": now}))

    data = (await client.get(OVERVIEW_URL, headers=as_admin)).json()["data"]

    assert datetime.fromisoformat(data["last_complete_count_at"]) == older.cut_at


async def test_who_reads_the_overview(client, as_stockist, as_cook):
    """Case 04."""
    stockist = await client.get(OVERVIEW_URL, headers=as_stockist)
    cook = await client.get(OVERVIEW_URL, headers=as_cook)

    assert stockist.status_code == 200
    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_the_responsibles_are_the_active_admins_stockists_and_cooks(
    client, as_admin, as_stockist, admin_a, stockist_a, cook_a, db_session, company_a, company_b
):
    """Case 05: by name; the inactive and the ones of another company stay out; only the admin reads."""
    await create_member(db_session, company_a, name="Saiu", role="stockist", is_active=False)
    await create_member(db_session, company_b, name="De fora", role="cook")

    response = await client.get(f"{STOCK_COUNT_URL}/responsibles", headers=as_admin)
    refused = await client.get(f"{STOCK_COUNT_URL}/responsibles", headers=as_stockist)

    assert [(row["name"], row["role"]) for row in response.json()["data"]] == [
        ("Admin A", "admin"), ("Cozinheiro A", "cook"), ("Estoquista A", "stockist"),
    ]  # fmt: skip
    assert (refused.status_code, error(refused)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_the_routes_that_left_answer_404(client, as_admin):
    """Case 06: routines, the preview, the schedule and the count groups."""
    some_id = uuid.uuid4()
    calls = [
        client.get(f"{STOCK_COUNT_URL}/routines", headers=as_admin),
        client.get(f"{STOCK_COUNT_URL}/routines/{some_id}", headers=as_admin),
        client.post(f"{STOCK_COUNT_URL}/routines", json={}, headers=as_admin),
        client.patch(f"{STOCK_COUNT_URL}/routines/{some_id}", json={}, headers=as_admin),
        client.patch(f"{STOCK_COUNT_URL}/routines/{some_id}/status", json={}, headers=as_admin),
        client.post(f"{STOCK_COUNT_URL}/routines/preview", json={}, headers=as_admin),
        client.get(f"{STOCK_COUNT_URL}/schedule", headers=as_admin),
        client.get(f"{STOCK_COUNT_URL}/groups", headers=as_admin),
        client.post(f"{STOCK_COUNT_URL}/groups", json={}, headers=as_admin),
        client.get(f"{STOCK_COUNT_URL}/groups/options", headers=as_admin),
        client.get(f"{STOCK_COUNT_URL}/groups/{some_id}", headers=as_admin),
        client.patch(f"{STOCK_COUNT_URL}/groups/{some_id}", json={}, headers=as_admin),
        client.patch(f"{STOCK_COUNT_URL}/groups/{some_id}/status", json={}, headers=as_admin),
    ]
    for call in calls:
        response = await call
        assert response.status_code in (404, 405), (response.request.method, response.request.url.path, response.status_code)


async def test_an_old_routine_count_is_still_found_by_the_routine(client, as_admin, make_routine, make_execution):
    """Case 07 (the history, decision 201): the name of the routine is copied into the count."""
    routine = await make_routine("Diária")
    execution = await make_execution(routine=routine, scheduled_for=today())
    await make_execution()

    listed = await client.get(EXECUTIONS_URL, params={"routine_id": str(routine.id)}, headers=as_admin)

    rows = listed.json()["data"]
    assert [row["id"] for row in rows] == [str(execution.id)]
    assert rows[0]["routine"] == {"id": str(routine.id), "name": "Diária"}


async def test_an_old_count_by_count_groups_shows_its_frozen_groups(client, as_admin, make_group, make_execution, company_a, db_session):
    """Case 08."""
    group = await make_group("Secos")
    execution = await make_execution(scope="groups")
    db_session.add(
        StockCountExecutionGroup(
            company_id=company_a.id, execution_id=execution.id, group_id=group.id, group_name="Secos", position=0
        )
    )
    await db_session.flush()

    response = await client.get(f"{EXECUTIONS_URL}/{execution.id}", headers=as_admin)

    assert response.status_code == 200, response.text
    assert [(card["name"], card["total"]) for card in response.json()["data"]["groups"]] == [("Secos", 0)]
