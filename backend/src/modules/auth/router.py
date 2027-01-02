from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.email import EmailSender, get_email_sender
from src.core.errors import AppError, app_error_handler
from src.core.schemas import SuccessResponse
from src.modules.auth import emails, service
from src.modules.auth.constants import PASSWORD_RESET_CODE_TTL_MINUTES, USER_AGENT_MAX_LENGTH
from src.modules.auth.dependencies import CurrentContext, verify_origin
from src.modules.auth.schema import (
    AuthResponse,
    ChangeOwnPasswordRequest,
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    LoginSessionResponse,
    PasswordResetCompletedOut,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    PasswordResetRequestedOut,
    PasswordResetVerifiedOut,
    PasswordResetVerifyRequest,
    RegisterRequest,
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
        session,
        data,
        get_device_info(request),
        read_refresh_cookie(request),
        get_client_ip(request),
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


@router.post(
    "/me/password",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_origin)],
)
async def change_own_password(
    data: ChangeOwnPasswordRequest,
    ctx: CurrentContext,
    request: Request,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> Response:
    """Origin check: the route reads the refresh cookie to keep the current session (L14)."""
    changed = await service.change_own_password(session, ctx, data, read_refresh_cookie(request))
    if changed.notify:
        background.add_task(
            emails.send_auth_email,
            sender,
            emails.password_changed_email(to=changed.email, name=changed.name, changed_at=changed.changed_at),
            user_id=changed.user_id,
            failure_event="password_changed_notice_failed",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/password-reset/request", response_model=SuccessResponse[PasswordResetRequestedOut])
async def request_password_reset(
    data: PasswordResetRequest,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> SuccessResponse[PasswordResetRequestedOut]:
    """Same answer for every e-mail (agreement 2.2). The code leaves after the commit."""
    issued = await service.request_password_reset(session, data)
    if issued is not None:
        background.add_task(
            emails.send_auth_email,
            sender,
            emails.password_reset_code_email(to=issued.email, name=issued.name, code=issued.code),
            user_id=issued.user_id,
            failure_event="password_reset_email_failed",
        )
    return SuccessResponse(data=PasswordResetRequestedOut(expires_in=PASSWORD_RESET_CODE_TTL_MINUTES * 60))


@router.post("/password-reset/verify", response_model=SuccessResponse[PasswordResetVerifiedOut])
async def verify_password_reset(
    data: PasswordResetVerifyRequest, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PasswordResetVerifiedOut]:
    return SuccessResponse(data=await service.verify_password_reset(session, data))


@router.post("/password-reset/confirm", response_model=SuccessResponse[PasswordResetCompletedOut])
async def confirm_password_reset(
    data: PasswordResetConfirmRequest,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> SuccessResponse[PasswordResetCompletedOut]:
    completed = await service.confirm_password_reset(session, data)
    background.add_task(
        emails.send_auth_email,
        sender,
        emails.password_changed_email(to=completed.email, name=completed.name, changed_at=completed.changed_at),
        user_id=completed.user_id,
        failure_event="password_changed_notice_failed",
    )
    return SuccessResponse(data=PasswordResetCompletedOut(email=completed.email))
