# Error codes of the recipes module. Codes are stable (the frontend relies on them);
# messages are shown to the end user, hence PT-BR. Category codes are the same as the
# inventory's, on the module's own routes (Tech-spec 01 D1).
from src.core.errors import AppError, ConflictError, NotFoundError
from src.modules.recipes.constants import CATEGORY_LIMIT_PER_COMPANY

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
