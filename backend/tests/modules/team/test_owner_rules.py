"""Team 06: only the owner changes the owner, and only the owner creates, promotes or changes
an admin (ADR-002)."""

import logging

import pytest
from sqlalchemy import func, select

from src.modules.auth.database.model import CompanyMember, User
from tests.modules.team.conftest import bearer, create_session_token, error, snapshot

pytestmark = pytest.mark.anyio

BASE = "/api/v1/team/members"
OWNER_PROTECTED = "Só o próprio dono do restaurante pode alterar a conta dele."
OWNER_ONLY_ACTION = "Só o dono do restaurante pode cadastrar, promover ou alterar administradores."

# Each one would change something if it were accepted
ACTIONS = [
    pytest.param("PATCH", "/role", {"role": "cook"}, id="role"),
    pytest.param("PATCH", "/status", {"is_active": False}, id="status"),
    pytest.param("PATCH", "", {"name": "Nome Trocado", "phone": "(11) 3412-5678"}, id="profile"),
    pytest.param("POST", "/temporary-password", None, id="temporary-password"),
    pytest.param("DELETE", "", None, id="delete"),
]


async def call(client, headers, method, member_id, suffix="", json=None):
    return await client.request(method, f"{BASE}/{member_id}{suffix}", headers=headers, json=json)


def assert_refused(response, code, message):
    assert response.status_code == 403
    assert (error(response)["code"], error(response)["message"]) == (code, message)
    assert "temporary_password" not in response.text


async def company_users(db_session, company) -> int:
    return await db_session.scalar(
        select(func.count()).select_from(CompanyMember).where(CompanyMember.company_id == company.id)
    )


@pytest.fixture
async def admin_b(make_member, company_a, admin_a):
    """An admin who is not the owner: the one trying in the refusal tests."""
    return await make_member(company_a, name="Admin B", role="admin")


@pytest.fixture
def as_admin_b(admin_b, company_a) -> dict[str, str]:
    return bearer(admin_b[0], company_a, "admin")


@pytest.fixture
def make_target(db_session, make_member, company_a):
    """A member with one open session, so a refusal can prove the session survived."""

    async def factory(**overrides):
        user, member = await make_member(company_a, **overrides)
        await create_session_token(db_session, user, company_a)
        return user, member

    return factory


# --- the owner ---------------------------------------------------------------------------------


@pytest.mark.parametrize(("method", "suffix", "json"), ACTIONS)
async def test_admin_cannot_touch_the_owner(
    client, db_session, admin_a, company_a, as_admin_b, no_temporary_password, method, suffix, json
):
    """Team 06 · cases 01 to 05."""
    owner, link = admin_a
    await create_session_token(db_session, owner, company_a)
    before = await snapshot(db_session, owner.id)

    response = await call(client, as_admin_b, method, link.id, suffix, json)

    assert_refused(response, "OWNER_PROTECTED", OWNER_PROTECTED)
    assert await snapshot(db_session, owner.id) == before


@pytest.mark.parametrize(
    ("suffix", "json"),
    [
        pytest.param("/role", {"role": "cook"}, id="demote-to-cook"),
        pytest.param("/role", {"role": "stockist"}, id="demote-to-stockist"),
        pytest.param("/status", {"is_active": False}, id="deactivate"),
    ],
)
@pytest.mark.parametrize(
    ("caller", "code"),
    [
        pytest.param("admin", "OWNER_PROTECTED", id="by-another-admin"),
        pytest.param("owner", "CANNOT_MODIFY_SELF", id="by-the-owner"),
    ],
)
async def test_owner_is_never_demoted_nor_deactivated(
    client, db_session, admin_a, as_admin, as_admin_b, caller, code, suffix, json
):
    """Team 06 · case 36: a clean 403, never the 500 of the owner_is_active_admin constraint."""
    owner, link = admin_a
    before = await snapshot(db_session, owner.id)
    headers = as_admin if caller == "owner" else as_admin_b

    response = await call(client, headers, "PATCH", link.id, suffix, json)

    assert response.status_code == 403
    assert error(response)["code"] == code
    assert await snapshot(db_session, owner.id) == before


# --- another admin -------------------------------------------------------------------------------


