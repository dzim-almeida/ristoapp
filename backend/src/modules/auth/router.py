from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.auth import service
from src.modules.auth.constants import USER_AGENT_MAX_LENGTH
from src.modules.auth.schema import AuthResponse, LoginRequest, RegisterRequest
from src.modules.auth.security.cookies import read_refresh_cookie, set_refresh_cookie
from src.modules.auth.service import IssuedSession

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def get_device_info(request: Request) -> str | None:
    user_agent = request.headers.get("user-agent")
    return user_agent[:USER_AGENT_MAX_LENGTH] if user_agent else None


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


@router.post("/login", response_model=SuccessResponse[AuthResponse])
async def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AuthResponse]:
    issued = await service.login(
        session, data, get_device_info(request), read_refresh_cookie(request)
    )
    return _session_response(response, issued)
