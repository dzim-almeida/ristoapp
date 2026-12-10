"""Register a routine: name, responsibles, groups, calendars and roles (Stock-Count 03 §10)."""

import uuid

import pytest

from tests.modules.stock_count.conftest import error, today
from tests.modules.team.conftest import create_member
from tests.modules.stock_count.routine_helpers import (  # noqa: F401
    ROUTINES_URL,
    create,
    routine_body,
    two_groups,
)


pytestmark = pytest.mark.anyio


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
