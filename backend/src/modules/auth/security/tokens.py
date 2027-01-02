import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

import jwt

from src.core.config import get_settings
from src.modules.auth.constants import CHALLENGE_TOKEN_TTL_MINUTES
from src.modules.auth.database.model import CompanyRole

settings = get_settings()

ACCESS_TOKEN_TYPE = "access"
REQUIRED_CLAIMS = ["sub", "cid", "role", "name", "type", "iat", "exp"]

CHALLENGE_TOKEN_TYPE = "challenge"
CHALLENGE_REQUIRED_CLAIMS = ["sub", "type", "purpose", "rm", "tpi", "iat", "exp"]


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


def session_deadline(session_started_at: datetime) -> datetime:
    """End of a session, however often it is renewed (Auth 24)."""
    deadline = session_started_at + timedelta(days=settings.SESSION_ABSOLUTE_DAYS)
    # It may end up as the cookie's "expires", which only accepts the UTC timezone itself
    return deadline.astimezone(UTC)


def refresh_token_expires_at(*, persistent: bool, session_started_at: datetime) -> datetime:
    """Sliding validity of a new token, never past the end of the session."""
    days = (
        settings.REFRESH_TOKEN_REMEMBER_DAYS
        if persistent
        else settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    return min(datetime.now(UTC) + timedelta(days=days), session_deadline(session_started_at))


# ---------------------------------------------------------------------------
# Step token (JWT, Spec 14)
# ---------------------------------------------------------------------------

class ChallengePurpose(StrEnum):
    CHANGE_PASSWORD = "change_password"
    RESET_PASSWORD = "reset_password"


@dataclass(frozen=True, slots=True)
class ChallengeClaims:
    user_id: uuid.UUID
    purpose: ChallengePurpose
    remember_me: bool
    temporary_password_issued_at: datetime


def create_challenge_token(
    *,
    user_id: uuid.UUID,
    purpose: ChallengePurpose,
    remember_me: bool,
    temporary_password_issued_at: datetime,
) -> str:
    """Token of an unfinished login step. Never a session: no company, no role, no name.

    `tpi` ties it to the current temporary password, so issuing another one kills it.
    """
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": CHALLENGE_TOKEN_TYPE,
        "purpose": purpose.value,
        "rm": remember_me,
        "tpi": int(temporary_password_issued_at.timestamp()),
        "iat": now,
        "exp": now + timedelta(minutes=CHALLENGE_TOKEN_TTL_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_challenge_token(token: str, *, purpose: ChallengePurpose) -> ChallengeClaims:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": CHALLENGE_REQUIRED_CLAIMS},
            leeway=10,
        )
    except jwt.InvalidTokenError as exc:
        raise TokenError(str(exc)) from exc

    # An access token fails here, and a challenge token fails decode_access_token
    if payload["type"] != CHALLENGE_TOKEN_TYPE or payload["purpose"] != purpose.value:
        raise TokenError("Invalid token type.")

    try:
        return ChallengeClaims(
            user_id=uuid.UUID(payload["sub"]),
            purpose=ChallengePurpose(payload["purpose"]),
            remember_me=bool(payload["rm"]),
            temporary_password_issued_at=datetime.fromtimestamp(int(payload["tpi"]), UTC),
        )
    except (TypeError, ValueError) as exc:
        raise TokenError("Invalid claims.") from exc


RESET_CHALLENGE_REQUIRED_CLAIMS = ["sub", "type", "purpose", "rid", "iat", "exp"]


@dataclass(frozen=True, slots=True)
class ResetChallengeClaims:
    user_id: uuid.UUID
    reset_id: uuid.UUID


def create_reset_challenge_token(*, user_id: uuid.UUID, reset_id: uuid.UUID) -> str:
    """Step token after a confirmed reset code (Auth 19). `rid` ties it to the code row,
    so it works once: the confirmation marks the row as used."""
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": CHALLENGE_TOKEN_TYPE,
        "purpose": ChallengePurpose.RESET_PASSWORD.value,
        "rid": str(reset_id),
        "iat": now,
        "exp": now + timedelta(minutes=CHALLENGE_TOKEN_TTL_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_reset_challenge_token(token: str) -> ResetChallengeClaims:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": RESET_CHALLENGE_REQUIRED_CLAIMS},
            leeway=10,
        )
    except jwt.InvalidTokenError as exc:
        raise TokenError(str(exc)) from exc

    if payload["type"] != CHALLENGE_TOKEN_TYPE or payload["purpose"] != ChallengePurpose.RESET_PASSWORD.value:
        raise TokenError("Invalid token type.")
    try:
        return ResetChallengeClaims(user_id=uuid.UUID(payload["sub"]), reset_id=uuid.UUID(payload["rid"]))
    except (TypeError, ValueError) as exc:
        raise TokenError("Invalid claims.") from exc
