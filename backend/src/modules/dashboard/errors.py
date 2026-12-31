"""Errors of the dashboard module (Dashboard 01 §4.3)."""

from src.core.errors import AppError, NotFoundError


def period_invalid(field: str) -> AppError:
    return AppError(status_code=422, code="PERIOD_INVALID", message="Escolha um período válido.", field=field)


def period_count_not_found() -> AppError:
    return NotFoundError(code="PERIOD_COUNT_NOT_FOUND", message="Contagem não encontrada.")
