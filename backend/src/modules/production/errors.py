# Error codes of the production module. Codes are stable (the frontend relies on them);
# messages are shown to the end user, hence PT-BR.
import uuid
from collections.abc import Mapping

from fastapi import status

from src.core.errors import AppError, ConflictError, NotFoundError
from src.core.schemas import ErrorDetail
from src.modules.inventory.public import StockItemInfo, StockShortage, format_quantity, to_display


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


def _shortage_details(
    shortages: list[StockShortage], items: Mapping[uuid.UUID, StockItemInfo], available_label: str
) -> list[ErrorDetail]:
    """One detail per item, by name: "Tomate Italiano: necessário 45 kg, livre 40 kg."."""
    details = []
    for shortage in sorted(shortages, key=lambda s: items[s.item_id].name):
        item = items[shortage.item_id]
        required = format_quantity(to_display(shortage.required, item.unit), item.unit)
        available = format_quantity(to_display(max(shortage.available, 0), item.unit), item.unit)
        message = f"{item.name}: necessário {required}, {available_label} {available}."
        details.append(ErrorDetail(field=str(item.id), message=message))
    return details


def insufficient_free_stock(shortages: list[StockShortage], items: Mapping[uuid.UUID, StockItemInfo]) -> AppError:
    return ConflictError(
        code="INSUFFICIENT_FREE_STOCK",
        message="Saldo livre insuficiente para abrir a produção.",
        details=_shortage_details(shortages, items, "livre"),
    )


# --- closing (Production 02) ------------------------------------------------------------------


def order_not_found() -> AppError:
    # Also for an order of another company
    return NotFoundError(code="ORDER_NOT_FOUND", message="Ordem de produção não encontrada.")


def order_not_pending() -> AppError:
    return ConflictError(code="ORDER_NOT_PENDING", message="Esta ordem de produção já foi concluída ou cancelada.")


_INSUFFICIENT_STOCK_MESSAGES = {
    "completion": "Saldo insuficiente para concluir a produção.",
    "loss": "Saldo insuficiente para registrar a perda.",
}


def insufficient_stock(
    shortages: list[StockShortage], items: Mapping[uuid.UUID, StockItemInfo], *, action: str
) -> AppError:
    """Same code as the inventory's, with the same meaning: the physical balance is short."""
    return ConflictError(
        code="INSUFFICIENT_STOCK",
        message=_INSUFFICIENT_STOCK_MESSAGES[action],
        details=_shortage_details(shortages, items, "saldo"),
    )


# --- shelf life, lot and separation (Production 07) -------------------------------------------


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


def separated_stock_insufficient(
    shortages: list[StockShortage], items: Mapping[uuid.UUID, StockItemInfo]
) -> AppError:
    """One detail per semi-prepared item: "Caldo de Frango: faltam 1 L separados" (decision 59)."""
    details = []
    for shortage in sorted(shortages, key=lambda s: items[s.item_id].name):
        item = items[shortage.item_id]
        lack = format_quantity(to_display(shortage.required - max(shortage.available, 0), item.unit), item.unit)
        details.append(ErrorDetail(field=str(item.id), message=f"{item.name}: faltam {lack} separados"))
    return ConflictError(
        code="SEPARATED_STOCK_INSUFFICIENT", message="Separe os semi-preparados antes de concluir.", details=details
    )
