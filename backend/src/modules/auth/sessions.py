"""Auth 21: password change of the logged user and management of the own sessions.

The current session is the one of the refresh cookie the browser sends to /api/v1/auth (D2).
Logs carry the user id and counts only: no device info, IP, token or password.
"""

import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database import repository
from src.modules.auth.database.model import CompanyRole, RefreshToken, RevokeReason
from src.modules.auth.dependencies import SecurityContext
from src.modules.auth.errors import (
    access_token_invalid,
    cannot_end_current_session,
    current_password_invalid,
    password_same_as_current,
    session_not_found,
)
from src.modules.auth.schema import ChangeMyPasswordRequest, SessionOut
from src.modules.auth.security.password import hash_password, verify_password
from src.modules.auth.security.tokens import hash_refresh_token
from src.modules.auth.service import IssuedSession, start_session

logger = logging.getLogger(__name__)

SESSIONS_LIST_MAX = 50  # bounded by the token validity, no pagination (D5)

# First match wins: Edge and Opera also say "Chrome/", and Chrome also says "Safari/"
_BROWSERS = (
    ("Edg/", "Edge"),
    ("OPR/", "Opera"),
    ("Chrome/", "Chrome"),
    ("Firefox/", "Firefox"),
    ("Safari/", "Safari"),
)
# iPhone and iPad user agents also say "Mac OS X"; Android ones also say "Linux"
_SYSTEMS = (
    ("iPhone", "iPhone"),
    ("iPad", "iPad"),
    ("Android", "Android"),
    ("Windows", "Windows"),
    ("Mac OS X", "macOS"),
    ("Linux", "Linux"),
)
UNKNOWN_DEVICE = "Aparelho desconhecido"


def describe_device(user_agent: str | None) -> str:
    """Readable name of the device for the screen (PT-BR), by substring. No new library."""
    if not user_agent:
        return UNKNOWN_DEVICE
    browser = next((name for marker, name in _BROWSERS if marker in user_agent), None)
    system = next((name for marker, name in _SYSTEMS if marker in user_agent), None)
    parts = [part for part in (browser, system) if part]
    return " · ".join(parts) if parts else UNKNOWN_DEVICE


async def _current_token(
    session: AsyncSession, ctx: SecurityContext, raw_refresh: str | None
) -> RefreshToken | None:
    """The cookie's session, when it is active and belongs to the caller in this company."""
    if not raw_refresh:
        return None
    token = await repository.get_refresh_token_for_update(session, hash_refresh_token(raw_refresh))
    if (
        token is None
        or token.user_id != ctx.user_id
        or token.company_id != ctx.company_id
        or token.revoked_at is not None
        or token.expires_at <= datetime.now(UTC)
    ):
        return None
    return token


async def change_my_password(
    session: AsyncSession,
    ctx: SecurityContext,
    raw_refresh: str | None,
    device_info: str | None,
    data: ChangeMyPasswordRequest,
) -> IssuedSession:
    # Argon2 runs before any lock: read the hash, check, hash the new one, then lock (Auth 04)
    row = await repository.get_account(session, ctx.user_id, ctx.company_id)
    if row is None:
        raise access_token_invalid()
    current_hash = row[0].password_hash
    if not (await verify_password(data.current_password, current_hash))[0]:
        raise current_password_invalid()
    if (await verify_password(data.new_password, current_hash))[0]:
        raise password_same_as_current()
    new_hash = await hash_password(data.new_password)

    row = await repository.get_account(session, ctx.user_id, ctx.company_id, for_update=True)
    # The password changed in another tab meanwhile: the checked one is no longer current
    if row is None or row[0].password_hash != current_hash:
        raise access_token_invalid() if row is None else current_password_invalid()
    user, member, company = row
    user.password_hash = new_hash

    current = await _current_token(session, ctx, raw_refresh)
    await repository.revoke_other_sessions(
        session,
        user.id,
        company.id,
        keep_token_hash=current.token_hash if current else None,
        reason=RevokeReason.PASSWORD_CHANGED,
    )
    persistent = False
    if current is not None:
        # The current session goes on with a new token (D4)
        persistent = current.is_persistent
        current.revoked_at = datetime.now(UTC)
        current.revoke_reason = RevokeReason.ROTATED.value
    issued = await start_session(
        session,
        user=user,
        company=company,
        role=CompanyRole(member.role),
        persistent=persistent,
        device_info=device_info,
    )
    await session.commit()
    logger.info("password_changed", extra={"user_id": str(user.id)})
    return issued


async def list_my_sessions(
    session: AsyncSession, ctx: SecurityContext, raw_refresh: str | None
) -> list[SessionOut]:
    current_hash = hash_refresh_token(raw_refresh) if raw_refresh else None
    tokens = await repository.list_active_sessions(
        session, ctx.user_id, ctx.company_id, limit=SESSIONS_LIST_MAX
    )
    return [
        SessionOut(
            id=token.id,
            device_label=describe_device(token.device_info),
            last_activity_at=token.created_at,  # each refresh creates a new token
            expires_at=token.expires_at,
            is_current=token.token_hash == current_hash,
        )
        for token in tokens
    ]


async def end_session(
    session: AsyncSession, ctx: SecurityContext, raw_refresh: str | None, session_id: uuid.UUID
) -> None:
    token = await repository.get_active_session_for_update(
        session, ctx.user_id, ctx.company_id, session_id
    )
    if token is None:
        raise session_not_found()
    if raw_refresh and token.token_hash == hash_refresh_token(raw_refresh):
        raise cannot_end_current_session()  # leaving is the logout, which clears the cookie (D3)
    await repository.revoke_refresh_token_by_hash(
        session, token.token_hash, RevokeReason.ENDED_BY_USER
    )
    await session.commit()
    logger.info("session_ended", extra={"user_id": str(ctx.user_id)})


async def end_other_sessions(
    session: AsyncSession, ctx: SecurityContext, raw_refresh: str | None
) -> int:
    current = await _current_token(session, ctx, raw_refresh)
    ended = await repository.revoke_other_sessions(
        session,
        ctx.user_id,
        ctx.company_id,
        keep_token_hash=current.token_hash if current else None,
        reason=RevokeReason.ENDED_BY_USER,
    )
    await session.commit()
    logger.info("other_sessions_ended", extra={"user_id": str(ctx.user_id), "ended": ended})
    return ended
