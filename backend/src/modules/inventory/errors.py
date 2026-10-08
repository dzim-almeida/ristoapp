# Error codes of the inventory module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from fastapi import status

from src.core.errors import AppError, ConflictError, NotFoundError
from src.modules.inventory.constants import CATEGORY_LIMIT_PER_COMPANY

def _unprocessable(code: str, message: str, field: str) -> AppError:
    # Business rule tied to one form field (api-contract §5.3), as auth's password_reused
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code=code, message=message, field=field
    )


# --- categories (Inventory 01) ----------------------------------------------------------------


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
        message="Esta categoria tem insumos vinculados e não pode ser excluída. Inative-a.",
    )


def category_not_found_for_item() -> AppError:
    # Same code as the category routes, attached to the field of the item form
    return NotFoundError(code="CATEGORY_NOT_FOUND", message="Categoria não encontrada.", field="category_id")


def category_inactive() -> AppError:
    return _unprocessable(
        "CATEGORY_INACTIVE", "Esta categoria está inativa. Escolha outra ou reative-a.", "category_id"
    )


# --- items (Inventory 02) ---------------------------------------------------------------------


def item_not_found() -> AppError:
    # Also for an item of another company
    return NotFoundError(code="ITEM_NOT_FOUND", message="Insumo não encontrado.")


def item_already_exists(*, inactive: bool) -> AppError:
    message = (
        "Já existe um insumo inativo com este nome. Reative-o em vez de cadastrar outro."
        if inactive
        else "Já existe um insumo com este nome."
    )
    return ConflictError(code="ITEM_ALREADY_EXISTS", message=message, field="name")


def sku_already_exists() -> AppError:
    return ConflictError(
        code="SKU_ALREADY_EXISTS", message="Este SKU já está em uso em outro insumo.", field="sku"
    )


def unit_not_allowed(field: str) -> AppError:
    return _unprocessable(
        "UNIT_NOT_ALLOWED", "Esta unidade não combina com a unidade de medida do insumo.", field
    )


def initial_cost_required() -> AppError:
    return _unprocessable("INITIAL_COST_REQUIRED", "Informe o custo do estoque inicial.", "initial_cost")
