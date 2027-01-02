"""Attempt limit of the password checks (Auth 25).

An attempt is counted and committed **before** the password is checked, in a session of its own:
a burst of requests cannot check more passwords than the limit, and the count outlives the error
of the request. A right password gives the attempt back (`release`).
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import AsyncSessionLocal
from src.modules.auth.constants import (
    LOCK_DURATIONS,
    LOCK_LEVEL_RESET,
    LOGIN_MAX_ATTEMPTS,
    LOGIN_WINDOW,
    THROTTLE_PURGE_BATCH,
)
from src.modules.auth.database import repository
from src.modules.auth.database.model import LoginThrottle
from src.modules.auth.security import throttle_keys

# The counter runs in sessions of its own: the tests point it to the test database
_session_factory: Callable[[], AsyncSession] = AsyncSessionLocal


@dataclass(frozen=True, slots=True)
class ThrottlePolicy:
    scope: str
    limit: int
    window: timedelta
    blocks: tuple[timedelta, ...]  # one per lock level; the last one repeats


LOGIN = ThrottlePolicy("login", LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW, LOCK_DURATIONS)


@dataclass(frozen=True, slots=True)
class Reservation:
    key_hash: str
    allowed: bool
    attempts: int
    locked_until: datetime | None


async def reserve(policy: ThrottlePolicy, *, key_hash: str, subject_hash: str) -> Reservation:
    """Count one attempt, or refuse it while the bucket is blocked.

    A database failure goes up as a 500: no password is checked without being counted.
    """
    async with _session_factory() as session:
        row = await repository.upsert_login_throttle(
            session,
            scope=policy.scope,
            key_hash=key_hash,
            subject_hash=subject_hash,
            now=datetime.now(UTC),
        )
        # Read the clock after the lock: attempts that waited for it count in order
        reservation = _count(policy, row, datetime.now(UTC))
        await session.commit()
    return reservation


def _count(policy: ThrottlePolicy, row: LoginThrottle, now: datetime) -> Reservation:
    """Apply one attempt to the locked row."""
    if row.locked_until is not None and row.locked_until > now:
        return Reservation(row.key_hash, False, row.attempts, row.locked_until)

    if now - row.last_attempt_at > LOCK_LEVEL_RESET:
        row.lock_level = 0
    # A window that ended or a block already served starts a new count
    if row.locked_until is not None or now - row.window_started_at >= policy.window:
        row.attempts = 0
        row.window_started_at = now
        row.locked_until = None

    row.attempts += 1
    row.last_attempt_at = now
    # The attempt that reaches the limit is allowed and already blocks the ones beside it
    if row.attempts >= policy.limit:
        row.locked_until = now + policy.blocks[min(row.lock_level, len(policy.blocks) - 1)]
        row.lock_level = min(row.lock_level + 1, len(policy.blocks))  # never overflows

    return Reservation(row.key_hash, True, row.attempts, row.locked_until)


async def release(reservation: Reservation) -> None:
    """The password was right: the bucket starts over."""
    async with _session_factory() as session:
        await repository.delete_login_throttle(session, reservation.key_hash)
        await session.commit()


async def clear_account(session: AsyncSession, *, user_id: uuid.UUID, email: str) -> None:
    """A new password ends every block of the account, in the caller's transaction (no commit).

    The same request must not call `reserve` afterwards: it would wait for its own lock.
    """
    await repository.delete_login_throttles_of(
        session, [throttle_keys.email_subject(email), throttle_keys.user_subject(user_id)]
    )


async def purge_stale() -> None:
    """Remove a batch of idle buckets, so invented e-mails do not fill the table."""
    now = datetime.now(UTC)
    async with _session_factory() as session:
        await repository.delete_stale_login_throttles(
            session, idle_since=now - LOCK_LEVEL_RESET, now=now, limit=THROTTLE_PURGE_BATCH
        )
        await session.commit()
