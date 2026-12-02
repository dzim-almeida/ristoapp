import uuid
from collections.abc import AsyncIterator

import httpx
from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.database.session import get_db
from src.core.errors import AppError, app_error_handler
from src.core.schemas import SuccessResponse
from src.modules.auth import account as account_service
from src.modules.auth import cnpj_lookup as cnpj_lookup_service
from src.modules.auth import service
from src.modules.auth import sessions as sessions_service
from src.modules.auth.constants import USER_AGENT_MAX_LENGTH
from src.modules.auth.dependencies import CurrentContext, verify_origin
from src.modules.auth.schema import (
    AuthResponse,
    ChangeMyPasswordRequest,
    ChangePasswordRequest,
    CnpjLookupOut,
    CnpjLookupRequest,
    EndOthersOut,
    LoginRequest,
    LoginResponse,
    LoginSessionResponse,
    MyAccountOut,
    RegisterRequest,
    SessionOut,
    UpdateMyProfileRequest,
)
from src.modules.auth.security.cookies import (
    clear_refresh_cookie,
    read_refresh_cookie,
    set_refresh_cookie,
)
from src.modules.auth.service import IssuedSession

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def get_device_info(request: Request) -> str | None:
    user_agent = request.headers.get("user-agent")
    return user_agent[:USER_AGENT_MAX_LENGTH] if user_agent else None


def get_client_ip(request: Request) -> str | None:
    # Behind Render's proxy the real client comes in X-Forwarded-For
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def _session_response(response: Response, issued: IssuedSession) -> SuccessResponse[AuthResponse]:
    set_refresh_cookie(
        response,
        issued.refresh_token,
        persistent=issued.persistent,
        expires_at=issued.refresh_expires_at,
    )
    return SuccessResponse(data=issued.auth)


@router.post(
    "/register",
    response_model=SuccessResponse[AuthResponse],
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: RegisterRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AuthResponse]:
    issued = await service.register(session, data, get_device_info(request))
    return _session_response(response, issued)


@router.get("/me", response_model=SuccessResponse[MyAccountOut])
async def get_me(
    ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[MyAccountOut]:
    return SuccessResponse(data=await account_service.get_my_account(session, ctx))


@router.patch("/me", response_model=SuccessResponse[MyAccountOut])
async def update_me(
    data: UpdateMyProfileRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[MyAccountOut]:
    return SuccessResponse(data=await account_service.update_my_profile(session, ctx, data))


@router.post("/me/password", response_model=SuccessResponse[AuthResponse])
async def change_my_password(
    data: ChangeMyPasswordRequest,
    ctx: CurrentContext,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AuthResponse]:
    issued = await sessions_service.change_my_password(
        session, ctx, read_refresh_cookie(request), get_device_info(request), data
    )
    return _session_response(response, issued)


@router.get("/sessions", response_model=SuccessResponse[list[SessionOut]])
async def list_my_sessions(
    ctx: CurrentContext, request: Request, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[SessionOut]]:
    sessions = await sessions_service.list_my_sessions(session, ctx, read_refresh_cookie(request))
    return SuccessResponse(data=sessions)


# Declared before /sessions/{session_id}, so "end-others" is never read as an id
@router.post("/sessions/end-others", response_model=SuccessResponse[EndOthersOut])
async def end_other_sessions(
    ctx: CurrentContext, request: Request, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[EndOthersOut]:
    ended = await sessions_service.end_other_sessions(session, ctx, read_refresh_cookie(request))
    return SuccessResponse(data=EndOthersOut(ended=ended))


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def end_session(
    session_id: uuid.UUID,
    ctx: CurrentContext,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> Response:
    await sessions_service.end_session(session, ctx, read_refresh_cookie(request), session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def get_cnpj_http_client() -> AsyncIterator[httpx.AsyncClient]:
    settings = get_settings()
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(settings.CNPJ_LOOKUP_TIMEOUT_SECONDS)
    ) as client:
        yield client


@router.post("/cnpj-lookup", response_model=SuccessResponse[CnpjLookupOut])
async def cnpj_lookup(
    payload: CnpjLookupRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
    client: httpx.AsyncClient = Depends(get_cnpj_http_client),
) -> SuccessResponse[CnpjLookupOut]:
    """Public: no login nor cookie. Always 200 with a status (Auth 19 D1)."""
    result = await cnpj_lookup_service.lookup_cnpj(
        session, client, ip=get_client_ip(request) or "unknown", cnpj=payload.cnpj
    )
    return SuccessResponse(data=result)


def _login_session_response(
    response: Response, issued: IssuedSession
) -> SuccessResponse[LoginSessionResponse]:
    """Session at the end of a login or of the password step (Spec 14): AuthResponse + next_step."""
    set_refresh_cookie(
        response,
        issued.refresh_token,
        persistent=issued.persistent,
        expires_at=issued.refresh_expires_at,
    )
    return SuccessResponse(data=LoginSessionResponse(**issued.auth.model_dump()))


@router.post("/login", response_model=SuccessResponse[LoginResponse])
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[LoginResponse]:
    result = await service.login(
        session, data, get_device_info(request), read_refresh_cookie(request)
    )
    if isinstance(result, IssuedSession):
        return _login_session_response(response, result)
    # Temporary password pending: the step token only, never a cookie
    return SuccessResponse(data=result)


@router.post("/change-password", response_model=SuccessResponse[LoginSessionResponse])
async def change_password(
    data: ChangePasswordRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[LoginSessionResponse]:
    """No Origin check: the credential is the step token in the body, not a cookie (Spec 14 §6.3)."""
    issued = await service.change_password(session, data, get_device_info(request))
    return _login_session_response(response, issued)


@router.post(
    "/refresh",
    response_model=SuccessResponse[AuthResponse],
    dependencies=[Depends(verify_origin)],
)
async def refresh(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AuthResponse] | JSONResponse:
    try:
        issued = await service.refresh(
            session,
            read_refresh_cookie(request),
            get_device_info(request),
            get_client_ip(request),
        )
    except AppError as exc:
        # The global handler builds a new response, so a cookie deleted on the
        # injected `response` would be lost: build the error response here.
        error_response = await app_error_handler(request, exc)
        if exc.code == "SESSION_INVALID":
            clear_refresh_cookie(error_response)
        return error_response
    return _session_response(response, issued)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_origin)],
)
async def logout(request: Request, session: AsyncSession = Depends(get_db)) -> Response:
    """Ends the session of this device. No access token needed: it may already be expired."""
    await service.logout(session, read_refresh_cookie(request))
    # The response is built here so the cookie removal is guaranteed to be in it
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(response)
    return response
