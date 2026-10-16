"""Password check of the signed-in user, for actions that ask for the password again
(Auth 16). Rules of the public contract: nothing here commits, no password is logged."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.auth.database import repository
from src.modules.auth.security.password import verify_dummy_password, verify_password


async def verify_user_password(
    session: AsyncSession, *, user_id: uuid.UUID, company_id: uuid.UUID, password: str
) -> bool:
    """True only when the password is right and the session is still valid for this company
    (active user, active membership, active company, no pending temporary password)."""
    if not password or len(password) > PASSWORD_MAX_LENGTH:
        return False  # the length is not a secret: no need to spend a hash
    row = await repository.get_session_context(session, user_id, company_id)
    if row is None:
        # Same time as a real check: the answer does not reveal the account state
        await verify_dummy_password(password)
        return False
    user = row[0]
    ok, new_hash = await verify_password(password, user.password_hash)
    if ok and new_hash:
        user.password_hash = new_hash  # transparent rehash, saved by the caller's commit
    return ok
