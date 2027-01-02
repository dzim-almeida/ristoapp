"""Keys of the attempt counters (Auth 25): HMACs, so the table holds no e-mail nor user id.

One prefix per use: a key is never valid as another one, nor as a password reset code."""

import hashlib
import hmac
import uuid

from src.core.config import get_settings


def _hmac(prefix: str, value: str) -> str:
    key = get_settings().SECRET_KEY.encode()
    return hmac.new(key, f"{prefix}:{value}".encode(), hashlib.sha256).hexdigest()


def login_key(email: str) -> str:
    """Bucket of the login attempts on an e-mail (already normalized by the schema)."""
    return _hmac("throttle:login", email)


def email_subject(email: str) -> str:
    """The account as the login knows it: by e-mail, existing or not."""
    return _hmac("throttle:account-email", email)


def user_subject(user_id: uuid.UUID) -> str:
    """The account as a signed-in request knows it."""
    return _hmac("throttle:account-user", str(user_id))
