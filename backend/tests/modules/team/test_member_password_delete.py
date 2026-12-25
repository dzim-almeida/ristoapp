"""Team 03: new temporary password and deletion of a pending member."""

import re
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from src.modules.auth.constants import TERMS_VERSION
from src.modules.auth.database.model import CompanyMember, RefreshToken, User
from src.modules.auth.security.password import hash_password
from tests.modules.team.conftest import create_session_token, error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/team/members"
LOGIN = "/api/v1/auth/login"
OLD_PASSWORD = "SenhaAntiga123!"
FORMAT = re.compile(r"^[A-HJKMNP-Z2-9]{4}(-[A-HJKMNP-Z2-9]{4}){2}$")


async def reset(client, headers, member_id):
    return await client.post(f"{BASE}/{member_id}/temporary-password", headers=headers)


async def remove(client, headers, member_id):
    return await client.delete(f"{BASE}/{member_id}", headers=headers)


async def count(db_session, model, column, value) -> int:
    db_session.expunge_all()
    return await db_session.scalar(select(func.count()).select_from(model).where(column == value))


@pytest.fixture
async def verified(db_session, make_member, company_a):
    """Member who already did the first access, with a known password and two sessions."""
    user, member = await make_member(
        company_a, name="Marcos Silva", password_hash=await hash_password(OLD_PASSWORD), phone="11987654321"
    )
    for _ in range(2):
        await create_session_token(db_session, user, company_a)
    return user, member


# --- new temporary password ------------------------------------------------------------------


async def test_new_password_for_a_verified_member(client, db_session, as_admin, verified):
    """Team 03 · case 29."""
    user, member = verified

    response = await reset(client, as_admin, member.id)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["member"]["status"] == "pending"
    assert FORMAT.match(data["temporary_password"])
    active = await db_session.scalar(
        select(func.count()).select_from(RefreshToken).where(
            RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)
        )
    )
    assert active == 0


async def test_old_password_stops_and_new_one_starts_the_step(client, as_admin, verified):
    """Team 03 · cases 30 and 31."""
    user, member = verified
    password = (await reset(client, as_admin, member.id)).json()["data"]["temporary_password"]

    with_old = await client.post(LOGIN, json={"email": user.email, "password": OLD_PASSWORD})
    with_new = await client.post(LOGIN, json={"email": user.email, "password": password})

    assert with_old.status_code == 401
    assert error(with_old)["code"] == "INVALID_CREDENTIALS"
    assert with_new.status_code == 200
    assert with_new.json()["data"]["next_step"] == "change_password"


async def test_new_password_for_a_pending_member(client, db_session, as_admin, make_member, company_a):
    """Team 03 · case 32."""
    user, member = await make_member(company_a, pending=True, password_hash=await hash_password(OLD_PASSWORD))
    db_session.expunge_all()
    before = await db_session.scalar(select(User.temporary_password_expires_at).where(User.id == user.id))

    response = await reset(client, as_admin, member.id)

    assert response.status_code == 200
    login = await client.post(LOGIN, json={"email": user.email, "password": OLD_PASSWORD})
    assert login.status_code == 401
    after = await db_session.scalar(select(User.temporary_password_expires_at).where(User.id == user.id))
    assert after > before


async def test_new_password_for_an_inactive_member(client, as_admin, make_member, company_a):
    """Team 03 · case 33."""
    _, member = await make_member(company_a, is_active=False)

    response = await reset(client, as_admin, member.id)

    assert response.status_code == 200
    assert response.json()["data"]["member"]["status"] == "inactive"


async def test_admin_cannot_reset_own_password(client, as_admin, admin_a):
    """Team 03 · case 34."""
    response = await reset(client, as_admin, admin_a[1].id)

    assert response.status_code == 403
    assert error(response)["code"] == "CANNOT_MODIFY_SELF"


async def test_reset_records_who_issued_it(client, db_session, as_admin, admin_a, verified):
    """Team 03 · case 35."""
    user, member = verified

    await reset(client, as_admin, member.id)

    db_session.expunge_all()
    issued_by = await db_session.scalar(select(User.temporary_password_issued_by).where(User.id == user.id))
    assert issued_by == admin_a[0].id


# --- deletion --------------------------------------------------------------------------------


