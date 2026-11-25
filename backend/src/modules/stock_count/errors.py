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
