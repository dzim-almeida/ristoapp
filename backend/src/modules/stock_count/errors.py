# Error codes of the stock count module. Codes are stable (the frontend relies on them); messages
# are shown to the end user, hence PT-BR. Each factory arrives with the spec that uses it
# (Stock-Count 01 §6.5).
from fastapi import status

from src.core.errors import VALIDATION_ERROR_MESSAGE, AppError, ConflictError, ForbiddenError, NotFoundError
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


def routine_scope_invalid() -> AppError:
    """The routine resulting from a PATCH would have groups and all items, or neither."""
    return _unprocessable(
        "VALIDATION_ERROR",
        VALIDATION_ERROR_MESSAGE,
        details=[ErrorDetail(field="group_ids", message="Send the groups, or all_items without groups.")],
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
    """With the field: the routine form. Without it (starting an occurrence, Stock-Count 04 §6.6):
    the routine has no active group left."""
    if field is None:
        return _unprocessable("ROUTINE_NO_ACTIVE_GROUPS", "A rotina não tem grupo ativo. Revise a rotina.")
    return _unprocessable(
        "ROUTINE_NO_ACTIVE_GROUPS", "Adicione ao menos um grupo ativo com insumos para salvar a rotina.", field
    )


def schedule_range_invalid() -> AppError:
    return _unprocessable(
        "SCHEDULE_RANGE_INVALID",
        "Escolha um período de até 31 dias, entre 90 dias atrás e 30 dias à frente.",
        "date_from",
    )


# --- executions (Stock-Count 04) --------------------------------------------------------------

STATUS_LABELS = {
    "draft": "em rascunho",
    "in_progress": "em andamento",
    "awaiting_validation": "aguardando validação",
    "completed": "concluída",
    "cancelled": "cancelada",
}


def execution_not_found() -> AppError:
    return NotFoundError(code="EXECUTION_NOT_FOUND", message="Contagem não encontrada.")


def execution_status_invalid(status_value: str) -> AppError:
    label = STATUS_LABELS.get(status_value, status_value)
    return ConflictError(
        code="EXECUTION_STATUS_INVALID", message=f"Esta contagem está {label} e não aceita esta ação."
    )


def card_not_found() -> AppError:
    return NotFoundError(code="CARD_NOT_FOUND", message="Cartão não encontrado nesta contagem.")


def card_not_yours() -> AppError:
    return ForbiddenError(
        code="CARD_NOT_YOURS",
        message="Este cartão é de outra pessoa. Peça ao administrador para atribuí-lo a você.",
    )


def not_responsible() -> AppError:
    return ForbiddenError(
        code="NOT_RESPONSIBLE",
        message="Só o responsável por esta contagem pode fazer isso. Peça ao administrador para atribuí-la.",
    )


def execution_action_forbidden() -> AppError:
    return ForbiddenError(code="EXECUTION_ACTION_FORBIDDEN", message="Você não pode fazer esta ação.")


def responsible_invalid(message: str = "Escolha um responsável ativo (administrador ou estoquista).") -> AppError:
    return _unprocessable("RESPONSIBLE_INVALID", message, "responsible_id")


def default_responsible_inactive() -> AppError:
    return responsible_invalid("O responsável padrão foi desativado. Escolha outro.")


def selection_invalid(field: str | None = None) -> AppError:
    return _unprocessable("SELECTION_INVALID", "Algum item da seleção não existe ou está inativo.", field)


def selection_empty() -> AppError:
    return _unprocessable("SELECTION_EMPTY", "Nenhum insumo ativo na seleção.")


def count_no_cmv_groups() -> AppError:
    return _unprocessable(
        "COUNT_NO_CMV_GROUPS",
        'Nenhum grupo conta no CMV. Marque "Conta no CMV" em ao menos um grupo de insumos para fazer a contagem completa.',
    )


def count_too_many_items() -> AppError:
    return _unprocessable(
        "COUNT_TOO_MANY_ITEMS", "A empresa tem mais de 1.000 insumos para contar. Use grupos, em mais de uma rotina."
    )


def selection_too_large() -> AppError:
    return _unprocessable("SELECTION_TOO_LARGE", "A seleção passa de 1.000 insumos. Divida em mais de uma contagem.")


def routine_paused() -> AppError:
    return ConflictError(code="ROUTINE_PAUSED", message="A rotina está pausada. Retome-a para iniciar.")


def occurrence_invalid_date() -> AppError:
    return _unprocessable("OCCURRENCE_INVALID_DATE", "Esta data não pode ser iniciada.", "scheduled_for")


def occurrence_blocked_by_open(code: str) -> AppError:
    return ConflictError(
        code="OCCURRENCE_BLOCKED_BY_OPEN",
        message=f"Conclua ou cancele a contagem {code} antes de iniciar outra desta rotina.",
    )


def occurrence_cancelled() -> AppError:
    return ConflictError(code="OCCURRENCE_CANCELLED", message="Este dia foi cancelado.")


def occurrence_already_started() -> AppError:
    return ConflictError(
        code="OCCURRENCE_ALREADY_STARTED", message="Este dia já foi iniciado e não pode ser cancelado."
    )


# --- measurement and submission (Stock-Count 05) ----------------------------------------------

ITEMS_PENDING_SHOWN = 20


def item_not_found() -> AppError:
    return NotFoundError(code="ITEM_NOT_FOUND", message="Item não encontrado nesta contagem.")


def item_version_conflict() -> AppError:
    return ConflictError(
        code="ITEM_VERSION_CONFLICT", message="Este item foi alterado por outra pessoa. Recarregue para ver o valor atual."
    )


def item_excluded() -> AppError:
    return ConflictError(code="ITEM_EXCLUDED", message="Este item foi excluído da contagem.")


def item_not_editable() -> AppError:
    return ConflictError(
        code="ITEM_NOT_EDITABLE",
        message="Este item já foi enviado. Só os itens em recontagem podem ser alterados.",
    )


def measurement_invalid(message: str, field: str) -> AppError:
    return _unprocessable("MEASUREMENT_INVALID", message, field)


def item_moved_while_measuring() -> AppError:
    return ConflictError(
        code="ITEM_MOVED_WHILE_MEASURING",
        message="O estoque deste insumo mudou durante a medição. Meça o insumo de novo.",
    )


def label_item_not_in_count(name: str) -> AppError:
    return _unprocessable("LABEL_ITEM_NOT_IN_COUNT", f"Esta etiqueta é de {name}, que não está nesta contagem.")


def portion_replaced() -> AppError:
    return ConflictError(code="PORTION_REPLACED", message="Etiqueta substituída: use a etiqueta da sobra.")


def label_weight_required() -> AppError:
    return _unprocessable("LABEL_WEIGHT_REQUIRED", "Pese o pote e informe o peso.", "weight")


def label_weight_not_allowed() -> AppError:
    return _unprocessable("LABEL_WEIGHT_NOT_ALLOWED", "Esta etiqueta não é pesada.", "weight")


def label_not_read() -> AppError:
    return NotFoundError(code="LABEL_NOT_READ", message="Esta etiqueta não foi lida nesta contagem.")


def items_pending(names: list[str]) -> AppError:
    return _unprocessable(
        "ITEMS_PENDING",
        "Há itens sem medição. Conte todos ou peça ao administrador para excluir.",
        details=[ErrorDetail(field="items", message=name) for name in names[:ITEMS_PENDING_SHOWN]],
    )


def last_item_cannot_be_excluded() -> AppError:
    return _unprocessable(
        "LAST_ITEM_CANNOT_BE_EXCLUDED",
        "Este é o último item da contagem. Para tirá-lo, cancele a contagem.",
    )


def all_items_excluded() -> AppError:
    return _unprocessable("ALL_ITEMS_EXCLUDED", "Todos os itens foram excluídos. Cancele a contagem.")


# --- review, recount, validation and correction (Stock-Count 06) ------------------------------


def result_not_available() -> AppError:
    return ConflictError(
        code="RESULT_NOT_AVAILABLE", message="O resultado só aparece depois que a contagem é enviada."
    )


def result_filter_not_allowed() -> AppError:
    return _unprocessable(
        "RESULT_FILTER_NOT_ALLOWED", "Este filtro não está disponível para o seu perfil.", "divergence"
    )


def recount_not_allowed() -> AppError:
    return ConflictError(code="RECOUNT_NOT_ALLOWED", message="Este item não pode ser recontado agora.")


def recount_responsible_invalid(
    message: str = "Escolha um responsável ativo (administrador ou estoquista).",
) -> AppError:
    return _unprocessable("RECOUNT_RESPONSIBLE_INVALID", message, "responsible_id")


def recount_card_responsible_invalid() -> AppError:
    return recount_responsible_invalid("Escolha um responsável ativo (administrador, estoquista ou cozinheiro).")


def not_all_cards_submitted(names: list[str]) -> AppError:
    return ConflictError(
        code="COUNT_NOT_ALL_CARDS_SENT",
        message="Ainda há cartões não enviados. Finalize depois que todos forem enviados.",
        details=[ErrorDetail(field="cards", message=name) for name in names],
    )


def card_already_submitted() -> AppError:
    return ConflictError(
        code="CARD_ALREADY_SUBMITTED",
        message="Este cartão já foi enviado. Para corrigir, peça a recontagem dos itens.",
    )


def card_responsible_invalid(field: str = "responsible_id") -> AppError:
    return _unprocessable(
        "CARD_RESPONSIBLE_INVALID",
        "Escolha um responsável ativo (administrador, estoquista ou cozinheiro).",
        field,
    )


def card_responsible_required(names: list[str]) -> AppError:
    return _unprocessable(
        "CARD_RESPONSIBLE_REQUIRED",
        "Escolha um responsável para cada cartão.",
        details=[ErrorDetail(field="cards", message=name) for name in names],
    )


def cause_item_invalid() -> AppError:
    return _unprocessable(
        "CAUSE_ITEM_INVALID", "Causa informada para um item que não faz parte do resultado.", "causes"
    )


def already_corrected(code: str) -> AppError:
    return ConflictError(code="ALREADY_CORRECTED", message=f"Esta contagem já foi corrigida por {code}.")


def correction_not_allowed() -> AppError:
    return ConflictError(code="CORRECTION_NOT_ALLOWED", message="Só uma contagem concluída pode ser corrigida.")


# --- validate and write off (Stock-Count 16) --------------------------------------------------


def purchases_not_attested() -> AppError:
    return _unprocessable(
        "PURCHASES_NOT_ATTESTED", "Confirme que todas as compras da janela estão lançadas.", "purchases_attested"
    )


def validation_pendings(pendings: list[tuple[str, str]]) -> AppError:
    """`pendings`: (kind, what it is about), in the order of the review."""
    return ConflictError(
        code="VALIDATION_PENDINGS",
        message="Há pendências a resolver antes de validar.",
        details=[ErrorDetail(field=kind, message=name) for kind, name in pendings[:ITEMS_PENDING_SHOWN]],
    )


def surplus_without_cost(names: list[str]) -> AppError:
    return ConflictError(
        code="SURPLUS_WITHOUT_COST",
        message="Há sobra em insumo sem custo médio. Lance a Entrada antes de validar.",
        details=[ErrorDetail(field="items", message=name) for name in names[:ITEMS_PENDING_SHOWN]],
    )


def count_balance_negative(names: list[str]) -> AppError:
    return ConflictError(
        code="COUNT_BALANCE_NEGATIVE",
        message="A baixa deixaria o estoque negativo. Peça a recontagem dos insumos.",
        details=[ErrorDetail(field="items", message=name) for name in names[:ITEMS_PENDING_SHOWN]],
    )


def pending_item_invalid(field: str) -> AppError:
    return _unprocessable(
        "PENDING_ITEM_INVALID",
        "Resolução informada para um item ou etiqueta que não faz parte desta contagem.",
        field,
    )


def found_label_reversal_required(exit_kind: str) -> AppError:
    """A used label found that left by a reading or a lot loss is put back by reversing that line, not by the
    count (decisions 155 and 174); the server picks the word by how it left."""
    way = "perda" if exit_kind == "loss" else "leitura"
    return _unprocessable(
        "FOUND_LABEL_REVERSAL_REQUIRED",
        f"Esta etiqueta saiu por {way}. Estorne a linha em vez de devolver pela contagem.",
        "found_labels",
    )


# --- reversal (Stock-Count 17) ----------------------------------------------------------------


def invalid_password() -> AppError:
    # Never 401: the frontend reads 401 as an expired session
    return _unprocessable("INVALID_PASSWORD", "Senha incorreta.", "password")


def count_already_reversed() -> AppError:
    return ConflictError(code="COUNT_ALREADY_REVERSED", message="Esta contagem já foi estornada.")


def count_superseded(names: list[str]) -> AppError:
    return ConflictError(
        code="COUNT_SUPERSEDED",
        message="Há uma contagem posterior destes insumos. Estorne a posterior antes.",
        details=[ErrorDetail(field="items", message=name) for name in names[:ITEMS_PENDING_SHOWN]],
    )


def count_reversal_balance(names: list[str]) -> AppError:
    return ConflictError(
        code="COUNT_REVERSAL_BALANCE",
        message="Desfazer a contagem deixaria o estoque negativo.",
        details=[ErrorDetail(field="items", message=name) for name in names[:ITEMS_PENDING_SHOWN]],
    )


def count_reversal_labels(labels: list[str]) -> AppError:
    return ConflictError(
        code="COUNT_REVERSAL_LABELS",
        message="Etiquetas devolvidas por esta contagem já foram lidas ou descartadas.",
        details=[ErrorDetail(field="labels", message=label) for label in labels[:ITEMS_PENDING_SHOWN]],
    )


# --- report (Stock-Count 18) ------------------------------------------------------------------


def count_reversed() -> AppError:
    return ConflictError(code="COUNT_REVERSED", message="Esta contagem foi estornada e não tem relatório.")


# --- period CMV (Stock-Count 23) --------------------------------------------------------------


def cmv_period_invalid() -> AppError:
    return _unprocessable(
        "CMV_PERIOD_INVALID", "Escolha um período de até 366 dias, que não termine depois de hoje.", "start"
    )


# --- CMV by cycle (Stock-Count 30) -------------------------------------------------------------


def cycle_not_found() -> AppError:
    return NotFoundError(code="CYCLE_NOT_FOUND", message="Ciclo não encontrado.")


def cycle_not_closed() -> AppError:
    return ConflictError(code="CYCLE_NOT_CLOSED", message="Este ciclo está incompleto: faltam insumos sem medição.")


# --- closing cycles (Stock-Count 29) ----------------------------------------------------------


def closing_already_open(code: str) -> AppError:
    return ConflictError(
        code="CLOSING_ALREADY_OPEN",
        message=f"Já há um fechamento em andamento ({code}). Termine ou cancele antes de iniciar outro.",
    )


def late_count_not_allowed() -> AppError:
    return ConflictError(
        code="LATE_COUNT_NOT_ALLOWED",
        message="Só um fechamento concluído, sem outro fechamento iniciado depois, aceita contagem tardia.",
    )


def late_count_already_open(code: str) -> AppError:
    return ConflictError(
        code="LATE_COUNT_ALREADY_OPEN", message=f"Já há uma contagem tardia aberta para este fechamento ({code})."
    )


def late_item_counted_after(names: list[str]) -> AppError:
    return ConflictError(
        code="LATE_ITEM_COUNTED_AFTER",
        message="Estes insumos já foram contados depois do fechamento. A contagem tardia não vale para eles.",
        details=[ErrorDetail(field="items", message=name) for name in names[:ITEMS_PENDING_SHOWN]],
    )


def typed_code_not_for_stockist() -> AppError:
    # Decision 168 (option A): the stockist does not type a label code; same code as the auth role check
    return ForbiddenError(code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso.")
