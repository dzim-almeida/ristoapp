import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.config import get_settings
from src.modules.auth.database.model import CompanyRole
from src.modules.auth.errors import access_token_invalid, forbidden_role, origin_not_allowed
from src.modules.auth.security.tokens import TokenError, decode_access_token


async def verify_origin(request: Request) -> None:
    """CSRF guard for the cookie-only routes (/refresh, /logout).

    Browsers always send Origin on POST: a foreign one is refused. Requests
    without Origin (curl, tests, local Swagger) carry no third-party cookie.
    """
    origin = request.headers.get("origin")
    if origin is not None and origin not in get_settings().cors_origins_list:
        raise origin_not_allowed()


# auto_error=False: a missing header gets the AppError envelope instead of
# FastAPI's own format. HTTPBearer also adds the "Authorize" button to Swagger.
_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class SecurityContext:
    """Who is calling and for which restaurant. Frozen: routes cannot change it."""

    user_id: uuid.UUID
    company_id: uuid.UUID
    role: CompanyRole
    name: str


async def get_security_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> SecurityContext:
    """Build the context from the signed JWT only, without querying the database.

    Role or status changes take effect on the next refresh (up to the access
    token lifetime).
    """
    if credentials is None:
        raise access_token_invalid()
    try:
        claims = decode_access_token(credentials.credentials)
    except TokenError:
        raise access_token_invalid() from None
    return SecurityContext(
        user_id=claims.user_id,
        company_id=claims.company_id,
        role=claims.role,
        name=claims.name,
    )


def require_roles(*allowed: CompanyRole):
    """Dependency that refuses roles outside `allowed` with 403 FORBIDDEN_ROLE."""
    allowed_set = frozenset(allowed)

    async def checker(ctx: SecurityContext = Depends(get_security_context)) -> SecurityContext:
        if ctx.role not in allowed_set:
            raise forbidden_role()
        return ctx

    return checker


CurrentContext = Annotated[SecurityContext, Depends(get_security_context)]
AdminContext = Annotated[SecurityContext, Depends(require_roles(CompanyRole.ADMIN))]
