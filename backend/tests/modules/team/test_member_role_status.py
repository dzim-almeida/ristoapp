"""Team 03: role and status of a member, guards common to the five lifecycle routes."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from src.modules.auth.database.model import CompanyMember, RefreshToken
from src.modules.auth.security.tokens import decode_access_token
from tests.modules.team.conftest import bearer, create_session_token, error, issue_refresh_token

pytestmark = pytest.mark.anyio

BASE = "/api/v1/team/members"
# Inside the test transaction now() is constant: a past updated_at proves "no write"
PAST = datetime(2025, 1, 1, tzinfo=UTC)

ROUTES = [
    pytest.param("PATCH", "/role", {"role": "stockist"}, id="role"),
    pytest.param("PATCH", "/status", {"is_active": False}, id="status"),
    pytest.param("PATCH", "", {"name": "Nome Novo", "phone": None}, id="profile"),
    pytest.param("POST", "/temporary-password", None, id="temporary-password"),
    pytest.param("DELETE", "", None, id="delete"),
]


async def call(client, headers, method, member_id, suffix="", json=None):
    return await client.request(method, f"{BASE}/{member_id}{suffix}", headers=headers, json=json)


async def change_role(client, headers, member_id, role):
    return await call(client, headers, "PATCH", member_id, "/role", {"role": role})


async def change_status(client, headers, member_id, is_active):
    return await call(client, headers, "PATCH", member_id, "/status", {"is_active": is_active})


async def row(db_session, member_id) -> CompanyMember:
    db_session.expunge_all()
    return await db_session.scalar(select(CompanyMember).where(CompanyMember.id == member_id))


async def active_tokens(db_session, user_id) -> int:
    return await db_session.scalar(
        select(func.count())
        .select_from(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
    )


async def revoked_at(db_session, token: RefreshToken):
    return await db_session.scalar(select(RefreshToken.revoked_at).where(RefreshToken.id == token.id))


async def refresh(client, raw: str):
    return await client.post("/api/v1/auth/refresh", headers={"Cookie": f"refresh_token={raw}"})


# --- guards of the five routes ---------------------------------------------------------------


@pytest.mark.parametrize(("method", "suffix", "json"), ROUTES)
async def test_routes_require_an_admin(client, make_member, company_a, method, suffix, json):
    """Team 03 · case 01."""
    stockist, _ = await make_member(company_a, role="stockist")
    _, target = await make_member(company_a, pending=True)

    without_token = await call(client, {}, method, target.id, suffix, json)
    as_stockist = await call(client, bearer(stockist, company_a, "stockist"), method, target.id, suffix, json)

    assert without_token.status_code == 401
    assert as_stockist.status_code == 403
    assert error(as_stockist)["code"] == "FORBIDDEN_ROLE"


@pytest.mark.parametrize(("method", "suffix", "json"), ROUTES)
async def test_member_of_another_company_is_not_found(
    client, db_session, as_admin, make_member, company_b, method, suffix, json
):
    """Team 03 · case 02."""
    user, target = await make_member(company_b, name="Alheio", role="admin", pending=True)
    token = await create_session_token(db_session, user, company_b)

    response = await call(client, as_admin, method, target.id, suffix, json)

    assert response.status_code == 404
    assert error(response)["code"] == "MEMBER_NOT_FOUND"
    after = await row(db_session, target.id)
    assert (after.role, after.is_active) == ("admin", True)
    assert await revoked_at(db_session, token) is None


@pytest.mark.parametrize(("method", "suffix", "json"), ROUTES)
async def test_unknown_member_is_not_found(client, as_admin, method, suffix, json):
    """Team 03 · case 03."""
    response = await call(client, as_admin, method, uuid.uuid4(), suffix, json)

    assert response.status_code == 404
    assert error(response)["code"] == "MEMBER_NOT_FOUND"


@pytest.mark.parametrize(("method", "suffix", "json"), ROUTES)
async def test_malformed_member_id_is_a_validation_error(client, as_admin, method, suffix, json):
    """Team 03 · case 04."""
    response = await call(client, as_admin, method, "abc", suffix, json)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


# --- role ------------------------------------------------------------------------------------


async def test_change_role(client, as_admin, make_member, company_a):
    """Team 03 · case 05."""
    _, target = await make_member(company_a, role="cook")

    response = await change_role(client, as_admin, target.id, "stockist")

    assert response.status_code == 200
    assert response.json()["data"]["role"] == "stockist"
    assert response.json()["data"]["id"] == str(target.id)


async def test_change_role_keeps_sessions_and_applies_on_refresh(
    client, db_session, as_admin, make_member, company_a
):
    """Team 03 · cases 06 and 07."""
    user, target = await make_member(company_a, role="cook")
    raw = await issue_refresh_token(db_session, user, company_a)

    await change_role(client, as_admin, target.id, "stockist")

    assert await active_tokens(db_session, user.id) == 1
    refreshed = await refresh(client, raw)
    assert refreshed.status_code == 200
    assert decode_access_token(refreshed.json()["data"]["access_token"]).role.value == "stockist"


async def test_same_role_writes_nothing(client, db_session, as_admin, make_member, company_a):
    """Team 03 · case 08."""
    _, target = await make_member(company_a, role="cook")
    target.updated_at = PAST
    await db_session.flush()

    response = await change_role(client, as_admin, target.id, "cook")

    assert response.status_code == 200
    assert (await row(db_session, target.id)).updated_at == PAST


async def test_admin_cannot_change_own_role(client, as_admin, admin_a):
    """Team 03 · case 09."""
    response = await change_role(client, as_admin, admin_a[1].id, "cook")

    assert response.status_code == 403
    assert error(response)["code"] == "CANNOT_MODIFY_SELF"


async def test_demote_another_admin(client, as_admin, make_member, company_a):
    """Team 03 · case 10."""
    _, admin_b = await make_member(company_a, role="admin")

    response = await change_role(client, as_admin, admin_b.id, "stockist")

    assert response.status_code == 200
    assert response.json()["data"]["role"] == "stockist"


async def test_demoting_the_only_active_admin_is_refused(
    client, db_session, as_admin, admin_a, make_member, company_a
):
    """Team 03 · case 11: A's token is still an admin token, but A was demoted in the database."""
    admin_a[1].role = "cook"
    await db_session.flush()
    _, admin_b = await make_member(company_a, role="admin")

    response = await change_role(client, as_admin, admin_b.id, "stockist")

    assert response.status_code == 409
    assert error(response)["code"] == "LAST_ADMIN_CANNOT_BE_REMOVED"
    assert (await row(db_session, admin_b.id)).role == "admin"


