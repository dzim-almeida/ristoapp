# Error codes of the purchasing module. Codes are stable (the frontend relies on them);
# messages are shown to the end user, hence PT-BR. Factories enter with the specs that use them.
from fastapi import status

from src.core.errors import VALIDATION_ERROR_MESSAGE, AppError, ConflictError, ForbiddenError, NotFoundError
from src.core.schemas import ErrorDetail


def _unprocessable(code: str, message: str, field: str) -> AppError:
    # Business rule tied to one form field (api-contract §5.3)
    return AppError(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, code=code, message=message, field=field)


def forbidden_role() -> AppError:
    """A role rule that depends on the state (Purchasing 04: cancel the receipt of a received item).
    Same meaning, same code as the auth one (api-contract.md §5.2)."""
    return ForbiddenError(code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso.")


# --- purchase (Purchasing 02 §4) ----------------------------------------------------------------


def purchase_not_found() -> AppError:
    # Also for a purchase of another company
    return NotFoundError(code="PURCHASE_NOT_FOUND", message="Compra não encontrada.")


def purchase_not_draft() -> AppError:
    return ConflictError(code="PURCHASE_NOT_DRAFT", message="Só rascunhos podem ser editados ou confirmados.")


def purchase_is_draft() -> AppError:
    return ConflictError(code="PURCHASE_IS_DRAFT", message="Rascunhos não são cancelados. Descarte o rascunho.")


def purchase_changed() -> AppError:
    return ConflictError(
        code="PURCHASE_CHANGED",
        message="Esta compra foi alterada por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças.",
    )


def purchase_empty() -> AppError:
    return ConflictError(code="PURCHASE_EMPTY", message="Inclua ao menos um insumo antes de confirmar a compra.")


def purchase_has_receipts() -> AppError:
    return ConflictError(
        code="PURCHASE_HAS_RECEIPTS",
        message="Esta compra tem insumos recebidos. Estorne os recebimentos antes de cancelar.",
    )


def purchase_not_completed() -> AppError:
    return ConflictError(
        code="PURCHASE_NOT_COMPLETED", message="A análise de preços fica disponível quando a compra é concluída."
    )


def purchase_already_cancelled() -> AppError:
    return ConflictError(code="PURCHASE_ALREADY_CANCELLED", message="Esta compra já foi cancelada.")


# --- lines (Purchasing 02 §4.8): the codes and texts of the inventory, tied to `items.{i}.{field}` ------


def _line(index: int, name: str) -> str:
    return f"items.{index}.{name}"


def item_not_found(index: int) -> AppError:
    # Also for an item of another company
    return NotFoundError(code="ITEM_NOT_FOUND", message="Insumo não encontrado.", field=_line(index, "item_id"))


def semi_prepared_purchase_not_allowed(index: int) -> AppError:
    return ConflictError(
        code="SEMI_PREPARED_PURCHASE_NOT_ALLOWED",
        message="Insumos produzidos não recebem entrada por compra.",
        field=_line(index, "item_id"),
    )


def item_inactive(index: int) -> AppError:
    return ConflictError(
        code="ITEM_INACTIVE", message="Este insumo está inativo. Reative-o antes de continuar.", field=_line(index, "item_id")
    )


def unit_not_allowed(index: int) -> AppError:
    return _unprocessable(
        "UNIT_NOT_ALLOWED", "Esta unidade não combina com a unidade de medida do insumo.", _line(index, "unit")
    )


def package_not_found(index: int) -> AppError:
    # Also for a package of another item or company
    return NotFoundError(
        code="PACKAGE_NOT_FOUND", message="Embalagem não encontrada.", field=_line(index, "package_id")
    )


def package_inactive(index: int) -> AppError:
    return ConflictError(
        code="PACKAGE_INACTIVE",
        message="Esta embalagem está inativa. Escolha outra ou reative-a no cadastro do insumo.",
        field=_line(index, "package_id"),
    )


def supplier_not_linked(index: int) -> AppError:
    return _unprocessable(
        "SUPPLIER_NOT_LINKED",
        "Este fornecedor não está vinculado ao insumo. Vincule-o no detalhe do insumo ou no fornecedor.",
        _line(index, "supplier_id"),
    )


def supplier_inactive(index: int) -> AppError:
    return ConflictError(
        code="SUPPLIER_INACTIVE",
        message="Este fornecedor está inativo. Reative-o antes de continuar.",
        field=_line(index, "supplier_id"),
    )


# --- receipts (Purchasing 04 §4.5) ----------------------------------------------------------------


def purchase_item_not_found() -> AppError:
    # Also for a line of another purchase or company
    return NotFoundError(code="PURCHASE_ITEM_NOT_FOUND", message="Insumo da compra não encontrado.")


def purchase_not_placed() -> AppError:
    return ConflictError(code="PURCHASE_NOT_PLACED", message="Esta compra não está aguardando recebimento.")


def delivery_items_mismatch() -> AppError:
    return ConflictError(
        code="DELIVERY_ITEMS_MISMATCH",
        message="Os insumos pendentes deste fornecedor mudaram. Recarregue a compra e confira a entrega.",
    )


def delivery_empty() -> AppError:
    return _unprocessable(
        "DELIVERY_EMPTY", "Marque ao menos um insumo como recebido. Se nada chegou, não registre a entrega.", "received"
    )


def purchase_item_cancelled() -> AppError:
    return ConflictError(code="PURCHASE_ITEM_CANCELLED", message="O recebimento deste insumo foi cancelado.")


def item_not_received() -> AppError:
    return ConflictError(code="ITEM_NOT_RECEIVED", message="Este insumo ainda não foi recebido.")


def invalid_password() -> AppError:
    # Never 401: the frontend reads 401 as an expired session (inventory decision 28)
    return _unprocessable("INVALID_PASSWORD", "Senha incorreta.", "password")


# --- purchase lists (Purchasing 10 §4.6) ----------------------------------------------------------


def purchase_list_not_found(field: str | None = None) -> AppError:
    # Also for a list of another company; `field` points at the body when it came as `source_list_id`
    return NotFoundError(code="PURCHASE_LIST_NOT_FOUND", message="Lista de compra não encontrada.", field=field)


def purchase_list_name_taken() -> AppError:
    return ConflictError(
        code="PURCHASE_LIST_NAME_TAKEN", message="Já existe uma lista de compra com este nome.", field="name"
    )


def purchase_list_changed() -> AppError:
    return ConflictError(
        code="PURCHASE_LIST_CHANGED",
        message="Esta lista foi alterada por outra pessoa depois que você abriu a tela. Recarregue para ver as mudanças.",
    )


def purchase_list_limit_reached(limit: int) -> AppError:
    return ConflictError(
        code="PURCHASE_LIST_LIMIT_REACHED",
        message=f"Limite de {limit} listas de compra atingido. Exclua uma lista antes de cadastrar outra.",
    )


def purchase_list_starts_in_past() -> AppError:
    return _unprocessable(
        "PURCHASE_LIST_STARTS_IN_PAST", "A data de início não pode ser anterior a hoje.", "starts_on"
    )


def purchase_list_calendar_invalid(field: str) -> AppError:
    """The calendar resulting from a PATCH does not match its frequency: the answer the schema gives."""
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="VALIDATION_ERROR",
        message=VALIDATION_ERROR_MESSAGE,
        details=[ErrorDetail(field=field, message="Não combina com a frequência.")],
    )


def list_item_not_found(index: int) -> AppError:
    # Also for an item of another company
    return NotFoundError(code="ITEM_NOT_FOUND", message="Insumo não encontrado.", field=f"item_ids.{index}")


def list_item_semi_prepared(index: int) -> AppError:
    return ConflictError(
        code="SEMI_PREPARED_PURCHASE_NOT_ALLOWED",
        message="Insumos produzidos não recebem entrada por compra.",
        field=f"item_ids.{index}",
    )


def list_item_inactive(index: int) -> AppError:
    return ConflictError(
        code="ITEM_INACTIVE", message="Este insumo está inativo. Reative-o antes de continuar.", field=f"item_ids.{index}"
    )
