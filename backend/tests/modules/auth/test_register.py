import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.auth.constants import TERMS_VERSION
from src.modules.auth.database import repository
from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.tokens import decode_access_token

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/register"
USER_AGENT = "Mozilla/5.0 (RistoApp tests)"


def payload(**overrides) -> dict:
    values = {
        "name": "Carlos André Silveira",
        "email": "carlos@seurestaurante.com",
        "phone": "(11) 98765-4321",
        "password": "uma-senha-longa",
        "corporate_name": "Bella Trattoria Comércio de Alimentos Ltda.",
        "trade_name": "Bistrô & Trattoria Bella",
        "cnpj": "12.ABC.345/01DE-35",
        "accept_terms": True,
    }
    values.update(overrides)
    return {k: v for k, v in values.items() if v is not ...}


async def register(client, headers: dict | None = None, **overrides):
    return await client.post(
        URL, json=payload(**overrides), headers={"User-Agent": USER_AGENT, **(headers or {})}
    )


async def count(session, model) -> int:
    return (await session.execute(select(func.count()).select_from(model))).scalar_one()


async def counts(session) -> tuple[int, int, int, int]:
    return (
        await count(session, User),
        await count(session, Company),
        await count(session, CompanyMember),
        await count(session, RefreshToken),
    )


def set_cookie_attributes(response) -> dict[str, str]:
    header = response.headers["set-cookie"]
    parts = [p.strip() for p in header.split(";")[1:]]
    return {p.split("=", 1)[0].lower(): (p.split("=", 1)[1] if "=" in p else "") for p in parts}


def error_code(response) -> str:
    return response.json()["error"]["code"]


# --- success -----------------------------------------------------------------


async def test_register_returns_201_with_auth_response_and_cookie(client):
    """Spec 04 · case 01."""
    response = await register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["email"] == "carlos@seurestaurante.com"
    assert data["company"] == {
        "id": data["company"]["id"],
        "trade_name": "Bistrô & Trattoria Bella",
        "role": "admin",
    }
    assert response.headers["set-cookie"].startswith("refresh_token=")


async def test_register_creates_user_company_admin_link_and_token(client, db_session):
    """Spec 04 · case 02."""
    before = await counts(db_session)

    response = await register(client)

    assert tuple(a - b for a, b in zip(await counts(db_session), before)) == (1, 1, 1, 1)
    data = response.json()["data"]
    member = await db_session.scalar(select(CompanyMember))
    assert str(member.user_id) == data["user"]["id"]
    assert str(member.company_id) == data["company"]["id"]
    assert member.role == "admin"


async def test_register_normalizes_email_phone_and_cnpj(client, db_session):
    """Spec 04 · cases 03, 04, 05."""
    await register(
        client, email=" Carlos@Restaurante.COM ", cnpj="12.abc.345/01de-35"
    )

    user = await db_session.scalar(select(User))
    company = await db_session.scalar(select(Company))
    assert user.email == "carlos@restaurante.com"
    assert user.phone == "11987654321"
    assert company.document == "12ABC34501DE35"
    assert company.corporate_name == CORPORATE_NAME  # Auth 18: now required


async def test_register_records_terms_acceptance(client, db_session):
    """Spec 04 · case 06."""
    await register(client)

    user = await db_session.scalar(select(User))
    assert user.terms_accepted_at is not None
    assert user.terms_version == TERMS_VERSION


async def test_register_sets_session_refresh_cookie(client):
    """Spec 04 · case 07."""
    response = await register(client)

    attributes = set_cookie_attributes(response)
    assert "httponly" in attributes
    assert attributes["path"] == "/api/v1/auth"
    assert "max-age" not in attributes


async def test_register_stores_non_persistent_token_with_device_info(client, db_session):
    """Spec 04 · case 08."""
    await register(client)

    token = await db_session.scalar(select(RefreshToken))
    assert token.is_persistent is False
    assert token.device_info == USER_AGENT
    assert token.revoked_at is None


async def test_register_access_token_carries_new_user_and_company(client):
    """Spec 04 · case 09."""
    data = (await register(client)).json()["data"]

    claims = decode_access_token(data["access_token"])
    assert str(claims.user_id) == data["user"]["id"]
    assert str(claims.company_id) == data["company"]["id"]
    assert claims.role == "admin"
    assert claims.name == "Carlos André Silveira"


