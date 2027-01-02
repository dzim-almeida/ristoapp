"""CORE-02: tenant read contract, operational settings and the client IP behind the proxy."""

import uuid
from dataclasses import dataclass
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from src.core.config import Settings, get_settings
from src.core.context import TenantContext
from src.modules.auth.public import CompanyRole, SecurityContext

VALID = {
    "ENVIRONMENT": "development",
    "DATABASE_URL": "postgresql+psycopg://user:pass@localhost:5432/ristoapp",
    "SECRET_KEY": "a-secret-key-with-at-least-32-characters!!",
    "CORS_ORIGINS": "http://localhost:5173",
    "REFRESH_COOKIE_SECURE": True,
    "REFRESH_COOKIE_SAMESITE": "none",
    "REFRESH_COOKIE_DOMAIN": "api.ristoapp.com.br",
}
SECRET = "pairing-secret-with-at-least-32-characters"
BACKEND = Path(__file__).resolve().parents[2]


def build(**overrides) -> Settings:
    return Settings(_env_file=None, **{**VALID, **overrides})


@pytest.fixture(autouse=True)
def clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _company_of(ctx: TenantContext) -> uuid.UUID:
    return ctx.company_id


def test_security_context_is_a_tenant_context():
    """CORE-02 · case 1."""
    ctx = SecurityContext(user_id=uuid.uuid4(), company_id=uuid.uuid4(), role=CompanyRole.COOK, name="Ana")

    assert isinstance(ctx, TenantContext)
    assert _company_of(ctx) == ctx.company_id
    assert ctx.role == "cook"


def test_dataclass_with_company_and_role_is_a_tenant_context():
    """CORE-02 · case 2."""

    @dataclass(frozen=True)
    class DeviceContext:
        company_id: uuid.UUID
        role: str

    ctx = DeviceContext(company_id=uuid.uuid4(), role="cook")

    assert isinstance(ctx, TenantContext)
    assert not isinstance(object(), TenantContext)


def test_settings_requires_pairing_secret_in_production():
    """CORE-02 · case 3."""
    with pytest.raises(ValidationError, match="OPERATIONAL_PAIRING_SECRET"):
        build(ENVIRONMENT="production")

    assert build(
        ENVIRONMENT="production",
        OPERATIONAL_PAIRING_SECRET=SECRET,
        EMAIL_BACKEND="resend",  # CORE-03: production refuses any other backend
        RESEND_API_KEY="re_test_key_not_real_0123456789",
        EMAIL_FROM="RistoApp <nao-responda@mail.exemplo.com.br>",
        APP_BASE_URL="https://app.exemplo.com.br",  # CORE-06
    ).operational_pairing_secret


@pytest.mark.parametrize("environment", ["development", "test"])
def test_settings_accepts_missing_pairing_secret_outside_production(environment):
    """CORE-02 · case 3 (development and test keep a local fallback)."""
    settings = build(ENVIRONMENT=environment)

    assert len(settings.operational_pairing_secret) >= 32


def test_settings_rejects_short_pairing_secret():
    """CORE-02 · case 4."""
    with pytest.raises(ValidationError, match="OPERATIONAL_PAIRING_SECRET"):
        build(OPERATIONAL_PAIRING_SECRET="too-short")


def test_pairing_secret_never_shows_in_repr():
    """CORE-02 §6: the secret never appears in logs nor in repr."""
    settings = build(OPERATIONAL_PAIRING_SECRET=SECRET)

    assert SECRET not in repr(settings)
    assert SECRET not in str(settings.model_dump())


def test_operational_cookie_params_inherit_refresh_attributes():
    """CORE-02 · case 5."""
    settings = build()
    params = settings.operational_cookie_params
    refresh = settings.refresh_cookie_params

    assert params["key"] == "ristoapp_device"
    assert params["path"] == "/api/v1/operational"
    assert params["httponly"] is True
    for name in ("secure", "samesite", "domain"):
        assert params[name] == refresh[name]


async def test_client_ip_comes_from_the_forwarded_header_behind_the_proxy():
    """CORE-02 §9: with --forwarded-allow-ips='*', request.client.host is the client's IP."""

    async def whoami(request: Request) -> PlainTextResponse:
        return PlainTextResponse(request.client.host)

    app = ProxyHeadersMiddleware(Starlette(routes=[Route("/", whoami)]), trusted_hosts="*")
    async with AsyncClient(transport=ASGITransport(app=app, client=("10.0.0.7", 1234)), base_url="http://test") as ac:
        response = await ac.get("/", headers={"X-Forwarded-For": "203.0.113.9"})

    assert response.text == "203.0.113.9"


def test_server_commands_trust_the_proxy_headers():
    """CORE-02 §3: Render (Dockerfile) and the local compose run with the proxy headers."""
    dockerfile = (BACKEND / "Dockerfile").read_text(encoding="utf-8")
    compose = (BACKEND.parent / "docker-compose.yml").read_text(encoding="utf-8")

    for command in (dockerfile, compose):
        assert "--proxy-headers" in command
        assert "--forwarded-allow-ips" in command


pytestmark = pytest.mark.anyio
