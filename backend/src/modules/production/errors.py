# Error codes of the production module. Codes are stable (the frontend relies on them);
# messages are shown to the end user, hence PT-BR.
from fastapi import status

from src.core.errors import AppError, ConflictError, NotFoundError
from src.core.schemas import ErrorDetail


def _line_field(index: int) -> str:
    # The line of the selection (Production 01 §4)
    return f"lines.{index}.recipe_id"


def _unprocessable(code: str, message: str, field: str) -> AppError:
    return AppError(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code=code, message=message, field=field)


# --- selection (Production 01) ----------------------------------------------------------------


def duplicate_recipe(index: int) -> AppError:
    return _unprocessable(
        "DUPLICATE_RECIPE", "Esta ficha já está na seleção. Ajuste a quantidade dela.", _line_field(index)
    )


def recipe_not_found(index: int) -> AppError:
    # Also for a recipe of another company
    return NotFoundError(code="RECIPE_NOT_FOUND", message="Ficha técnica não encontrada.", field=_line_field(index))


def recipe_not_sub_recipe(index: int) -> AppError:
    return _unprocessable("RECIPE_NOT_SUB_RECIPE", "Só sub-receitas abrem ordem de produção.", _line_field(index))


def recipe_inactive(index: int) -> AppError:
    return _unprocessable("RECIPE_INACTIVE", "Esta ficha técnica está inativa.", _line_field(index))


# --- closing (Production 02) ------------------------------------------------------------------


def order_not_found() -> AppError:
    # Also for an order of another company
    return NotFoundError(code="ORDER_NOT_FOUND", message="Ordem de produção não encontrada.")


def order_not_pending() -> AppError:
    return ConflictError(code="ORDER_NOT_PENDING", message="Esta ordem de produção já foi concluída ou cancelada.")


def order_has_label_uses(labels: list[str]) -> AppError:
    """One detail per label read and not given back: "OP-2026-084 · Porção 3 de 10" (count decision 92)."""
    return ConflictError(
        code="ORDER_HAS_LABEL_USES",
        message="Devolva as etiquetas lidas nesta ordem antes de cancelar.",
        details=[ErrorDetail(field="label_uses", message=label) for label in labels],
    )


def expiry_alert_not_found() -> AppError:
    return NotFoundError(code="EXPIRY_ALERT_NOT_FOUND", message="Aviso não encontrado.")


# --- shelf life and lot (Production 07) -------------------------------------------


def recipe_without_shelf_life(index: int) -> AppError:
    return _unprocessable(
        "RECIPE_WITHOUT_SHELF_LIFE",
        "Cadastre a validade na ficha técnica para abrir esta produção (admin ou estoquista).",
        _line_field(index),
    )


def recipe_without_shelf_life_on_completion() -> AppError:
    # An order opened before the lots whose recipe still has no shelf life (decision 57)
    return ConflictError(
        code="RECIPE_WITHOUT_SHELF_LIFE",
        message="Cadastre a validade na ficha técnica para concluir esta produção.",
    )


def conservation_mode_not_allowed() -> AppError:
    return _unprocessable(
        "CONSERVATION_MODE_NOT_ALLOWED", "Este modo não está na ficha desta ordem.", "conservation_mode_id"
    )


def portion_unit_not_compatible(units: str) -> AppError:
    return _unprocessable(
        "PORTION_UNIT_NOT_COMPATIBLE", f"Use uma medida da mesma grandeza ({units}).", "portioning.portion_unit"
    )


def portioning_exceeds_yield(count: int, portion: str, actual: str) -> AppError:
    noun = "porção" if count == 1 else "porções"
    return _unprocessable(
        "PORTIONING_EXCEEDS_YIELD",
        f"{count} {noun} de {portion} passam do rendimento de {actual}.",
        "portioning.portion_count",
    )


def label_limit_exceeded(limit: int) -> AppError:
    return _unprocessable(
        "LABEL_LIMIT_EXCEEDED", f"No máximo {limit} etiquetas por produção.", "portioning.portion_count"
    )
