from datetime import UTC, datetime, timedelta

import pytest
from pwdlib import PasswordHash
from sqlalchemy import select, text

from src.modules.auth import service
from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.tokens import decode_access_token, hash_refresh_token

pytestmark = pytest.mark.anyio

URL = "/api/v1/auth/login"
EMAIL = "operador@ristoapp.com"
PASSWORD = "SenhaSegura123!"
OLD = datetime(2025, 1, 1, tzinfo=UTC)
NEW = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def password_hash() -> str:
    # Argon2 is slow: hash once for the whole module
    return PasswordHash.recommended().hash(PASSWORD)


@pytest.fixture
def make_user(db_session, password_hash):
    async def factory(**overrides) -> User:
        values = {"name": "Carlos Almeida", "email": EMAIL, "password_hash": password_hash}
        user = User(**{**values, **overrides})
        db_session.add(user)
        await db_session.flush()
        return user

    return factory


@pytest.fixture
def make_company(db_session):
    async def factory(trade_name: str = "RistoApp Matriz", **overrides) -> Company:
        company = Company(trade_name=trade_name, **overrides)
        db_session.add(company)
        await db_session.flush()
        return company

    return factory


@pytest.fixture
def link(db_session):
    async def factory(user, company, role="admin", **overrides) -> CompanyMember:
        member = CompanyMember(user_id=user.id, company_id=company.id, role=role, **overrides)
        db_session.add(member)
        await db_session.flush()
        return member

    return factory


@pytest.fixture
async def multi_company(db_session) -> None:
    """Lift the one-company rule inside this test's transaction (rolled back at the end).

    ADR-001 allows one membership per user, but the login still picks the oldest
    active one: the code path the multi-company model will reuse (ADR-001 §4.3).
    """
    await db_session.execute(
        text("ALTER TABLE company_members DROP CONSTRAINT uq_company_members_user_id")
    )


@pytest.fixture
async def account(make_user, make_company, link) -> tuple[User, Company]:
    """Active user with one active admin link, the common login scenario."""
    user, company = await make_user(), await make_company()
    await link(user, company)
    return user, company


async def login(client, headers: dict | None = None, **overrides):
    body = {"email": EMAIL, "password": PASSWORD, **overrides}
    body = {k: v for k, v in body.items() if v is not ...}
    return await client.post(URL, json=body, headers=headers or {})


def cookie_attributes(response) -> dict[str, str]:
    parts = [p.strip() for p in response.headers["set-cookie"].split(";")[1:]]
    return {p.split("=", 1)[0].lower(): (p.split("=", 1)[1] if "=" in p else "") for p in parts}


def error(response) -> dict:
    return response.json()["error"]


async def tokens_of(db_session, user) -> list[RefreshToken]:
    result = await db_session.scalars(select(RefreshToken).where(RefreshToken.user_id == user.id))
    return list(result)


# --- success -------------------------------------------------------------------


async def test_login_returns_auth_response_and_cookie(client, account):
    """Spec 05 · case 01."""
    user, company = account

    response = await login(client)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["user"] == {"id": str(user.id), "name": "Carlos Almeida", "email": EMAIL}
    assert data["company"] == {"id": str(company.id), "trade_name": "RistoApp Matriz", "role": "admin"}
    assert response.headers["set-cookie"].startswith("refresh_token=")


async def test_remember_me_sets_persistent_cookie_and_token(client, db_session, account):
    """Spec 05 · case 02."""
    user, _ = account

    response = await login(client, remember_me=True)

    assert abs(int(cookie_attributes(response)["max-age"]) - 30 * 24 * 3600) <= 5
    [token] = await tokens_of(db_session, user)
    assert token.is_persistent is True


async def test_without_remember_me_cookie_is_session_only(client, db_session, account):
    """Spec 05 · case 03."""
    user, _ = account

    response = await login(client)

    assert "max-age" not in cookie_attributes(response)
    [token] = await tokens_of(db_session, user)
    assert token.is_persistent is False


async def test_login_normalizes_email(client, account):
    """Spec 05 · case 04."""
    response = await login(client, email=" OPERADOR@RistoApp.com ")

    assert response.status_code == 200


# --- credentials -----------------------------------------------------------------


async def test_wrong_password_returns_invalid_credentials(client, account):
    """Spec 05 · case 05."""
    response = await login(client, password="senha-errada")

    assert response.status_code == 401
    assert error(response)["code"] == "INVALID_CREDENTIALS"
    assert error(response)["field"] is None


async def test_unknown_email_gets_the_same_response_as_wrong_password(client, account):
    """Spec 05 · case 06."""
    wrong_password = await login(client, password="senha-errada")

    unknown_email = await login(client, email="ninguem@ristoapp.com")

    assert unknown_email.status_code == wrong_password.status_code == 401
    assert unknown_email.json() == wrong_password.json()


async def test_unknown_email_runs_the_dummy_verification(client, monkeypatch):
    """Spec 05 · case 07."""
    calls = []

    async def spy(password: str) -> None:
        calls.append(password)

    monkeypatch.setattr(service, "verify_dummy_password", spy)

    await login(client, email="ninguem@ristoapp.com")

    assert calls == [PASSWORD]


async def test_disabled_account_with_right_password_is_forbidden(client, make_user, make_company, link):
    """Spec 05 · case 08."""
    user = await make_user(is_active=False)
    await link(user, await make_company())

    response = await login(client)

    assert response.status_code == 403
    assert error(response)["code"] == "ACCOUNT_DISABLED"


