"""Application errors and global handlers that render the error envelope (Spec CORE-01)."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.core.schemas import ErrorBody, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)

VALIDATION_ERROR_MESSAGE = "Verifique os campos destacados."
INTERNAL_ERROR_MESSAGE = "Ocorreu um erro inesperado. Tente novamente."
PYDANTIC_VALUE_ERROR_PREFIX = "Value error, "

# code and message for HTTP errors raised by the framework (unknown route, wrong method...)
HTTP_ERRORS: dict[int, tuple[str, str]] = {
    status.HTTP_404_NOT_FOUND: ("NOT_FOUND", "Recurso não encontrado."),
    status.HTTP_405_METHOD_NOT_ALLOWED: ("METHOD_NOT_ALLOWED", "Método não permitido."),
}
DEFAULT_HTTP_ERROR = ("HTTP_ERROR", "Não foi possível processar a requisição.")


class AppError(Exception):
    """Business error with a stable `code`, rendered as the error envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        field: str | None = None,
        details: list[ErrorDetail] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.field = field
        self.details = details or []
        self.headers = headers


class _DefaultAppError(AppError):
    """AppError with a fixed status and overridable default code and message."""

    status_code_default: int
    code_default: str
    message_default: str

    def __init__(
        self,
        *,
        code: str | None = None,
        message: str | None = None,
        field: str | None = None,
        details: list[ErrorDetail] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(
            self.status_code_default,
            code or self.code_default,
            message or self.message_default,
            field=field,
            details=details,
            headers=headers,
        )


class BadRequestError(_DefaultAppError):
    status_code_default = status.HTTP_400_BAD_REQUEST
    code_default = "BAD_REQUEST"
    message_default = "Requisição inválida."


class UnauthorizedError(_DefaultAppError):
    status_code_default = status.HTTP_401_UNAUTHORIZED
    code_default = "UNAUTHORIZED"
    message_default = "Autenticação necessária."


class ForbiddenError(_DefaultAppError):
    status_code_default = status.HTTP_403_FORBIDDEN
    code_default = "FORBIDDEN"
    message_default = "Você não tem permissão para esta ação."


class NotFoundError(_DefaultAppError):
    status_code_default = status.HTTP_404_NOT_FOUND
    code_default = "NOT_FOUND"
    message_default = "Recurso não encontrado."


class ConflictError(_DefaultAppError):
    status_code_default = status.HTTP_409_CONFLICT
    code_default = "CONFLICT"
    message_default = "O recurso entra em conflito com o estado atual."


def _error_response(
    status_code: int,
    body: ErrorBody,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(error=body).model_dump(mode="json"),
        headers=headers,
    )


def _validation_detail(error: dict[str, Any]) -> ErrorDetail:
    # loc starts with the source ("body", "query", "path"...); the rest is the field path
    path = [str(part) for part in error.get("loc", ())[1:]]
    field = ".".join(path) if path and error.get("type") != "json_invalid" else None
    message = str(error.get("msg", "")).removeprefix(PYDANTIC_VALUE_ERROR_PREFIX)
    return ErrorDetail(field=field, message=message)


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    body = ErrorBody(code=exc.code, message=exc.message, field=exc.field, details=exc.details)
    return _error_response(exc.status_code, body, exc.headers)


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    body = ErrorBody(
        code="VALIDATION_ERROR",
        message=VALIDATION_ERROR_MESSAGE,
        details=[_validation_detail(error) for error in exc.errors()],
    )
    return _error_response(status.HTTP_422_UNPROCESSABLE_CONTENT, body)


async def http_exception_handler(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code, message = HTTP_ERRORS.get(exc.status_code, DEFAULT_HTTP_ERROR)
    return _error_response(exc.status_code, ErrorBody(code=code, message=message), exc.headers)


async def unhandled_exception_handler(request: Request, _: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    body = ErrorBody(code="INTERNAL_ERROR", message=INTERNAL_ERROR_MESSAGE)
    # This handler runs outside the app middlewares, so the no-store rule for
    # auth routes (main.py) never reaches it. A 500 is never worth caching anyway.
    return _error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR, body, headers={"Cache-Control": "no-store"}
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
