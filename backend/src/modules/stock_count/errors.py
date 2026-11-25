# Error codes of the stock count module. Codes are stable (the frontend relies on them); messages
# are shown to the end user, hence PT-BR. Each factory arrives with the spec that uses it
# (Stock-Count 01 §6.5).
from fastapi import status

from src.core.errors import VALIDATION_ERROR_MESSAGE, AppError, ConflictError, ForbiddenError, NotFoundError  # noqa: F401
from src.core.schemas import ErrorDetail


def _unprocessable(code: str, message: str, field: str | None = None, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code=code, message=message, field=field, details=details
    )


# --- groups (Stock-Count 02) ------------------------------------------------------------------


def group_not_found() -> AppError:
    return NotFoundError(code="GROUP_NOT_FOUND", message="Grupo não encontrado.")


def group_name_taken() -> AppError:
    return ConflictError(
        code="GROUP_NAME_TAKEN", message="Já existe um grupo com este nome. Escolha outro nome.", field="name"
    )


def group_limit_reached() -> AppError:
    return _unprocessable(
        "GROUP_LIMIT_REACHED", "Você chegou ao limite de 200 grupos. Inative ou reaproveite um existente."
    )


def group_item_duplicated() -> AppError:
    return _unprocessable("GROUP_ITEM_DUPLICATED", "Há insumos repetidos no grupo.", "item_ids")


def group_item_not_found() -> AppError:
    return _unprocessable("GROUP_ITEM_NOT_FOUND", "Algum insumo escolhido não existe mais.", "item_ids")


def group_item_inactive(name: str) -> AppError:
    return _unprocessable("GROUP_ITEM_INACTIVE", f"Insumo inativo: remova {name} para salvar.", "item_ids")


# --- routines and schedule (Stock-Count 03) ---------------------------------------------------


def calendar_invalid(field: str) -> AppError:
    """The calendar resulting from a PATCH does not match its frequency: the same answer as the
    schema would give (VALIDATION_ERROR)."""
    return _unprocessable(
        "VALIDATION_ERROR",
        VALIDATION_ERROR_MESSAGE,
        details=[ErrorDetail(field=field, message="Does not match the frequency.")],
    )


def routine_not_found() -> AppError:
    return NotFoundError(code="ROUTINE_NOT_FOUND", message="Rotina não encontrada.")


def routine_name_taken() -> AppError:
    return ConflictError(
        code="ROUTINE_NAME_TAKEN", message="Já existe uma rotina com este nome. Escolha outro nome.", field="name"
    )


def routine_modality_locked() -> AppError:
    return ConflictError(
        code="ROUTINE_MODALITY_LOCKED",
        message="Esta rotina já iniciou contagens. A modalidade não muda depois disso.",
        field="modality",
    )


def routine_responsible_invalid() -> AppError:
    return _unprocessable(
        "ROUTINE_RESPONSIBLE_INVALID",
        "Escolha um responsável ativo (administrador ou estoquista).",
        "default_responsible_id",
    )


def routine_group_invalid() -> AppError:
    return _unprocessable("ROUTINE_GROUP_INVALID", "Algum grupo escolhido não existe ou está inativo.", "group_ids")


def routine_no_active_groups(field: str | None = "group_ids") -> AppError:
    return _unprocessable(
        "ROUTINE_NO_ACTIVE_GROUPS", "Adicione ao menos um grupo ativo com insumos para salvar a rotina.", field
    )


def schedule_range_invalid() -> AppError:
    return _unprocessable(
        "SCHEDULE_RANGE_INVALID",
        "Escolha um período de até 31 dias, entre 90 dias atrás e 30 dias à frente.",
        "date_from",
    )
