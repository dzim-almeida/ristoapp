from datetime import datetime

from fastapi import Request, Response

from src.core.config import get_settings

settings = get_settings()


def set_refresh_cookie(
    response: Response, raw_token: str, *, persistent: bool, expires_at: datetime
) -> None:
    """Persistent cookie with "remember me"; otherwise a session cookie.

    A session cookie has no Max-Age/Expires. The expires_at stored in the
    database remains the real limit, since some browsers restore session cookies.
    """
    params = settings.refresh_cookie_params
    max_age = None
    expires = None
    if persistent:
        max_age = int((expires_at - datetime.now(expires_at.tzinfo)).total_seconds())
        expires = expires_at

    response.set_cookie(
        key=params["key"],
        value=raw_token,
        max_age=max_age,
        expires=expires,
        path=params["path"],
        domain=params["domain"],
        secure=params["secure"],
        httponly=params["httponly"],
        samesite=params["samesite"],
    )


def clear_refresh_cookie(response: Response) -> None:
    # Must match the attributes used when setting it, or the browser treats it
    # as a different cookie and keeps the original.
    params = settings.refresh_cookie_params
    response.delete_cookie(
        key=params["key"],
        path=params["path"],
        domain=params["domain"],
        secure=params["secure"],
        httponly=params["httponly"],
        samesite=params["samesite"],
    )


def read_refresh_cookie(request: Request) -> str | None:
    return request.cookies.get(settings.REFRESH_COOKIE_NAME) or None