async def test_disabled_account_with_wrong_password_is_not_revealed(client, make_user, make_company, link):
    """Spec 05 · case 09."""
    user = await make_user(is_active=False)
    await link(user, await make_company())

    response = await login(client, password="senha-errada")

    assert response.status_code == 401
    assert error(response)["code"] == "INVALID_CREDENTIALS"


# --- company selection ----------------------------------------------------------------


async def test_inactive_membership_has_no_active_company(client, make_user, make_company, link):
    """Spec 05 · case 10."""
    await link(await make_user(), await make_company(), is_active=False)

    response = await login(client)

    assert response.status_code == 403
    assert error(response)["code"] == "NO_ACTIVE_COMPANY"


async def test_inactive_company_has_no_active_company(client, make_user, make_company, link):
    """Spec 05 · case 11."""
    await link(await make_user(), await make_company(is_active=False))

    response = await login(client)

    assert error(response)["code"] == "NO_ACTIVE_COMPANY"


async def test_user_without_membership_has_no_active_company(client, make_user):
    """Spec 05 · case 12."""
    await make_user()

    response = await login(client)

    assert response.status_code == 403
    assert error(response)["code"] == "NO_ACTIVE_COMPANY"


async def test_login_picks_the_oldest_active_membership(
    client, make_user, make_company, link, multi_company
):
    """Spec 05 · case 13."""
    user = await make_user()
    newer, older = await make_company("Filial Nova"), await make_company("Matriz Antiga")
    await link(user, newer, joined_at=NEW)  # inserted first on purpose
    await link(user, older, joined_at=OLD)

    response = await login(client)

    assert response.json()["data"]["company"]["id"] == str(older.id)


async def test_login_skips_inactive_older_company(
    client, make_user, make_company, link, multi_company
):
    """Spec 05 · case 14."""
    user = await make_user()
    older = await make_company("Matriz Fechada", is_active=False)
    newer = await make_company("Filial Aberta")
    await link(user, older, joined_at=OLD)
    await link(user, newer, joined_at=NEW)

    response = await login(client)

    assert response.json()["data"]["company"]["id"] == str(newer.id)


async def test_role_comes_from_the_chosen_membership(client, make_user, make_company, link):
    """Spec 05 · case 15."""
    await link(await make_user(), await make_company(), role="stockist")

    data = (await login(client)).json()["data"]

    assert data["company"]["role"] == "stockist"
    assert decode_access_token(data["access_token"]).role == "stockist"


# --- session maintenance --------------------------------------------------------------


async def test_outdated_hash_is_replaced_after_login(client, db_session, account, monkeypatch):
    """Spec 05 · case 16."""
    user, _ = account

    async def outdated(password: str, password_hash: str):
        return True, "$argon2id$new-parameters-hash"

    monkeypatch.setattr(service, "verify_password", outdated)

    await login(client)

    await db_session.refresh(user)
    assert user.password_hash == "$argon2id$new-parameters-hash"


async def test_login_revokes_the_token_of_the_previous_cookie(client, db_session, account):
    """Spec 05 · case 17."""
    first = await login(client)
    previous_raw = first.cookies["refresh_token"]

    await login(client, headers={"Cookie": f"refresh_token={previous_raw}"})

    previous = await db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(previous_raw))
    )
    await db_session.refresh(previous)
    assert previous.revoked_at is not None


async def test_login_deletes_expired_tokens_but_keeps_revoked_valid_ones(
    client, db_session, account
):
    """Spec 05 · case 18."""
    user, company = account
    now = datetime.now(UTC)
    expired = RefreshToken(
        user_id=user.id, company_id=company.id, token_hash="expired",
        expires_at=now - timedelta(days=1),
    )
    revoked = RefreshToken(
        user_id=user.id, company_id=company.id, token_hash="revoked",
        expires_at=now + timedelta(days=1), revoked_at=now,
    )
    db_session.add_all([expired, revoked])
    await db_session.flush()

    await login(client)

    hashes = {token.token_hash for token in await tokens_of(db_session, user)}
    assert "expired" not in hashes
    assert "revoked" in hashes


async def test_login_truncates_long_user_agent(client, db_session, account):
    """Spec 05 · case 19."""
    user, _ = account

    await login(client, headers={"User-Agent": "x" * 400})

    [token] = await tokens_of(db_session, user)
    assert token.device_info == "x" * 255


# --- validation and headers -----------------------------------------------------------


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"password": "x" * 129}, id="case-20-password-too-long"),
        pytest.param({"role": "admin"}, id="case-21-extra-field"),
        pytest.param({"password": ...}, id="missing-password"),
    ],
)
async def test_login_rejects_invalid_payload(client, overrides):
    """Spec 05 · cases 20, 21."""
    response = await login(client, **overrides)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_login_errors_never_set_a_cookie(client, make_user):
    """Spec 05 · case 22."""
    await make_user()  # no membership: the right password gets a 403

    wrong_password = await login(client, password="senha-errada")
    no_company = await login(client)

    assert (wrong_password.status_code, no_company.status_code) == (401, 403)
    for response in (wrong_password, no_company):
        assert "set-cookie" not in response.headers


async def test_login_responses_are_never_cached(client, account):
    """Spec 05 · case 23."""
    responses = [
        await login(client),
        await login(client, password="senha-errada"),
        await login(client, password="x" * 129),
    ]

    assert [r.status_code for r in responses] == [200, 401, 422]
    for response in responses:
        assert response.headers.get("cache-control") == "no-store"