async def test_delete_a_pending_member(client, db_session, as_admin, make_member, company_a):
    """Team 03 · case 36."""
    user, member = await make_member(company_a, pending=True, role="stockist")
    await create_session_token(db_session, user, company_a)

    response = await remove(client, as_admin, member.id)

    assert response.status_code == 204
    assert response.content == b""
    assert await count(db_session, User, User.id, user.id) == 0
    assert await count(db_session, CompanyMember, CompanyMember.user_id, user.id) == 0
    assert await count(db_session, RefreshToken, RefreshToken.user_id, user.id) == 0
    listed = await client.get(BASE, headers=as_admin)
    summary = await client.get(f"{BASE}/summary", headers=as_admin)
    assert str(member.id) not in [m["id"] for m in listed.json()["data"]]
    assert summary.json()["data"]["stockist"] == 0


async def test_verified_member_cannot_be_deleted(client, db_session, as_admin, verified):
    """Team 03 · case 37."""
    user, member = verified

    response = await remove(client, as_admin, member.id)

    assert response.status_code == 409
    assert error(response)["code"] == "MEMBER_ALREADY_VERIFIED"
    assert await count(db_session, User, User.id, user.id) == 1


async def test_delete_an_inactive_pending_member(client, as_admin, make_member, company_a):
    """Team 03 · case 38."""
    _, member = await make_member(company_a, pending=True, is_active=False)

    assert (await remove(client, as_admin, member.id)).status_code == 204


async def test_delete_a_pending_admin(client, as_admin, make_member, company_a):
    """Team 03 · case 39."""
    _, member = await make_member(company_a, pending=True, role="admin")

    assert (await remove(client, as_admin, member.id)).status_code == 204


async def test_admin_cannot_delete_self(client, db_session, as_admin, admin_a):
    """Team 03 · case 01 rule applied to deletion (decision 11)."""
    user = admin_a[0]
    user.must_change_password = True
    user.temporary_password_expires_at = user.created_at
    user.temporary_password_issued_at = user.created_at
    await db_session.flush()

    response = await remove(client, as_admin, admin_a[1].id)

    assert response.status_code == 403
    assert error(response)["code"] == "CANNOT_MODIFY_SELF"


async def test_deleted_email_is_available_again(client, as_admin, make_member, company_a):
    """Team 03 · case 40."""
    user, member = await make_member(company_a, pending=True)
    await remove(client, as_admin, member.id)

    response = await client.post(f"{BASE}/check-email", headers=as_admin, json={"email": user.email})

    assert response.json()["data"] == {"status": "available"}


async def test_member_with_a_reissued_password_cannot_be_deleted(client, db_session, as_admin, verified):
    """A new temporary password makes the member pending again, but not deletable."""
    user, member = verified
    user.terms_accepted_at = datetime.now(UTC)
    user.terms_version = TERMS_VERSION
    await db_session.flush()
    reset = await client.post(f"{BASE}/{member.id}/temporary-password", headers=as_admin)

    response = await remove(client, as_admin, member.id)

    assert reset.json()["data"]["member"]["status"] == "pending"
    assert response.status_code == 409
    assert error(response)["code"] == "MEMBER_ALREADY_VERIFIED"
    assert await count(db_session, User, User.id, user.id) == 1


# --- logs and headers ------------------------------------------------------------------------


async def test_logs_have_ids_only(client, as_admin, make_member, company_a, verified, team_logs):
    """Team 03 · case 41."""
    user, member = verified
    _, pending = await make_member(company_a, pending=True, name="Pendente Unico")

    password = (await reset(client, as_admin, member.id)).json()["data"]["temporary_password"]
    await remove(client, as_admin, pending.id)

    assert "team_member_password_reset" in team_logs.text
    assert "team_member_deleted" in team_logs.text
    for secret in (password, user.email, "Marcos Silva", "11987654321", "Pendente Unico"):
        assert secret not in team_logs.text


async def test_lifecycle_responses_are_never_cached(client, as_admin, verified):
    """Team 03 · case 42."""
    _, member = verified

    issued = await reset(client, as_admin, member.id)
    missing = await remove(client, as_admin, "00000000-0000-0000-0000-000000000000")

    assert (issued.status_code, missing.status_code) == (200, 404)
    assert issued.headers.get("cache-control") == "no-store"
    assert missing.headers.get("cache-control") == "no-store"
