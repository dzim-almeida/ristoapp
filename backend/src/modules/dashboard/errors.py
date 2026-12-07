"""Error factories of the dashboard module (dashboard agreement §4)."""

from fastapi import status

from src.core.errors import AppError


def cycle_not_found(field: str = "cycle") -> AppError:
    return AppError(
        status_code=status.HTTP_404_NOT_FOUND,
        code="DASHBOARD_CYCLE_NOT_FOUND",
        message="Esse ciclo não está entre os últimos 8 fechados.",
        field=field,
    )
