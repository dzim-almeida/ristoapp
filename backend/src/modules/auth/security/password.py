# Password hashing with Argon2id. Hashing is deliberately slow, so every public
# function runs it in a worker thread to keep the event loop free.
from functools import lru_cache

from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash

from src.core.validators.password import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH

__all__ = [
    "PASSWORD_MAX_LENGTH",
    "PASSWORD_MIN_LENGTH",
    "hash_password",
    "verify_dummy_password",
    "verify_password",
]

_hasher = PasswordHash.recommended()  # Argon2id with the recommended parameters


def _hash(password: str) -> str:
    return _hasher.hash(password)


def _verify_and_update(password: str, password_hash: str) -> tuple[bool, str | None]:
    return _hasher.verify_and_update(password, password_hash)


@lru_cache
def _dummy_hash() -> str:
    return _hash("ristoapp-dummy-password-for-timing")


async def hash_password(password: str) -> str:
    return await run_in_threadpool(_hash, password)


async def verify_password(password: str, password_hash: str) -> tuple[bool, str | None]:
    """Return (password_matches, new_hash).

    new_hash is set when the Argon2 parameters changed and the stored hash must be
    replaced (transparent rehash on login).
    """
    return await run_in_threadpool(_verify_and_update, password, password_hash)


async def verify_dummy_password(password: str) -> None:
    """Spend the same time as a real verification.

    Used on login when the e-mail does not exist, so the response time does not
    reveal which e-mails are registered.
    """
    await run_in_threadpool(_verify_and_update, password, _dummy_hash())
