# Error codes of the settings module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from fastapi import status

from src.core.errors import AppError, NotFoundError

RANGE_MESSAGES = {
    "cmv_alert_above": "O alerta de CMV precisa ser maior que o limite rentável.",
    "margin_target_above": "A meta de margem precisa ser maior que o limite crítico.",
}


def invalid_parameter_ranges(field: str) -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="INVALID_PARAMETER_RANGES",
        message=RANGE_MESSAGES[field],
        field=field,
    )


def company_not_found() -> AppError:
    # Inactive company with a token still valid (up to 15 min): nothing to read or edit
    return NotFoundError(code="COMPANY_NOT_FOUND", message="Empresa não encontrada.")


def notification_not_found() -> AppError:
    # Another user's notice or an unknown id: the same answer (no enumeration)
    return NotFoundError(code="NOTIFICATION_NOT_FOUND", message="Notificação não encontrada.")


def notification_mandatory(field: str) -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="NOTIFICATION_MANDATORY",
        message="Este alerta é obrigatório e não pode ser desligado.",
        field=field,
    )