async def test_demote_an_inactive_admin(client, as_admin, make_member, company_a):
    """Team 03 · case 12."""
    _, inactive = await make_member(company_a, role="admin", is_active=False)

    response = await change_role(client, as_admin, inactive.id, "cook")

    assert response.status_code == 200


async def test_promote_to_admin(client, as_admin, make_member, company_a):
    """Team 03 · case 13."""
    _, target = await make_member(company_a, role="stockist")

    response = await change_role(client, as_admin, target.id, "admin")

    assert response.status_code == 200
    assert response.json()["data"]["role"] == "admin"


# --- status ----------------------------------------------------------------------------------


async def test_deactivate_revokes_sessions_in_this_company(
    client, db_session, as_admin, make_member, company_a
):
    """Team 03 · cases 14 and 15."""
    user, target = await make_member(company_a, role="stockist")
    raw = await issue_refresh_token(db_session, user, company_a)
    await create_session_token(db_session, user, company_a)

    response = await change_status(client, as_admin, target.id, False)

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "inactive"
    assert await active_tokens(db_session, user.id) == 0
    refreshed = await refresh(client, raw)
    assert refreshed.status_code == 401
    assert error(refreshed)["code"] == "SESSION_INVALID"


async def test_deactivating_an_inactive_member_writes_nothing(
    client, db_session, as_admin, make_member, company_a
):
    """Team 03 · case 16."""
    user, target = await make_member(company_a, is_active=False)
    token = await create_session_token(db_session, user, company_a)
    target.updated_at = PAST
    await db_session.flush()

    response = await change_status(client, as_admin, target.id, False)

    assert response.status_code == 200
    assert (await row(db_session, target.id)).updated_at == PAST
    assert await revoked_at(db_session, token) is None


async def test_admin_cannot_deactivate_self(client, as_admin, admin_a):
    """Team 03 · case 17."""
    response = await change_status(client, as_admin, admin_a[1].id, False)

    assert response.status_code == 403
    assert error(response)["code"] == "CANNOT_MODIFY_SELF"


async def test_deactivating_the_only_active_admin_is_refused(
    client, db_session, as_admin, admin_a, make_member, company_a
):
    """Team 03 · case 18: A was already deactivated in the database."""
    admin_a[1].is_active = False
    await db_session.flush()
    _, admin_b = await make_member(company_a, role="admin")

    response = await change_status(client, as_admin, admin_b.id, False)

    assert response.status_code == 409
    assert error(response)["code"] == "LAST_ADMIN_CANNOT_BE_REMOVED"
    assert (await row(db_session, admin_b.id)).is_active is True


async def test_reactivate_creates_no_session(client, db_session, as_admin, make_member, company_a):
    """Team 03 · case 19."""
    user, target = await make_member(company_a, is_active=False)

    response = await change_status(client, as_admin, target.id, True)

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "active"
    assert await active_tokens(db_session, user.id) == 0


async def test_reactivate_a_pending_member(client, as_admin, make_member, company_a):
    """Team 03 · case 20."""
    _, target = await make_member(company_a, is_active=False, pending=True)

    response = await change_status(client, as_admin, target.id, True)

    assert response.json()["data"]["status"] == "pending"


@pytest.mark.parametrize(
    "json",
    [{"is_active": "nao"}, {"is_active": False, "role": "admin"}],
    ids=["not-a-bool", "extra-field"],
)
async def test_invalid_status_body(client, as_admin, make_member, company_a, json):
    """Team 03 · case 21."""
    _, target = await make_member(company_a)

    response = await call(client, as_admin, "PATCH", target.id, "/status", json)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
