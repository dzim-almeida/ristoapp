from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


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

    REFRESH_COOKIE_NAME: str = "refresh_token"
    REFRESH_COOKIE_PATH: str = "/api/v1/auth"
    REFRESH_COOKIE_SECURE: bool = True
    REFRESH_COOKIE_SAMESITE: str = "none"
    REFRESH_COOKIE_DOMAIN: str | None = None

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

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