@pytest.mark.parametrize(("method", "suffix", "json"), ACTIONS)
async def test_admin_cannot_touch_another_admin(
    client, db_session, as_admin_b, make_target, no_temporary_password, method, suffix, json
):
    """Team 06 · cases 06 to 10."""
    # Pending for the deletion, the only member it would accept
    user, target = await make_target(name="Admin C", role="admin", pending=method == "DELETE")
    before = await snapshot(db_session, user.id)

    response = await call(client, as_admin_b, method, target.id, suffix, json)

    assert_refused(response, "OWNER_ONLY_ACTION", OWNER_ONLY_ACTION)
    assert await snapshot(db_session, user.id) == before


async def test_admin_cannot_reactivate_an_inactive_admin(client, db_session, as_admin_b, make_target):
    """Team 06 · case 11."""
    user, target = await make_target(role="admin", is_active=False)
    before = await snapshot(db_session, user.id)

    response = await call(client, as_admin_b, "PATCH", target.id, "/status", {"is_active": True})

    assert_refused(response, "OWNER_ONLY_ACTION", OWNER_ONLY_ACTION)
    assert await snapshot(db_session, user.id) == before


@pytest.mark.parametrize(
    ("method", "suffix", "json", "status"),
    [
        pytest.param("PATCH", "/role", {"role": "cook"}, 200, id="case-12-role"),
        pytest.param("PATCH", "/status", {"is_active": False}, 200, id="case-13-status"),
        pytest.param("PATCH", "", {"name": "Nome Novo", "phone": None}, 200, id="case-14-profile"),
        pytest.param("POST", "/temporary-password", None, 200, id="case-15-temporary-password"),
        pytest.param("DELETE", "", None, 204, id="case-16-delete"),
    ],
)
async def test_owner_manages_another_admin(
    client, db_session, as_admin, make_target, method, suffix, json, status
):
    """Team 06 · cases 12 to 16."""
    user, target = await make_target(role="admin", pending=method == "DELETE")
    before = await snapshot(db_session, user.id)

    response = await call(client, as_admin, method, target.id, suffix, json)

    assert response.status_code == status
    assert await snapshot(db_session, user.id) != before


# --- the own row ---------------------------------------------------------------------------------


async def test_owner_edits_own_name(client, admin_a, as_admin):
    """Team 06 · case 17."""
    response = await call(client, as_admin, "PATCH", admin_a[1].id, json={"name": "Dona Maria", "phone": None})

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Dona Maria"


async def test_admin_edits_own_name(client, admin_b, as_admin_b):
    """Team 06 · case 18."""
    response = await call(client, as_admin_b, "PATCH", admin_b[1].id, json={"name": "Admin Novo", "phone": None})

    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Admin Novo"


# --- the rest of the team ------------------------------------------------------------------------


@pytest.mark.parametrize("role", ["cook", "stockist"])
async def test_admin_manages_cooks_and_stockists(client, as_admin_b, make_target, role):
    """Team 06 · case 19."""
    _, target = await make_target(role=role)
    _, pending = await make_target(role=role, pending=True)
    other_role = "stockist" if role == "cook" else "cook"

    responses = [
        await call(client, as_admin_b, "PATCH", target.id, "/role", {"role": other_role}),
        await call(client, as_admin_b, "PATCH", target.id, "/status", {"is_active": False}),
        await call(client, as_admin_b, "PATCH", target.id, json={"name": "Nome Novo", "phone": None}),
        await call(client, as_admin_b, "POST", target.id, "/temporary-password"),
        await call(client, as_admin_b, "DELETE", pending.id),
    ]

    assert [r.status_code for r in responses] == [200, 200, 200, 200, 204]


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_admin_cannot_promote_to_admin(client, db_session, as_admin_b, make_target, role):
    """Team 06 · case 20."""
    user, target = await make_target(role=role)
    before = await snapshot(db_session, user.id)

    response = await call(client, as_admin_b, "PATCH", target.id, "/role", {"role": "admin"})

    assert_refused(response, "OWNER_ONLY_ACTION", OWNER_ONLY_ACTION)
    assert await snapshot(db_session, user.id) == before