async def test_register_truncates_long_user_agent(client, db_session):
    """Spec 04 · case 20."""
    await register(client, headers={"User-Agent": "x" * 400})

    token = await db_session.scalar(select(RefreshToken))
    assert token.device_info == "x" * 255


async def test_register_response_never_exposes_sensitive_fields(client):
    """Spec 04 · case 22."""
    response = await register(client)

    text = response.text
    for key in ("password_hash", "phone", "cnpj", "document"):
        assert f'"{key}"' not in text
    assert "11987654321" not in text


# --- duplicates ----------------------------------------------------------------


async def test_register_rejects_existing_email(client):
    """Spec 04 · case 10."""
    await register(client)

    response = await register(client, cnpj="11.222.333/0001-81")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"
    assert response.json()["error"]["field"] == "email"


async def test_register_rejects_existing_email_in_other_case(client):
    """Spec 04 · case 11."""
    await register(client)

    response = await register(client, email="CARLOS@SeuRestaurante.com", cnpj="11222333000181")

    assert response.status_code == 409
    assert error_code(response) == "EMAIL_ALREADY_REGISTERED"


async def test_register_rejects_existing_cnpj_sent_with_mask(client):
    """Spec 04 · case 12."""
    await register(client, cnpj="11222333000181")

    response = await register(client, email="outro@restaurante.com", cnpj="11.222.333/0001-81")

    assert response.status_code == 409
    assert error_code(response) == "CNPJ_ALREADY_REGISTERED"
    assert response.json()["error"]["field"] == "cnpj"


async def test_register_maps_race_on_unique_email_to_409(client, db_session, monkeypatch):
    """Spec 04 · case 13: the pre-check passes, the INSERT hits uq_users_email."""
    await register(client)
    before = await counts(db_session)

    async def email_is_free(*_):
        return False

    monkeypatch.setattr(repository, "email_exists", email_is_free)
    response = await register(client, cnpj="11.222.333/0001-81")

    assert response.status_code == 409
    assert error_code(response) == "EMAIL_ALREADY_REGISTERED"
    assert await counts(db_session) == before


async def test_register_maps_race_on_unique_cnpj_to_409(client, db_session, monkeypatch):
    await register(client)

    async def cnpj_is_free(*_):
        return False

    monkeypatch.setattr(repository, "cnpj_exists", cnpj_is_free)
    response = await register(client, email="outro@restaurante.com")

    assert response.status_code == 409
    assert error_code(response) == "CNPJ_ALREADY_REGISTERED"


async def test_register_persists_nothing_when_a_later_insert_fails(
    client, db_session, monkeypatch
):
    """Spec 04 · case 21: forced failure on the membership insert."""
    before = await counts(db_session)
    original_add_member = repository.add_member

    async def broken_add_member(session, member):
        member.role = "manager"  # violates ck_company_members_role_valid
        return await original_add_member(session, member)

    monkeypatch.setattr(repository, "add_member", broken_add_member)
    # The client fixture keeps get_db bound to db_session; this one only stops
    # re-raising the app exception so the 500 response can be inspected.
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as raw_client:
        response = await register(raw_client)

    assert response.status_code == 500
    assert error_code(response) == "INTERNAL_ERROR"
    assert "set-cookie" not in response.headers
    # The 500 handler runs outside the app middlewares (Starlette ServerErrorMiddleware)
    assert response.headers.get("cache-control") == "no-store"
    assert await counts(db_session) == before


# --- validation ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        pytest.param({"accept_terms": False}, "accept_terms", id="case-14-terms-false"),
        pytest.param({"accept_terms": ...}, "accept_terms", id="case-15-terms-missing"),
        pytest.param({"cnpj": "11.222.333/0001-82"}, "cnpj", id="case-16-cnpj-dv"),
        pytest.param({"phone": "98765-4321"}, "phone", id="case-17-phone-no-ddd"),
        pytest.param({"password": "x" * 7}, "password", id="case-18-short-password"),
        pytest.param({"role": "cook"}, "role", id="case-19-extra-field"),
    ],
)
async def test_register_rejects_invalid_payload(client, db_session, overrides, field):
    """Spec 04 · cases 14 to 19."""
    response = await register(client, **overrides)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert field in [detail["field"] for detail in error["details"]]
    assert await counts(db_session) == (0, 0, 0, 0)


