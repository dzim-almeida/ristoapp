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
