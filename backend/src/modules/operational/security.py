"""Pairing codes, device tokens and the device cookie (Operational 01 §6; decisions 4, 5, 38).

Nothing here logs or returns a hash: codes and tokens leave the server once, in clear.
"""

import hashlib
import hmac
import secrets

from fastapi import Request, Response

from src.core.config import get_settings
from src.modules.operational.constants import (
    DEVICE_COOKIE_MAX_AGE,
    DEVICE_TOKEN_BYTES,
    DEVICE_TOKEN_PREFIX,
    PAIRING_CODE_ALPHABET,
    PAIRING_CODE_LENGTH,
)


def generate_pairing_code() -> str:
    return "".join(secrets.choice(PAIRING_CODE_ALPHABET) for _ in range(PAIRING_CODE_LENGTH))


def normalize_pairing_code(raw: str) -> str:
    """What the person typed, as the code was generated: upper case, no spaces nor hyphens."""
    return "".join(raw.split()).replace("-", "").upper()


def hash_pairing_code(code: str) -> str:
    """HMAC-SHA256 with the server secret: deterministic for the lookup, useless without the
    secret after a database leak (Operational 01 decision 2)."""
    return hmac.new(get_settings().operational_pairing_secret, code.encode(), hashlib.sha256).hexdigest()


def generate_device_token() -> str:
    return DEVICE_TOKEN_PREFIX + secrets.token_urlsafe(DEVICE_TOKEN_BYTES)


def hash_device_token(token: str) -> str:
    """Plain SHA-256: 256 bits of entropy need no slow hash (Operational 01 decision 1)."""
    return hashlib.sha256(token.encode()).hexdigest()


def set_device_cookie(response: Response, token: str) -> None:
    params = get_settings().operational_cookie_params
    response.set_cookie(
        key=params["key"],
        value=token,
        max_age=DEVICE_COOKIE_MAX_AGE,
        path=params["path"],
        domain=params["domain"],
        secure=params["secure"],
        httponly=params["httponly"],
        samesite=params["samesite"],
    )


def read_device_cookie(request: Request) -> str | None:
    return request.cookies.get(get_settings().operational_cookie_params["key"]) or None
