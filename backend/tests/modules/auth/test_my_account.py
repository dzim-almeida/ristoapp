"""Auth 20: the logged user reads and edits the own profile (GET/PATCH /auth/me)."""

import logging
from datetime import UTC, datetime

import pytest

from src.modules.auth.database.model import Company
from tests.modules.team.conftest import bearer, create_company, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/me"
PAST = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture
def auth_logs(caplog):
    # The auth loggers do not propagate to the root handler used by caplog
    caplog.set_level(logging.INFO)
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        auth_logger.removeHandler(caplog.handler)


async def account(session, role: str = "admin", **member):
    company = await create_company(session, "La Piazza")
    user, link = await create_member(
        session, company, name="Carlos André Silveira", role=role, phone="11987654321", **member
    )
    return company, user, link


def error_code(response) -> str:
    return response.json()["error"]["code"]


async def test_get_returns_profile_link_company_and_terms(client, db_session):
    """Auth 20 · case 1."""
    company, user, link = await account(db_session)
    user.terms_version, user.terms_accepted_at = "2026-09", PAST
    await db_session.flush()

    response = await client.get(URL, headers=bearer(user, company, "admin"))

    assert response.status_code == 200
    assert response.json()["data"] == {
        "id": str(user.id),
        "name": "Carlos André Silveira",
        "email": user.email,
        "phone": "11987654321",
        "role": "admin",
        "joined_at": link.joined_at.isoformat().replace("+00:00", "Z"),
        "company": {"id": str(company.id), "display_name": "La Piazza"},
        "terms": {"version": "2026-09", "accepted_at": "2026-01-01T00:00:00Z"},
    }
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_get_works_for_every_role(client, db_session, role):
    """Auth 20 · case 2."""
    company, user, _ = await account(db_session, role=role)

    response = await client.get(URL, headers=bearer(user, company, role))

    assert response.status_code == 200
    assert response.json()["data"]["role"] == role


async def test_company_without_trade_name_shows_corporate_name(client, db_session):
    """Auth 20 · case 3."""
    company, user, _ = await account(db_session)
    company.trade_name = None
    await db_session.flush()

    response = await client.get(URL, headers=bearer(user, company, "admin"))

    assert response.json()["data"]["company"]["display_name"] == "La Piazza Ltda."


async def test_user_without_terms_acceptance_gets_nulls(client, db_session):
    """Auth 20 · case 4."""
    company, user, _ = await account(db_session)

    response = await client.get(URL, headers=bearer(user, company, "admin"))

    assert response.json()["data"]["terms"] == {"version": None, "accepted_at": None}


async def test_get_without_token_is_401(client):
    """Auth 20 · case 5."""
    response = await client.get(URL)

    assert response.status_code == 401
    assert error_code(response) == "ACCESS_TOKEN_INVALID"


async def test_get_with_deactivated_membership_is_401(client, db_session):
    """Auth 20 · case 6."""
    company, user, link = await account(db_session)
    headers = bearer(user, company, "admin")
    link.is_active = False
    await db_session.flush()

    response = await client.get(URL, headers=headers)

    assert response.status_code == 401
    assert error_code(response) == "ACCESS_TOKEN_INVALID"


async def test_get_with_inactive_company_is_401(client, db_session):
    """Auth 20 · case 7."""
    company, user, _ = await account(db_session)
    company.is_active = False
    await db_session.flush()

    response = await client.get(URL, headers=bearer(user, company, "admin"))

    assert response.status_code == 401
    assert error_code(response) == "ACCESS_TOKEN_INVALID"


async def test_patch_changes_name_and_phone(client, db_session):
    """Auth 20 · case 8."""
    company, user, _ = await account(db_session, role="cook")

    response = await client.patch(
        URL,
        json={"name": "Carla Souza", "phone": "(21) 99876-5432"},
        headers=bearer(user, company, "cook"),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["name"], data["phone"]) == ("Carla Souza", "21998765432")
    await db_session.refresh(user)
    assert (user.name, user.phone) == ("Carla Souza", "21998765432")


@pytest.mark.parametrize("phone", [None, "", "   "])
async def test_patch_with_empty_phone_clears_it(client, db_session, phone):
    """Auth 20 · case 9."""
    company, user, _ = await account(db_session)

    response = await client.patch(
        URL, json={"name": user.name, "phone": phone}, headers=bearer(user, company, "admin")
    )

    assert response.status_code == 200
    assert response.json()["data"]["phone"] is None


async def test_patch_with_short_name_is_422(client, db_session):
    """Auth 20 · case 10."""
    company, user, _ = await account(db_session)

    response = await client.patch(
        URL, json={"name": "Jo", "phone": None}, headers=bearer(user, company, "admin")
    )

    assert response.status_code == 422
    assert "name" in [detail["field"] for detail in response.json()["error"]["details"]]


async def test_patch_with_invalid_phone_is_422(client, db_session):
    """Auth 20 · case 11."""
    company, user, _ = await account(db_session)

    response = await client.patch(
        URL, json={"name": user.name, "phone": "98765-4321"}, headers=bearer(user, company, "admin")
    )

    assert response.status_code == 422
    assert {"field": "phone", "message": "Telefone inválido. Informe DDD e número."} in (
        response.json()["error"]["details"]
    )


async def test_patch_without_phone_key_is_422(client, db_session):
    """Auth 20 · case 12."""
    company, user, _ = await account(db_session)

    response = await client.patch(URL, json={"name": user.name}, headers=bearer(user, company, "admin"))

    assert response.status_code == 422


@pytest.mark.parametrize("extra", [{"email": "outro@ristoapp.com.br"}, {"role": "admin"}])
async def test_patch_with_unknown_field_is_422_and_changes_nothing(client, db_session, extra):
    """Auth 20 · case 13."""
    company, user, _ = await account(db_session, role="cook")
    email = user.email

    response = await client.patch(
        URL,
        json={"name": "Outro Nome", "phone": None, **extra},
        headers=bearer(user, company, "cook"),
    )

    assert response.status_code == 422
    await db_session.refresh(user)
    assert (user.name, user.email) == ("Carlos André Silveira", email)


async def test_patch_without_changes_does_not_write_nor_log(client, db_session, auth_logs):
    """Auth 20 · case 14."""
    company, user, _ = await account(db_session)
    user.updated_at = PAST
    await db_session.flush()

    response = await client.patch(
        URL, json={"name": user.name, "phone": "(11) 98765-4321"}, headers=bearer(user, company, "admin")
    )

    assert response.status_code == 200
    await db_session.refresh(user)
    assert user.updated_at == PAST
    assert "profile_updated" not in [record.getMessage() for record in auth_logs.records]


async def test_patch_only_touches_the_caller_and_logs_ids_only(client, db_session, auth_logs):
    """Auth 20 · case 15."""
    company, user, _ = await account(db_session)
    other_company = Company(corporate_name="Outro Restaurante Ltda.", trade_name="Outro")
    db_session.add(other_company)
    await db_session.flush()
    other, _ = await create_member(
        db_session, other_company, name="Outra Pessoa", role="admin", phone="11912345678"
    )

    response = await client.patch(
        URL, json={"name": "Carlos Novo", "phone": None}, headers=bearer(user, company, "admin")
    )

    assert response.status_code == 200
    await db_session.refresh(other)
    assert (other.name, other.phone) == ("Outra Pessoa", "11912345678")
    [record] = [r for r in auth_logs.records if r.getMessage() == "profile_updated"]
    assert record.user_id == str(user.id)
    logged = " ".join(str(value) for value in vars(record).values())
    assert "Carlos Novo" not in logged
    assert "11987654321" not in logged
