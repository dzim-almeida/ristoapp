import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt

from src.core.config import get_settings
from src.modules.auth.database.model import CompanyRole

settings = get_settings()

ACCESS_TOKEN_TYPE = "access"
REQUIRED_CLAIMS = ["sub", "cid", "role", "name", "type", "iat", "exp"]


class TokenError(Exception):
    """Missing, malformed or expired token, invalid signature or wrong token type."""


@dataclass(frozen=True, slots=True)
class AccessTokenClaims:
    user_id: uuid.UUID
    company_id: uuid.UUID
    role: CompanyRole
    name: str


# ---------------------------------------------------------------------------
# Access token (JWT)
# ---------------------------------------------------------------------------

def create_access_token(
    *, user_id: uuid.UUID, company_id: uuid.UUID, role: CompanyRole, name: str
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "cid": str(company_id),
        "role": role.value,
        "name": name,
        "type": ACCESS_TOKEN_TYPE,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> AccessTokenClaims:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            # Always explicit: prevents algorithm confusion (e.g. "none")
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": REQUIRED_CLAIMS},
            leeway=10,  # clock skew between servers
        )
    except jwt.InvalidTokenError as exc:
        raise TokenError(str(exc)) from exc

    if payload["type"] != ACCESS_TOKEN_TYPE:
        raise TokenError("Invalid token type.")

    try:
        return AccessTokenClaims(
            user_id=uuid.UUID(payload["sub"]),
            company_id=uuid.UUID(payload["cid"]),
            role=CompanyRole(payload["role"]),
            name=payload["name"],
        )
    except ValueError as exc:
        raise TokenError("Invalid claims.") from exc


# ---------------------------------------------------------------------------
# Refresh token (opaque)
# ---------------------------------------------------------------------------

def generate_refresh_token() -> tuple[str, str]:
    """Return (raw_token, sha256_hash). Only the hash is stored in the database."""
    raw = secrets.token_urlsafe(48)
    return raw, hash_refresh_token(raw)


def hash_refresh_token(raw: str) -> str:
    # Plain SHA-256 is enough: the raw value is already long and random
    return hashlib.sha256(raw.encode()).hexdigest()


def refresh_token_expires_at(*, persistent: bool) -> datetime:
    days = (
        settings.REFRESH_TOKEN_REMEMBER_DAYS
        if persistent
        else settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    return datetime.now(UTC) + timedelta(days=days)
