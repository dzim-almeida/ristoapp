from fastapi import Request

from src.core.config import get_settings
from src.modules.auth.errors import origin_not_allowed


async def verify_origin(request: Request) -> None:
    """CSRF guard for the cookie-only routes (/refresh, /logout).

    Browsers always send Origin on POST: a foreign one is refused. Requests
    without Origin (curl, tests, local Swagger) carry no third-party cookie.
    """
    origin = request.headers.get("origin")
    if origin is not None and origin not in get_settings().cors_origins_list:
        raise origin_not_allowed()
