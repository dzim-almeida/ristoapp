"""Reset codes: 6 random digits, stored as an HMAC (Auth 19; agreement 2.1 revision 1).

A plain SHA-256 of 6 digits is reversed in seconds by trying the million values. The HMAC
needs SECRET_KEY, and the user id in the message ties a code to one account."""

import hashlib
import hmac
import secrets
import uuid

from src.core.config import get_settings
from src.modules.auth.constants import PASSWORD_RESET_CODE_LENGTH


def generate_reset_code() -> str:
    return f"{secrets.randbelow(10**PASSWORD_RESET_CODE_LENGTH):0{PASSWORD_RESET_CODE_LENGTH}d}"


def hash_reset_code(user_id: uuid.UUID, code: str) -> str:
    key = get_settings().SECRET_KEY.encode()
    return hmac.new(key, f"{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


def reset_codes_match(stored_hash: str, user_id: uuid.UUID, code: str) -> bool:
    return hmac.compare_digest(stored_hash, hash_reset_code(user_id, code))