async def test_register_invalid_cnpj_message_is_shown_to_the_user(client):
    """Spec 04 · case 16."""
    response = await register(client, cnpj="11.222.333/0001-82")

    assert {"field": "cnpj", "message": "CNPJ inválido."} in response.json()["error"]["details"]


# --- company profile (Auth 18) ------------------------------------------------------

CORPORATE_NAME = "Bella Trattoria Comércio de Alimentos Ltda."
ADDRESS = {
    "zip_code": "63500-000",
    "street": "Rua Floriano Peixoto",
    "number": "120",
    "complement": None,
    "district": "Centro",
    "city": "Iguatu",
    "state": "ce",
}


async def stored_company(session) -> Company:
    return (await session.execute(select(Company))).scalar_one()


async def test_register_stores_corporate_and_trade_names(client, db_session):
    """Auth 18 · case 15."""
    response = await register(client)

    assert response.status_code == 201
    company = await stored_company(db_session)
    assert (company.corporate_name, company.trade_name) == (
        CORPORATE_NAME,
        "Bistrô & Trattoria Bella",
    )
    assert company.address_city is None
    assert response.json()["data"]["company"]["trade_name"] == "Bistrô & Trattoria Bella"


@pytest.mark.parametrize("trade_name", [..., None, "", "   "])
async def test_register_without_trade_name_shows_corporate_name(client, db_session, trade_name):
    """Auth 18 · case 16."""
    response = await register(client, trade_name=trade_name)

    assert response.status_code == 201
    assert (await stored_company(db_session)).trade_name is None
    assert response.json()["data"]["company"]["trade_name"] == CORPORATE_NAME


async def test_register_requires_corporate_name(client, db_session):
    """Auth 18 · case 17."""
    response = await register(client, corporate_name=...)

    assert response.status_code == 422
    fields = [detail["field"] for detail in response.json()["error"]["details"]]
    assert "corporate_name" in fields
    assert await counts(db_session) == (0, 0, 0, 0)


async def test_register_stores_normalized_address(client, db_session):
    """Auth 18 · case 18."""
    response = await register(client, address=ADDRESS)

    assert response.status_code == 201
    company = await stored_company(db_session)
    assert (
        company.address_zip_code,
        company.address_street,
        company.address_number,
        company.address_complement,
        company.address_district,
        company.address_city,
        company.address_state,
    ) == ("63500000", "Rua Floriano Peixoto", "120", None, "Centro", "Iguatu", "CE")


@pytest.mark.parametrize(
    ("override", "field", "message"),
    [
        ({"zip_code": "123"}, "address.zip_code", "CEP inválido."),
        ({"state": "XX"}, "address.state", "UF inválida."),
    ],
)
async def test_register_rejects_invalid_address_parts(client, db_session, override, field, message):
    """Auth 18 · case 19."""
    response = await register(client, address={**ADDRESS, **override})

    assert response.status_code == 422
    assert {"field": field, "message": message} in response.json()["error"]["details"]
    assert await counts(db_session) == (0, 0, 0, 0)


async def test_register_rejects_address_without_city(client, db_session):
    """Auth 18 · case 20."""
    address = {key: value for key, value in ADDRESS.items() if key != "city"}

    response = await register(client, address=address)

    assert response.status_code == 422
    fields = [detail["field"] for detail in response.json()["error"]["details"]]
    assert "address.city" in fields
    assert await counts(db_session) == (0, 0, 0, 0)


async def test_register_rejects_unknown_address_field(client, db_session):
    """Auth 18 · case 21."""
    response = await register(client, address={**ADDRESS, "country": "BR"})

    assert response.status_code == 422
    assert await counts(db_session) == (0, 0, 0, 0)


# --- headers ------------------------------------------------------------------------


async def test_register_responses_are_never_cached(client):
    """Spec 04 · case 23."""
    success = await register(client)
    conflict = await register(client)
    invalid = await register(client, accept_terms=False)

    assert (success.status_code, conflict.status_code, invalid.status_code) == (201, 409, 422)
    for response in (success, conflict, invalid):
        assert response.headers.get("cache-control") == "no-store"
