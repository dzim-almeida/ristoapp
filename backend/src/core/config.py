from email.utils import parseaddr
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


_LOCAL_APP_BASE_URL = "http://localhost:5173"
_LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "::1")

# Development and test only: production refuses to start without OPERATIONAL_PAIRING_SECRET
_LOCAL_PAIRING_SECRET = b"ristoapp-local-only-pairing-secret-not-for-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENVIRONMENT: Literal["development", "test", "production"] = "development"

    DATABASE_URL: str
    DATABASE_URL_MIGRATIONS: str | None = None

    SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=15, le=30)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=7, le=30)
    REFRESH_TOKEN_REMEMBER_DAYS: int = Field(default=30, ge=7, le=30)

    CORS_ORIGINS: str
    # Public address of the frontend, used by the links in e-mails (CORE-06). Its own setting,
    # not CORS_ORIGINS, which is a list with another purpose. Required in production.
    APP_BASE_URL: str = _LOCAL_APP_BASE_URL

    REFRESH_COOKIE_NAME: str = "refresh_token"
    REFRESH_COOKIE_PATH: str = "/api/v1/auth"
    REFRESH_COOKIE_SECURE: bool = True
    REFRESH_COOKIE_SAMESITE: str = "none"
    REFRESH_COOKIE_DOMAIN: str | None = None

    # HMAC key of the device pairing codes (CORE-02; operational decision 4). Its own secret,
    # not SECRET_KEY, so each one rotates alone. Required outside development and test.
    OPERATIONAL_PAIRING_SECRET: SecretStr | None = None

    # E-mail (CORE-03; auth agreement 1.3 and L12). Production refuses anything but Resend.
    EMAIL_BACKEND: Literal["console", "memory", "resend"] = "console"
    EMAIL_FROM: str = "RistoApp <nao-responda@ristoapp.invalid>"
    RESEND_API_KEY: SecretStr | None = None
    # Layout of the e-mails (CORE-04). Both optional: without them, the footer says "Não responda"
    # and the header shows the name instead of the logo.
    EMAIL_REPLY_TO: str | None = None  # e.g. suporte@seudominio.com.br
    EMAIL_LOGO_URL: str | None = None  # https URL of the PNG served by the frontend

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def migrations_database_url(self) -> str:
        return self.DATABASE_URL_MIGRATIONS or self.DATABASE_URL

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def refresh_cookie_params(self) -> dict:
        """Cookie parameters used by Spec 03 to set and delete the refresh cookie."""
        return {
            "key": self.REFRESH_COOKIE_NAME,
            "path": self.REFRESH_COOKIE_PATH,
            "secure": self.REFRESH_COOKIE_SECURE,
            "httponly": True,  # fixed, never configurable
            "samesite": self.REFRESH_COOKIE_SAMESITE,
            "domain": self.REFRESH_COOKIE_DOMAIN or None,
        }

    @property
    def operational_pairing_secret(self) -> bytes:
        """HMAC key of the pairing codes. Development and test fall back to a fixed local key."""
        if self.OPERATIONAL_PAIRING_SECRET is None:
            return _LOCAL_PAIRING_SECRET
        return self.OPERATIONAL_PAIRING_SECRET.get_secret_value().encode()

    @property
    def operational_cookie_params(self) -> dict:
        """Device cookie (operational decision 38): the refresh cookie's secure, samesite and
        domain, with its own key and a path limited to the operational routes."""
        refresh = self.refresh_cookie_params
        return {
            "key": "ristoapp_device",
            "path": "/api/v1/operational",
            "secure": refresh["secure"],
            "httponly": True,  # fixed, never configurable
            "samesite": refresh["samesite"],
            "domain": refresh["domain"],
        }

    @field_validator("EMAIL_REPLY_TO", "EMAIL_LOGO_URL", mode="before")
    @classmethod
    def _empty_email_layout_as_none(cls, value: object) -> object:
        # An empty line in .env arrives as "": treat it as "not set" (CORE-04)
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("APP_BASE_URL", mode="before")
    @classmethod
    def _normalize_app_base_url(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        if not value.strip():
            return _LOCAL_APP_BASE_URL  # an empty line in .env means "not set" (CORE-06)
        return value.strip().rstrip("/")

    @model_validator(mode="after")
    def validate_security(self) -> "Settings":
        self.REFRESH_COOKIE_SAMESITE = self.REFRESH_COOKIE_SAMESITE.lower()

        if not self.DATABASE_URL.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must use the psycopg driver (postgresql+psycopg://).")

        if self.REFRESH_COOKIE_SAMESITE not in ("lax", "strict", "none"):
            raise ValueError("REFRESH_COOKIE_SAMESITE must be lax, strict or none.")

        if self.REFRESH_COOKIE_SAMESITE == "none" and not self.REFRESH_COOKIE_SECURE:
            raise ValueError("SameSite=None requires REFRESH_COOKIE_SECURE=true.")

        if self.REFRESH_TOKEN_REMEMBER_DAYS < self.REFRESH_TOKEN_EXPIRE_DAYS:
            raise ValueError(
                "REFRESH_TOKEN_REMEMBER_DAYS must not be lower than REFRESH_TOKEN_EXPIRE_DAYS."
            )

        if "*" in self.cors_origins_list:
            raise ValueError("CORS_ORIGINS must not contain '*' when credentials are allowed.")

        if self.is_production:
            if len(self.SECRET_KEY) < 32:
                raise ValueError("SECRET_KEY must be at least 32 characters long in production.")
            if not self.REFRESH_COOKIE_SECURE:
                raise ValueError("REFRESH_COOKIE_SECURE must be true in production.")

        pairing_secret = self.OPERATIONAL_PAIRING_SECRET
        if pairing_secret is None and self.ENVIRONMENT not in ("development", "test"):
            raise ValueError("OPERATIONAL_PAIRING_SECRET is required outside development and test.")
        if pairing_secret is not None and len(pairing_secret.get_secret_value()) < 32:
            raise ValueError("OPERATIONAL_PAIRING_SECRET must be at least 32 characters long.")

        if self.EMAIL_BACKEND == "resend" and self.RESEND_API_KEY is None:
            raise ValueError("RESEND_API_KEY is required when EMAIL_BACKEND is resend.")
        if "@" not in parseaddr(self.EMAIL_FROM)[1]:
            raise ValueError("EMAIL_FROM must be an address, e.g. 'RistoApp <nao-responda@example.com>'.")
        if self.is_production:
            if self.EMAIL_BACKEND != "resend":
                raise ValueError("EMAIL_BACKEND must be resend in production.")
            if parseaddr(self.EMAIL_FROM)[1].endswith(".invalid"):
                raise ValueError("EMAIL_FROM must use the verified sending domain in production.")
        if self.EMAIL_REPLY_TO is not None:
            reply_address = parseaddr(self.EMAIL_REPLY_TO)[1]
            if "@" not in reply_address:
                raise ValueError("EMAIL_REPLY_TO must be an address, e.g. 'suporte@example.com'.")
            if self.is_production and reply_address.endswith(".invalid"):
                raise ValueError("EMAIL_REPLY_TO must be a real mailbox in production.")
        if self.EMAIL_LOGO_URL is not None and not self.EMAIL_LOGO_URL.startswith("https://"):
            # Mail clients block or warn about images over plain http
            raise ValueError("EMAIL_LOGO_URL must be an https URL.")

        self._check_app_base_url()

        return self

    def _check_app_base_url(self) -> None:
        try:
            url = urlsplit(self.APP_BASE_URL)
            url.port  # noqa: B018 - urlsplit only checks the port when it is read
        except ValueError:
            raise ValueError("APP_BASE_URL is not a valid URL.") from None
        if any(char.isspace() for char in self.APP_BASE_URL):
            raise ValueError("APP_BASE_URL must not have spaces.")
        if url.scheme not in ("http", "https") or not url.hostname:
            raise ValueError("APP_BASE_URL must be an http or https URL with a host.")
        # "?" and "#" are checked in the text: urlsplit reads a bare one as an empty part
        if "@" in url.netloc or url.path or "?" in self.APP_BASE_URL or "#" in self.APP_BASE_URL:
            raise ValueError(
                "APP_BASE_URL must be only the address of the app, e.g. https://app.example.com: "
                "no user, password, path, query or fragment."
            )
        # A localhost link in a real e-mail is worse than a deploy that does not start
        if self.is_production and (url.scheme != "https" or url.hostname in _LOOPBACK_HOSTS):
            raise ValueError("APP_BASE_URL must be the public https address of the app in production.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
