"""Error factories of the dashboard module (dashboard agreement §4)."""

from fastapi import status

from src.core.errors import AppError


def period_invalid(field: str) -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="DASHBOARD_PERIOD_INVALID",
        message="Escolha um período de até 366 dias, que não termine depois de hoje.",
        field=field,
    )
