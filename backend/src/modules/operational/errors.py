# Error codes of the operational module (agreement §4). Codes are stable (the frontend relies
# on them); messages are shown to the end user, hence PT-BR.
from datetime import datetime

from fastapi import status

from src.core.errors import AppError, BadRequestError, ConflictError, NotFoundError, UnauthorizedError
from src.core.schemas import ErrorDetail

_LOCKED = status.HTTP_423_LOCKED


def _locked_until(moment: datetime) -> list[ErrorDetail]:
    # The envelope carries details as field/message pairs: the frontend reads it as fields.locked_until
    return [ErrorDetail(field="locked_until", message=moment.isoformat())]


# --- devices (Operational 01) ------------------------------------------------------------------


def device_not_found() -> AppError:
    # Also for a device of another company
    return NotFoundError(code="DEVICE_NOT_FOUND", message="Dispositivo não encontrado.")


def device_name_taken() -> AppError:
    return ConflictError(
        code="DEVICE_NAME_TAKEN", message="Já existe um dispositivo ativo com este nome.", field="name"
    )


def device_already_revoked() -> AppError:
    return ConflictError(code="DEVICE_ALREADY_REVOKED", message="Este dispositivo já está desativado.")


def invalid_pairing_code() -> AppError:
    # One message for unknown, expired, used and invalidated codes (decision 4)
    return BadRequestError(code="INVALID_PAIRING_CODE", message="Código inválido ou expirado.", field="code")


def pairing_blocked(until: datetime) -> AppError:
    return AppError(
        status_code=_LOCKED,
        code="PAIRING_BLOCKED",
        message="Muitas tentativas de pareamento. Aguarde alguns minutos e tente de novo.",
        details=_locked_until(until),
    )


def device_not_paired() -> AppError:
    return UnauthorizedError(code="DEVICE_NOT_PAIRED", message="Este aparelho não está pareado.")


def device_revoked() -> AppError:
    return UnauthorizedError(code="DEVICE_REVOKED", message="Este dispositivo foi desativado pelo administrador.")
