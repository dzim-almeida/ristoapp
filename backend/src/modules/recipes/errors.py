# Error codes of the recipes module. Codes are stable (the frontend relies on them);
# messages are shown to the end user, hence PT-BR. Category codes are the same as the
# inventory's, on the module's own routes (Tech-spec 01 D1).
from fastapi import status

from src.core.errors import AppError, ConflictError, NotFoundError
from src.modules.recipes.constants import CATEGORY_LIMIT_PER_COMPANY, MAX_SUB_RECIPE_LEVELS


def _unprocessable(code: str, message: str, field: str) -> AppError:
    # Business rule tied to one form field (api-contract §5.3), as the inventory's
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code=code, message=message, field=field
    )


# --- categories (Tech-spec 01) ----------------------------------------------------------------


def category_not_found() -> AppError:
    # Also for a category of another company: nothing about it is revealed
    return NotFoundError(code="CATEGORY_NOT_FOUND", message="Categoria não encontrada.")


def category_already_exists(*, inactive: bool) -> AppError:
    message = (
        "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias."
        if inactive
        else "Já existe uma categoria com este nome."
    )
    return ConflictError(code="CATEGORY_ALREADY_EXISTS", message=message, field="name")


def category_limit_reached() -> AppError:
    return ConflictError(
        code="CATEGORY_LIMIT_REACHED",
        message=(
            f"Limite de {CATEGORY_LIMIT_PER_COMPANY} categorias atingido. "
            "Exclua ou reaproveite uma categoria existente."
        ),
    )


def category_in_use() -> AppError:
    return ConflictError(
        code="CATEGORY_IN_USE",
        message="Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a.",
    )


def category_inactive() -> AppError:
    return _unprocessable(
        "CATEGORY_INACTIVE", "Esta categoria está inativa. Escolha outra ou reative-a.", "category_id"
    )


# --- recipe tree (Tech-spec 02) ---------------------------------------------------------------


def circular_reference(path: str, index: int) -> AppError:
    # path: "Molho A → Base B → Molho A" (tech-spec decision 15)
    return _unprocessable(
        "CIRCULAR_REFERENCE", f"Referência circular: {path}.", f"items.{index}.inventory_item_id"
    )


def max_depth_exceeded() -> AppError:
    return _unprocessable(
        "MAX_DEPTH_EXCEEDED",
        f"A composição passa do limite de {MAX_SUB_RECIPE_LEVELS} níveis de sub-receitas.",
        "items",
    )
