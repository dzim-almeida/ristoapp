# Error codes of the stock count module. Codes are stable (the frontend relies on them); messages
# are shown to the end user, hence PT-BR. Each factory arrives with the spec that uses it
# (Stock-Count 01 §6.5).
from fastapi import status

from src.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError  # noqa: F401
from src.core.schemas import ErrorDetail


def _unprocessable(code: str, message: str, field: str | None = None, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code=code, message=message, field=field, details=details
    )
