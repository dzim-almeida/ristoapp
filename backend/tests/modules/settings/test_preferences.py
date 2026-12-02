"""Settings 01: theme preference of each user (GET/PATCH /settings/preferences)."""

import pytest
from sqlalchemy import func, select

from src.modules.settings.database.model import UserPreference
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/settings/preferences"


async def test_get_without_record_is_light(client, as_admin):
    """Settings 01 · case 1."""
    response = await client.get(URL, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == {"theme": "light"}
    assert response.headers["cache-control"] == "no-store"


async def test_patch_saves_the_theme(client, as_admin):
    """Settings 01 · case 2."""
    response = await client.patch(URL, json={"theme": "dark"}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == {"theme": "dark"}
    assert (await client.get(URL, headers=as_admin)).json()["data"] == {"theme": "dark"}


async def test_patch_twice_keeps_one_row_per_user(client, db_session, as_admin, admin_a):
    """Settings 01 · case 3."""
    await client.patch(URL, json={"theme": "dark"}, headers=as_admin)
    await client.patch(URL, json={"theme": "system"}, headers=as_admin)

    rows = await db_session.scalar(
        select(func.count()).select_from(UserPreference).where(UserPreference.user_id == admin_a.id)
    )
    assert rows == 1
    assert (await client.get(URL, headers=as_admin)).json()["data"] == {"theme": "system"}


async def test_patch_with_unknown_theme_is_422(client, as_admin):
    """Settings 01 · case 4."""
    response = await client.patch(URL, json={"theme": "blue"}, headers=as_admin)

    assert response.status_code == 422
    assert "theme" in [detail["field"] for detail in response.json()["error"]["details"]]


async def test_preference_is_personal(client, db_session, as_admin, company_a, company_b):
    """Settings 01 · case 5."""
    colleague, _ = await create_member(db_session, company_a, role="stockist")
    stranger, _ = await create_member(db_session, company_b, role="admin")

    await client.patch(URL, json={"theme": "dark"}, headers=as_admin)

    for user, company, role in ((colleague, company_a, "stockist"), (stranger, company_b, "admin")):
        response = await client.get(URL, headers=bearer(user, company, role))
        assert response.json()["data"] == {"theme": "light"}


@pytest.mark.parametrize("role", ["cook", "stockist"])
async def test_every_role_reads_and_saves(client, db_session, company_a, role):
    """Settings 01 · case 6."""
    user, _ = await create_member(db_session, company_a, role=role)
    headers = bearer(user, company_a, role)

    saved = await client.patch(URL, json={"theme": "system"}, headers=headers)
    read = await client.get(URL, headers=headers)

    assert (saved.status_code, read.status_code) == (200, 200)
    assert read.json()["data"] == {"theme": "system"}
