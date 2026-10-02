"""Team 03: PATCH /api/v1/team/members/{member_id} (name and phone)."""

import pytest
from sqlalchemy import select

from src.modules.auth.database.model import User
from src.modules.auth.security.tokens import decode_access_token
from tests.modules.team.conftest import error, issue_refresh_token

pytestmark = pytest.mark.anyio

BASE = "/api/v1/team/members"


async def edit(client, headers, member_id, json):
    return await client.patch(f"{BASE}/{member_id}", headers=headers, json=json)


async def stored(db_session, user_id) -> User:
    db_session.expunge_all()
    return await db_session.scalar(select(User).where(User.id == user_id))


async def test_edit_name_and_phone(client, db_session, as_admin, make_member, company_a):
    """Team 03 · case 22."""
    user, target = await make_member(company_a, name="Fernanda Santos", phone="11984529011")

    response = await edit(client, as_admin, target.id, {"name": "Fernanda Santos Lima", "phone": "(11) 3412-5678"})

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["name"], data["phone"], data["email"]) == ("Fernanda Santos Lima", "1134125678", user.email)
    row = await stored(db_session, user.id)
    assert (row.name, row.phone, row.email) == ("Fernanda Santos Lima", "1134125678", user.email)


@pytest.mark.parametrize("phone", [None, ""], ids=["null", "empty"])
async def test_null_phone_clears_it(client, db_session, as_admin, make_member, company_a, phone):
    """Team 03 · case 23."""
    user, target = await make_member(company_a, phone="11984529011")

    response = await edit(client, as_admin, target.id, {"name": "Fulano de Tal", "phone": phone})

    assert response.status_code == 200
    assert response.json()["data"]["phone"] is None
    assert (await stored(db_session, user.id)).phone is None


async def test_phone_key_is_required(client, as_admin, make_member, company_a):
    """Team 03 · case 24."""
    _, target = await make_member(company_a)

    response = await edit(client, as_admin, target.id, {"name": "Fulano de Tal"})

    assert response.status_code == 422
    assert "phone" in [d["field"] for d in error(response)["details"]]


async def test_admin_edits_own_name(client, as_admin, admin_a):
    """Team 03 · case 25."""
    response = await edit(client, as_admin, admin_a[1].id, {"name": "Admin Renomeado", "phone": None})

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Admin Renomeado"


@pytest.mark.parametrize(
    ("json", "field"),
    [({"name": "", "phone": None}, "name"), ({"name": "Fulano de Tal", "phone": "123"}, "phone")],
    ids=["empty-name", "invalid-phone"],
)
async def test_invalid_profile_fields(client, as_admin, make_member, company_a, json, field):
    """Team 03 · case 26."""
    _, target = await make_member(company_a)

    response = await edit(client, as_admin, target.id, json)

    assert response.status_code == 422
    assert field in [d["field"] for d in error(response)["details"]]


@pytest.mark.parametrize("extra", [{"email": "novo@ristoapp.com.br"}, {"role": "admin"}], ids=["email", "role"])
async def test_extra_profile_fields_are_refused(client, db_session, as_admin, make_member, company_a, extra):
    """Team 03 · case 27."""
    user, target = await make_member(company_a, name="Fulano de Tal")

    response = await edit(client, as_admin, target.id, {"name": "Outro Nome", "phone": None, **extra})

    assert response.status_code == 422
    row = await stored(db_session, user.id)
    assert (row.name, row.email) == ("Fulano de Tal", user.email)


async def test_new_name_reaches_the_token_on_refresh(client, db_session, as_admin, make_member, company_a):
    """Team 03 · case 28."""
    user, target = await make_member(company_a, name="Nome Antigo")
    raw = await issue_refresh_token(db_session, user, company_a)

    await edit(client, as_admin, target.id, {"name": "Nome Novo", "phone": None})

    refreshed = await client.post("/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={raw}"})
    assert refreshed.status_code == 200
    assert decode_access_token(refreshed.json()["data"]["access_token"]).name == "Nome Novo"