async def test_company_without_owner_blocks_every_admin_change(
    client, db_session, make_member, company_b, no_temporary_password
):
    """Team 06 · case 21."""
    caller, _ = await make_member(company_b, role="admin")
    other, other_link = await make_member(company_b, role="admin", pending=True)
    cook, cook_link = await make_member(company_b, role="cook")
    headers = bearer(caller, company_b, "admin")
    before = [await snapshot(db_session, user.id) for user in (other, cook)]
    members = await company_users(db_session, company_b)

    responses = [
        await call(client, headers, param.values[0], other_link.id, param.values[1], param.values[2])
        for param in ACTIONS
    ]
    responses.append(await call(client, headers, "PATCH", cook_link.id, "/role", {"role": "admin"}))
    responses.append(
        await client.post(
            BASE,
            headers=headers,
            json={"email": "novo.admin@exemplo.com", "name": "Novo Admin", "phone": None, "role": "admin"},
        )
    )

    for response in responses:
        assert_refused(response, "OWNER_ONLY_ACTION", OWNER_ONLY_ACTION)
    assert [await snapshot(db_session, user.id) for user in (other, cook)] == before
    assert await company_users(db_session, company_b) == members


# --- creation ------------------------------------------------------------------------------------


def new_member(email: str, role: str) -> dict:
    return {"email": email, "name": "Pessoa Nova", "phone": None, "role": role}


async def test_admin_cannot_create_an_admin(
    client, db_session, as_admin_b, make_member, company_a, company_b, no_temporary_password
):
    """Team 06 · case 33: the answer says nothing about the e-mail."""
    await make_member(company_a, email="da.equipe@exemplo.com")
    await make_member(company_b, email="de.fora@exemplo.com")
    users = await db_session.scalar(select(func.count()).select_from(User))

    responses = [
        await client.post(BASE, headers=as_admin_b, json=new_member(email, "admin"))
        for email in ("livre@exemplo.com", "da.equipe@exemplo.com", "de.fora@exemplo.com")
    ]

    for response in responses:
        assert_refused(response, "OWNER_ONLY_ACTION", OWNER_ONLY_ACTION)
    assert len({response.text for response in responses}) == 1
    assert await db_session.scalar(select(func.count()).select_from(User)) == users


async def test_owner_creates_and_promotes_admins(client, db_session, as_admin, make_target):
    """Team 06 · case 34."""
    _, cook = await make_target(role="cook")

    created = await client.post(BASE, headers=as_admin, json=new_member("outro.admin@exemplo.com", "admin"))
    promoted = await call(client, as_admin, "PATCH", cook.id, "/role", {"role": "admin"})

    assert (created.status_code, promoted.status_code) == (201, 200)
    assert created.json()["data"]["member"]["role"] == "admin"
    assert created.json()["data"]["member"]["is_owner"] is False
    assert promoted.json()["data"]["is_owner"] is False
    stored = await db_session.scalars(
        select(CompanyMember.is_owner).where(
            CompanyMember.id.in_([created.json()["data"]["member"]["id"], cook.id])
        )
    )
    assert list(stored) == [False, False]


@pytest.mark.parametrize("role", ["cook", "stockist"])
async def test_admin_creates_cooks_and_stockists(client, as_admin_b, role):
    """Team 06 · case 35."""
    response = await client.post(BASE, headers=as_admin_b, json=new_member(f"{role}@exemplo.com", role))

    assert response.status_code == 201


# --- logs ----------------------------------------------------------------------------------------

_STANDARD_ATTRIBUTES = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


def extras(record: logging.LogRecord) -> dict:
    return {key: value for key, value in vars(record).items() if key not in _STANDARD_ATTRIBUTES}


async def test_refusals_are_logged_with_ids_only(
    client, admin_a, admin_b, as_admin_b, company_a, make_member, team_logs
):
    """Team 06 · case 32."""
    _, other = await make_member(company_a, role="admin")
    ids = {"company_id": str(company_a.id), "actor_id": str(admin_b[0].id)}

    await call(client, as_admin_b, "POST", admin_a[1].id, "/temporary-password")
    await call(client, as_admin_b, "PATCH", other.id, "/role", {"role": "cook"})
    await client.post(BASE, headers=as_admin_b, json=new_member("segredo@exemplo.com", "admin"))

    refusals = [r for r in team_logs.records if r.getMessage() == "team_member_change_refused"]
    assert [r.levelno for r in refusals] == [logging.WARNING] * 3
    assert [extras(r) for r in refusals] == [
        {**ids, "member_id": str(admin_a[1].id), "error": "OWNER_PROTECTED"},
        {**ids, "member_id": str(other.id), "error": "OWNER_ONLY_ACTION"},
        {**ids, "error": "OWNER_ONLY_ACTION"},
    ]
