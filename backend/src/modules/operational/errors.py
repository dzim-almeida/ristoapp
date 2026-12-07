# Error codes of the operational module (agreement §4). Codes are stable (the frontend relies
# on them); messages are shown to the end user, hence PT-BR.
from datetime import datetime

from fastapi import status

from src.core.errors import AppError, BadRequestError, ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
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


# --- PIN (Operational 02; agreement §4) ----------------------------------------------------------


def invalid_pin(remaining_attempts: int) -> AppError:
    return AppError(
        status_code=status.HTTP_403_FORBIDDEN,
        code="INVALID_PIN",
        message="PIN incorreto.",
        field="pin",
        details=[ErrorDetail(field="remaining_attempts", message=str(remaining_attempts))],
    )


def operator_blocked(until: datetime) -> AppError:
    return AppError(
        status_code=_LOCKED,
        code="OPERATOR_BLOCKED",
        message="PIN bloqueado por excesso de tentativas. Aguarde ou troque o PIN na sua conta.",
        details=_locked_until(until),
    )


def device_blocked(until: datetime) -> AppError:
    return AppError(
        status_code=_LOCKED,
        code="DEVICE_BLOCKED",
        message="As confirmações com PIN deste aparelho estão bloqueadas por excesso de erros.",
        details=_locked_until(until),
    )


def pin_not_set() -> AppError:
    return ForbiddenError(code="PIN_NOT_SET", message="Este cozinheiro ainda não cadastrou o PIN na conta pessoal.")


def operator_not_allowed() -> AppError:
    # Inactive, not a cook, or of another company: one answer, nothing leaks (decision 23)
    return ForbiddenError(code="OPERATOR_NOT_ALLOWED", message="Este cozinheiro não pode operar neste aparelho.")


def pin_only_for_cooks() -> AppError:
    return ForbiddenError(code="OPERATOR_NOT_ALLOWED", message="Só cozinheiros cadastram PIN.")


def invalid_password() -> AppError:
    # Same code as the reauthentication of the inventory (Auth 16). Never 401: the frontend
    # reads 401 as an expired session
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code="INVALID_PASSWORD", message="Senha incorreta.", field="password"
    )


# --- device batch of labels (Operational 09) ----------------------------------------------------


def label_batch_refused(index: int, error: AppError) -> AppError:
    """The error of the refused operation, pointing at it: nothing of the batch was written."""
    return AppError(
        status_code=error.status_code,
        code=error.code,
        message=error.message,
        field=error.field,
        details=[ErrorDetail(field=f"operations.{index}", message=error.message), *error.details],
        headers=error.headers,
    )


def typed_code_admin_only() -> AppError:
    # Decision 168: only the admin types a label or lot code, and a device is never an admin
    return ForbiddenError(code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso.")
