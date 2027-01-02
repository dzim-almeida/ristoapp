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


PRODUCTION = {
    "ENVIRONMENT": "production",
    "OPERATIONAL_PAIRING_SECRET": "pairing-secret-with-at-least-32-characters",
    "EMAIL_BACKEND": "resend",
    "RESEND_API_KEY": "re_test_key_not_real_0123456789",
    "EMAIL_FROM": "RistoApp <nao-responda@mail.exemplo.com.br>",
    "APP_BASE_URL": "https://app.exemplo.com.br",  # CORE-06: localhost is refused in production
}


def test_settings_requires_the_resend_key_when_the_backend_is_resend():
    """CORE-03 · case 11."""
    with pytest.raises(ValidationError, match="RESEND_API_KEY"):
        build(EMAIL_BACKEND="resend")


def test_settings_rejects_an_email_from_without_an_address():
    """CORE-03 · case 12."""
    with pytest.raises(ValidationError, match="EMAIL_FROM"):
        build(EMAIL_FROM="sem-endereco")


def test_settings_rejects_a_non_resend_email_backend_in_production():
    """CORE-03 · case 13."""
    with pytest.raises(ValidationError, match="EMAIL_BACKEND"):
        build(**{**PRODUCTION, "EMAIL_BACKEND": "console"})


def test_settings_rejects_an_invalid_email_domain_in_production():
    """CORE-03 · case 14."""
    with pytest.raises(ValidationError, match="EMAIL_FROM"):
        build(**{**PRODUCTION, "EMAIL_FROM": "RistoApp <nao-responda@ristoapp.invalid>"})


def test_settings_accepts_resend_with_a_real_domain_in_production():
    """CORE-03 · case 15."""
    settings = build(**PRODUCTION)

    assert settings.EMAIL_BACKEND == "resend"
    assert settings.RESEND_API_KEY is not None
    assert "re_test_key_not_real" not in repr(settings)


def test_settings_rejects_a_reply_to_without_an_address():
    """CORE-04 · case 19."""
    with pytest.raises(ValidationError, match="EMAIL_REPLY_TO must be an address"):
        build(EMAIL_REPLY_TO="suporte")


def test_settings_rejects_an_invalid_reply_to_domain_in_production():
    """CORE-04 · case 20."""
    with pytest.raises(ValidationError, match="real mailbox"):
        build(**{**PRODUCTION, "EMAIL_REPLY_TO": "suporte@x.invalid"})


def test_settings_rejects_a_logo_url_over_plain_http():
    """CORE-04 · case 21."""
    with pytest.raises(ValidationError, match="https"):
        build(EMAIL_LOGO_URL="http://app.exemplo.com/email/logo.png")


def test_settings_accepts_production_without_reply_to_and_logo():
    """CORE-04 · case 22 (D4: both stay optional in production)."""
    settings = build(**PRODUCTION)

    assert settings.EMAIL_REPLY_TO is None
    assert settings.EMAIL_LOGO_URL is None


def test_settings_accepts_production_with_reply_to_and_logo():
    """CORE-04 · case 22 (complement: valid values are kept)."""
    settings = build(
        **PRODUCTION,
        EMAIL_REPLY_TO="Suporte RistoApp <suporte@seudominio.com.br>",
        EMAIL_LOGO_URL="https://app.seudominio.com.br/email/logo.png",
    )

    assert settings.EMAIL_REPLY_TO == "Suporte RistoApp <suporte@seudominio.com.br>"
    assert settings.EMAIL_LOGO_URL == "https://app.seudominio.com.br/email/logo.png"


@pytest.mark.parametrize("value", ["", "   "])
def test_settings_reads_empty_reply_to_and_logo_url_as_unset(monkeypatch, value):
    """CORE-04 · case 23 (an empty line in .env arrives as "")."""
    monkeypatch.setenv("EMAIL_REPLY_TO", value)
    monkeypatch.setenv("EMAIL_LOGO_URL", value)

    settings = Settings(_env_file=None, **VALID)

    assert settings.EMAIL_REPLY_TO is None
    assert settings.EMAIL_LOGO_URL is None


DEFAULT_APP_BASE_URL = "http://localhost:5173"


def test_settings_defaults_the_app_base_url_in_development(monkeypatch):
    """CORE-06 · case 01."""
    monkeypatch.delenv("APP_BASE_URL", raising=False)

    assert build().APP_BASE_URL == DEFAULT_APP_BASE_URL


@pytest.mark.parametrize("value", ["", "   "])
def test_settings_reads_an_empty_app_base_url_as_the_default(monkeypatch, value):
    """CORE-06 · case 02 (an empty line in .env arrives as "")."""
    monkeypatch.setenv("APP_BASE_URL", value)

    assert Settings(_env_file=None, **VALID).APP_BASE_URL == DEFAULT_APP_BASE_URL


@pytest.mark.parametrize(
    "value",
    ["https://app.exemplo.com/", "  https://app.exemplo.com  ", " https://app.exemplo.com/ "],
)
def test_settings_trims_the_app_base_url(value):
    """CORE-06 · case 03."""
    assert build(APP_BASE_URL=value).APP_BASE_URL == "https://app.exemplo.com"


@pytest.mark.parametrize(
    "value",
    [
        "ftp://x",
        "app.com",
        "https://",
        "https://u:p@x.com",
        "https://x.com/a",
        "https://x.com?a=1",
        "https://x.com#a",
        # A bare "?" or "#" parses as empty, but would swallow the path of every link
        "https://x.com?",
        "https://x.com#",
        "https://x.com:abc",
        "https://x .com",
        "https://[abc",
    ],
)
def test_settings_rejects_an_app_base_url_that_is_not_an_origin(value):
    """CORE-06 · case 04."""
    with pytest.raises(ValidationError, match="APP_BASE_URL"):
        build(APP_BASE_URL=value)


@pytest.mark.parametrize(
    "value",
    [
        None,  # not set: the default is localhost
        "http://app.exemplo.com",
        "https://localhost",
        "https://LOCALHOST:5173",
        "https://127.0.0.1",
        "https://[::1]:5173",
    ],
)
def test_settings_rejects_a_local_or_plain_http_app_base_url_in_production(monkeypatch, value):
    """CORE-06 · case 05."""
    monkeypatch.delenv("APP_BASE_URL", raising=False)
    overrides = {} if value is None else {"APP_BASE_URL": value}
    production = {k: v for k, v in PRODUCTION.items() if k != "APP_BASE_URL"}

    with pytest.raises(ValidationError, match="APP_BASE_URL must be the public https address"):
        build(**{**production, **overrides})


def test_settings_accepts_a_public_https_app_base_url_in_production():
    """CORE-06 · case 06."""
    settings = build(**{**PRODUCTION, "APP_BASE_URL": "https://app.exemplo.com.br"})

    assert settings.APP_BASE_URL == "https://app.exemplo.com.br"
