import pytest
from pydantic import ValidationError

from src.core.config import Settings, get_settings

VALID = {
    "ENVIRONMENT": "development",
    "DATABASE_URL": "postgresql+psycopg://user:pass@localhost:5432/ristoapp",
    "SECRET_KEY": "a-secret-key-with-at-least-32-characters!!",
    "CORS_ORIGINS": "http://localhost:5173",
    "REFRESH_COOKIE_SECURE": True,
    "REFRESH_COOKIE_SAMESITE": "lax",
}


def build(**overrides) -> Settings:
    return Settings(_env_file=None, **{**VALID, **overrides})


@pytest.fixture(autouse=True)
def clear_settings_cache():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_settings_accepts_valid_values():
    """Spec 01 · case 01."""
    settings = build()

    assert settings.DATABASE_URL == VALID["DATABASE_URL"]
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15


def test_settings_rejects_non_psycopg_database_url():
    """Spec 01 · case 02."""
    with pytest.raises(ValidationError, match="psycopg"):
        build(DATABASE_URL="postgresql+asyncpg://user:pass@localhost/ristoapp")


def test_settings_rejects_unknown_environment():
    """Spec 01 · case 03."""
    with pytest.raises(ValidationError):
        build(ENVIRONMENT="staging")


@pytest.mark.parametrize("minutes", [10, 14, 31])
def test_settings_rejects_access_token_expiration_out_of_range(minutes):
    """Spec 01 · case 04."""
    with pytest.raises(ValidationError):
        build(ACCESS_TOKEN_EXPIRE_MINUTES=minutes)


@pytest.mark.parametrize(
    "field", ["REFRESH_TOKEN_EXPIRE_DAYS", "REFRESH_TOKEN_REMEMBER_DAYS"]
)
@pytest.mark.parametrize("days", [6, 45])
def test_settings_rejects_refresh_days_out_of_range(field, days):
    """Spec 01 · case 05."""
    with pytest.raises(ValidationError):
        build(**{field: days})


def test_settings_rejects_samesite_none_without_secure():
    """Spec 01 · case 06."""
    with pytest.raises(ValidationError, match="SameSite=None"):
        build(REFRESH_COOKIE_SAMESITE="none", REFRESH_COOKIE_SECURE=False)


def test_settings_normalizes_samesite_to_lowercase():
    """Spec 01 · case 07."""
    assert build(REFRESH_COOKIE_SAMESITE="Lax").REFRESH_COOKIE_SAMESITE == "lax"


def test_settings_rejects_invalid_samesite():
    with pytest.raises(ValidationError, match="REFRESH_COOKIE_SAMESITE"):
        build(REFRESH_COOKIE_SAMESITE="loose")


@pytest.mark.parametrize("origins", ["*", "http://a.com,*"])
def test_settings_rejects_wildcard_cors_origin(origins):
    """Spec 01 · case 08."""
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        build(CORS_ORIGINS=origins)


def test_settings_splits_cors_origins_without_spaces():
    """Spec 01 · case 09."""
    settings = build(CORS_ORIGINS="http://a.com, http://b.com")

    assert settings.cors_origins_list == ["http://a.com", "http://b.com"]


def test_settings_rejects_short_secret_key_in_production():
    """Spec 01 · case 10."""
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        build(ENVIRONMENT="production", SECRET_KEY="x" * 20)


def test_settings_rejects_insecure_cookie_in_production():
    with pytest.raises(ValidationError, match="REFRESH_COOKIE_SECURE"):
        build(ENVIRONMENT="production", REFRESH_COOKIE_SECURE=False)


def test_settings_accepts_short_secret_key_outside_production():
    assert build(SECRET_KEY="short").SECRET_KEY == "short"


@pytest.mark.parametrize("value", [None, ""])
def test_migrations_url_falls_back_to_database_url(value):
    """Spec 01 · case 11."""
    settings = build(DATABASE_URL_MIGRATIONS=value)

    assert settings.migrations_database_url == VALID["DATABASE_URL"]


def test_migrations_url_uses_dedicated_value_when_set():
    direct = "postgresql+psycopg://user:pass@direct-host:5432/ristoapp"

    assert build(DATABASE_URL_MIGRATIONS=direct).migrations_database_url == direct


def test_refresh_cookie_params_are_always_httponly():
    """Spec 01 · case 12."""
    params = build(REFRESH_COOKIE_DOMAIN="").refresh_cookie_params

    assert params == {
        "key": "refresh_token",
        "path": "/api/v1/auth",
        "secure": True,
        "httponly": True,
        "samesite": "lax",
        "domain": None,
    }


def test_settings_rejects_remember_days_lower_than_expire_days():
    """Spec 01 · case 17."""
    with pytest.raises(ValidationError, match="REFRESH_TOKEN_REMEMBER_DAYS"):
        build(REFRESH_TOKEN_REMEMBER_DAYS=7, REFRESH_TOKEN_EXPIRE_DAYS=14)


@pytest.mark.parametrize("missing", ["DATABASE_URL", "SECRET_KEY", "CORS_ORIGINS"])
def test_settings_requires_mandatory_variables(monkeypatch, missing):
    monkeypatch.delenv(missing, raising=False)
    values = {k: v for k, v in VALID.items() if k != missing}

    with pytest.raises(ValidationError, match=missing):
        Settings(_env_file=None, **values)


def test_get_settings_is_cached():
    assert get_settings() is get_settings()
