import pytest
from httpx import ASGITransport, AsyncClient

from src.core.config import get_settings

ALLOWED_ORIGIN = "http://localhost:5173"


@pytest.mark.anyio
async def test_health_returns_200_when_database_is_available(client):
    """Spec 01 · case 13."""
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.anyio
async def test_preflight_from_allowed_origin_returns_cors_headers(client):
    """Spec 01 · case 14."""
    response = await client.options(
        "/health",
        headers={"Origin": ALLOWED_ORIGIN, "Access-Control-Request-Method": "POST"},
    )

    assert response.headers.get("access-control-allow-origin") == ALLOWED_ORIGIN
    assert response.headers.get("access-control-allow-credentials") == "true"


@pytest.mark.anyio
async def test_preflight_from_unknown_origin_has_no_allow_origin(client):
    """Spec 01 · case 15."""
    response = await client.options(
        "/health",
        headers={"Origin": "http://evil.com", "Access-Control-Request-Method": "POST"},
    )

    assert "access-control-allow-origin" not in response.headers


@pytest.fixture
def production_app(monkeypatch):
    from src.main import create_app

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("REFRESH_COOKIE_SECURE", "true")
    monkeypatch.setenv("OPERATIONAL_PAIRING_SECRET", "pairing-secret-with-at-least-32-characters")  # CORE-02
    monkeypatch.setenv("EMAIL_BACKEND", "resend")  # CORE-03: production refuses any other backend
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key_not_real_0123456789")
    monkeypatch.setenv("EMAIL_FROM", "RistoApp <nao-responda@mail.exemplo.com.br>")
    get_settings.cache_clear()
    try:
        yield create_app()
    finally:
        get_settings.cache_clear()


@pytest.mark.anyio
@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
async def test_docs_are_disabled_in_production(production_app, path):
    """Spec 01 · case 16."""
    async with AsyncClient(transport=ASGITransport(app=production_app), base_url="http://test") as ac:
        response = await ac.get(path)

    assert response.status_code == 404


@pytest.mark.anyio
async def test_docs_are_available_outside_production(client):
    response = await client.get("/openapi.json")

    assert response.status_code == 200
