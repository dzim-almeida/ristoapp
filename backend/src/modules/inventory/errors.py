# Error codes of the inventory module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
import uuid

from fastapi import status

from decimal import Decimal

from src.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from src.core.schemas import ErrorDetail
from src.modules.inventory.constants import (
    CATEGORIES_PER_GROUP_MAX,
    CATEGORY_LIMIT_PER_COMPANY,
    GROUPS_PER_COMPANY_MAX,
    PRODUCTION_GROUP_NAME,
    RESERVED_GROUP_NAMES,
    CONSERVATION_MODES_ACTIVE_MAX,
    PACKAGES_PER_ITEM_MAX,
)
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.units import format_quantity, unit_label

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


# --- item groups (Inventory 46) --------------------------------------------------------------


def group_not_found() -> AppError:
    # Also for a group of another company: nothing about it is revealed
    return NotFoundError(code="GROUP_NOT_FOUND", message="Grupo não encontrado.")


def group_not_found_for_item() -> AppError:
    # Same code as the group routes, attached to the field of the item form (Inventory 47)
    return NotFoundError(code="GROUP_NOT_FOUND", message="Grupo não encontrado.", field="group_id")


def category_not_in_group() -> AppError:
    return _unprocessable(
        "CATEGORY_NOT_IN_GROUP",
        "Esta categoria não está no grupo escolhido. Escolha outra ou vincule-a ao grupo em Grupos.",
        "category_id",
    )


def group_name_already_exists(*, reserved: bool = False) -> AppError:
    message = (
        f"Os nomes {' e '.join(RESERVED_GROUP_NAMES)} são reservados pelo sistema. Escolha outro."
        if reserved
        else "Já existe um grupo com este nome."
    )
    return ConflictError(code="GROUP_NAME_ALREADY_EXISTS", message=message, field="name")


def group_limit_reached() -> AppError:
    return ConflictError(
        code="GROUP_LIMIT_REACHED",
        message=(
            f"Limite de {GROUPS_PER_COMPANY_MAX} grupos atingido. "
            "Exclua um grupo sem insumos ou reaproveite um existente."
        ),
    )


def group_in_use(item_count: int) -> AppError:
    if item_count == 1:
        message = "Este grupo tem 1 insumo e não pode ser excluído. Mova o insumo para outro grupo antes."
    else:
        message = (
            f"Este grupo tem {item_count} insumos e não pode ser excluído. "
            "Mova os insumos para outro grupo antes."
        )
    return ConflictError(code="GROUP_IN_USE", message=message)


def group_system_locked() -> AppError:
    return ConflictError(
        code="GROUP_SYSTEM_LOCKED",
        message=f"O grupo {PRODUCTION_GROUP_NAME} é mantido pelo sistema e não pode ser alterado.",
    )


def group_category_limit_reached() -> AppError:
    return ConflictError(
        code="GROUP_CATEGORY_LIMIT_REACHED",
        message=(
            f"Limite de {CATEGORIES_PER_GROUP_MAX} categorias neste grupo atingido. "
            "Desvincule uma categoria antes de adicionar outra."
        ),
    )


def category_already_in_group() -> AppError:
    return ConflictError(
        code="CATEGORY_ALREADY_IN_GROUP", message="Esta categoria já está neste grupo.", field="category_id"
    )


def category_in_use_in_group() -> AppError:
    return ConflictError(
        code="CATEGORY_IN_USE_IN_GROUP",
        message=(
            "Esta categoria tem insumos neste grupo e não pode ser desvinculada. "
            "Troque a categoria desses insumos antes."
        ),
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


UNIT_NOT_ALLOWED_MESSAGE = "Esta unidade não combina com a unidade de medida do insumo."
OTHER_QUANTITY_MESSAGE = "Para mudar de grandeza, use a troca de unidade base."


def unit_not_allowed(field: str, message: str = UNIT_NOT_ALLOWED_MESSAGE) -> AppError:
    return _unprocessable("UNIT_NOT_ALLOWED", message, field)


def resale_not_allowed() -> AppError:
    """Only raw items are resale items (sales decision 28)."""
    return _unprocessable("RESALE_NOT_ALLOWED", "Só insumos comprados podem ser itens de revenda.", "is_resale")


def initial_cost_required() -> AppError:
    return _unprocessable("INITIAL_COST_REQUIRED", "Informe o custo do estoque inicial.", "initial_cost")


# --- item lifecycle and packages (Inventory 04) -----------------------------------------------


def item_not_newly_created() -> AppError:
    return ConflictError(
        code="ITEM_NOT_NEWLY_CREATED",
        message="Este insumo já tem movimentações. Ele só pode ser inativado.",
    )


def item_replaced(item_id: uuid.UUID, name: str, unit: Unit) -> AppError:
    # The item that holds the stock now, so that the screen can lead to it (Inventory 62 §4)
    return ConflictError(
        code="ITEM_REPLACED",
        message=(
            f"Este insumo foi substituído por {name} ({unit_label(unit)}) e não pode mais ser alterado. "
            "Use o insumo novo."
        ),
        details=[ErrorDetail(field="replaced_by_id", message=str(item_id))],
    )


def unit_change_busy() -> AppError:
    return ConflictError(
        code="UNIT_CHANGE_BUSY",
        message="O sistema está gravando outras alterações agora. Tente de novo em alguns segundos.",
    )


def unit_change_same_base() -> AppError:
    return _unprocessable(
        "UNIT_CHANGE_SAME_BASE",
        "Escolha uma unidade de outra grandeza. Para trocar kg por g ou L por ml, edite o insumo.",
        "unit",
    )


def unit_change_quantity_mismatch(field: str) -> AppError:
    # The stock ran out, or came to exist, since the person opened the screen
    return _unprocessable(
        "UNIT_CHANGE_QUANTITY_MISMATCH", "O saldo deste insumo mudou. Confira de novo.", field
    )


def unit_change_quantity_invalid(field: str) -> AppError:
    return _unprocessable("VALIDATION_ERROR", "Use g e ml sem casas decimais, e un com até 3.", field)


def unit_change_too_large() -> AppError:
    return _unprocessable(
        "VALIDATION_ERROR", "Com esta conversão, algum valor passa do limite do sistema. Confira a quantidade.", "unit"
    )


def unit_change_blocked(blocks: list[tuple[str, str]]) -> AppError:
    return ConflictError(
        code="UNIT_CHANGE_BLOCKED",
        message="Resolva as pendências antes de trocar a unidade.",
        details=[ErrorDetail(field=code, message=message) for code, message in blocks],
    )


def unit_change_review_stale() -> AppError:
    return ConflictError(
        code="UNIT_CHANGE_REVIEW_STALE",
        message="Algo mudou neste insumo desde a conferência. Confira de novo antes de trocar.",
    )


def item_inactive() -> AppError:
    return ConflictError(
        code="ITEM_INACTIVE", message="Este insumo está inativo. Reative-o antes de continuar."
    )


def package_not_found() -> AppError:
    # Also for a package of another item or company
    return NotFoundError(code="PACKAGE_NOT_FOUND", message="Fardo não encontrado.")


def package_inactive() -> AppError:
    return ConflictError(
        code="PACKAGE_INACTIVE",
        message="Este fardo está inativo. Escolha outro ou reative-o no cadastro do insumo.",
        field="package_id",
    )


def semi_lot_manual_not_allowed() -> AppError:
    """A manual Saída, Perda or Ajuste of a semi-prepared item leaves only the "Sem lote" (count decision 152)."""
    return ConflictError(
        code="SEMI_LOT_MANUAL_NOT_ALLOWED",
        message="Produzido com lote só sai pela etiqueta, pela perda do lote ou pela contagem.",
        field="quantity",
    )


def received_at_in_future() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="RECEIVED_AT_IN_FUTURE",
        message="A data do recebimento não pode ser no futuro.",
        field="received_at",
    )


# --- declared losses (Inventory 29) -----------------------------------------------------------


def declared_loss_quantity_invalid() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="DECLARED_LOSS_QUANTITY_INVALID",
        message="Use gramas ou mililitros inteiros.",
        field="quantity",
    )


def loss_exceeds_stock() -> AppError:
    """No number in the text: the cook never sees the balance (count decisions 122 and 159)."""
    return ConflictError(
        code="LOSS_EXCEEDS_STOCK",
        message="A quantidade é maior que o estoque registrado. Confira a quantidade ou avise o responsável.",
        field="quantity",
    )


def loss_semi_by_lot() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="LOSS_SEMI_BY_LOT",
        message="Perda de produzido é registrada na tela de lotes.",
        field="item_id",
    )


def lot_expired_use_discard() -> AppError:
    return ConflictError(code="LOT_EXPIRED_USE_DISCARD", message="Lote vencido: use Descartar vencido.")


def lot_loss_portions_invalid() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="LOT_LOSS_PORTIONS_INVALID",
        message="Escolha etiquetas que estejam em estoque neste lote. Em lote inteiro, não escolha etiquetas.",
        field="portion_numbers",
    )


def loss_reversal_not_allowed() -> AppError:
    return ConflictError(code="LOSS_REVERSAL_NOT_ALLOWED", message="Uma etiqueta desta perda já foi usada de novo.")


def package_quantity_not_exact() -> AppError:
    # A fractional factor can leave a fraction of a gram: the balance must stay exact (decision 41)
    return _unprocessable(
        "PACKAGE_QUANTITY_NOT_EXACT",
        "Com este fardo, a quantidade não fecha num valor exato do estoque. Lance pela unidade.",
        "quantity",
    )


def package_already_exists(field: str = "name") -> AppError:
    return ConflictError(
        code="PACKAGE_ALREADY_EXISTS",
        message="Este insumo já tem um fardo com este nome.",
        field=field,
    )


def package_in_use() -> AppError:
    return ConflictError(
        code="PACKAGE_IN_USE", message="Este fardo já foi usado em lançamentos. Inative-o."
    )


def package_limit_reached() -> AppError:
    return ConflictError(
        code="PACKAGE_LIMIT_REACHED",
        message=f"Limite de {PACKAGES_PER_ITEM_MAX} fardos por insumo atingido.",
    )


# --- stock movements (Transactions 02) -------------------------------------------------------


def insufficient_stock(available: Decimal, unit: Unit, field: str | None = "quantity") -> AppError:
    """The balance never goes below zero (decision 19); `available` in the display unit. The
    reversal dialog has no quantity field: it passes field=None (Transactions 04 D3)."""
    return ConflictError(
        code="INSUFFICIENT_STOCK",
        message=f"Saldo insuficiente. Disponível: {format_quantity(available, unit)}.",
        field=field,
    )


def count_movement_not_reversible() -> AppError:
    return ConflictError(
        code="COUNT_MOVEMENT_NOT_REVERSIBLE",
        message="Lançamentos de contagem só podem ser estornados pela contagem inteira, na tela de Contagens.",
    )


# --- reversals (Transactions 04) --------------------------------------------------------------


def movement_not_found() -> AppError:
    # Also for a line of another company
    return NotFoundError(code="MOVEMENT_NOT_FOUND", message="Lançamento não encontrado.")


def movement_not_reversible() -> AppError:
    return ConflictError(code="MOVEMENT_NOT_REVERSIBLE", message="Este lançamento não pode ser estornado.")


def production_movement_not_reversible() -> AppError:
    """Lines of a production order never change (production decision 25)."""
    return ConflictError(
        code="PRODUCTION_MOVEMENT_NOT_REVERSIBLE",
        message="Lançamentos de ordens de produção não podem ser estornados. Corrija o saldo com um Ajuste.",
    )


def sale_movement_not_reversible() -> AppError:
    """Lines of a sale posting are reversed only with the posting (sales decision 8)."""
    return ConflictError(
        code="SALE_MOVEMENT_NOT_REVERSIBLE",
        message="Lançamentos de vendas só podem ser estornados pelo lançamento inteiro, na tela de Vendas.",
    )


def movement_already_reversed() -> AppError:
    return ConflictError(code="MOVEMENT_ALREADY_REVERSED", message="Este lançamento já foi estornado.")


def invalid_password() -> AppError:
    # Never 401: the frontend reads 401 as an expired session (decision 28)
    return _unprocessable("INVALID_PASSWORD", "Senha incorreta.", "password")


# --- recipes (Inventory 12) -------------------------------------------------------------------


def semi_prepared_managed_by_recipe(field: str | None = None) -> AppError:
    # Name, status, packages and base unit of a sub-recipe item follow the recipe (tech-spec decision 9)
    return ConflictError(
        code="SEMI_PREPARED_MANAGED_BY_RECIPE",
        message="Este insumo vem de um preparo. Altere-o pela ficha técnica.",
        field=field,
    )


def semi_prepared_purchase_not_allowed() -> AppError:
    return ConflictError(
        code="SEMI_PREPARED_PURCHASE_NOT_ALLOWED", message="Insumos produzidos não recebem entrada por compra."
    )


def item_in_use() -> AppError:
    # Any RESTRICT foreign key ends here: the message names every kind of link (unit agreement, decision 43)
    return ConflictError(
        code="ITEM_IN_USE",
        message="Este insumo está em uso em fichas, compras, listas, grupos de contagem ou vendas e não pode ser excluído."
        " Inative-o, se não usa mais.",
    )


# --- conservation modes (Inventory 16) --------------------------------------------------------


def conservation_mode_not_found() -> AppError:
    # Also for a mode of another company
    return NotFoundError(code="CONSERVATION_MODE_NOT_FOUND", message="Modo de conservação não encontrado.")


def conservation_mode_already_exists() -> AppError:
    return ConflictError(
        code="CONSERVATION_MODE_ALREADY_EXISTS",
        message="Já existe um modo de conservação com este nome.",
        field="name",
    )


def conservation_mode_limit_reached() -> AppError:
    return ConflictError(
        code="CONSERVATION_MODE_LIMIT_REACHED",
        message=(
            f"A empresa já tem {CONSERVATION_MODES_ACTIVE_MAX} modos de conservação ativos. "
            "Inative um antes de ativar outro."
        ),
    )


def conservation_mode_in_use() -> AppError:
    return ConflictError(
        code="CONSERVATION_MODE_IN_USE",
        message="Este modo é usado por fichas, ordens ou lotes. Inative-o em vez de excluir.",
    )


def default_shelf_life_above_max() -> AppError:
    return _unprocessable(
        "DEFAULT_SHELF_LIFE_ABOVE_MAX", "O prazo padrão não pode passar do teto.", "default_shelf_life"
    )


def shelf_life_ceiling_below_recipes(recipes: list[tuple[str, str]]) -> AppError:
    """`recipes`: (name, period in words) of each recipe above the proposed ceiling (decision 90)."""
    count = len(recipes)
    message = (
        "1 ficha usa prazo acima deste teto. Ajuste-a antes."
        if count == 1
        else f"{count} fichas usam prazo acima deste teto. Ajuste-as antes."
    )
    return ConflictError(
        code="SHELF_LIFE_CEILING_BELOW_RECIPES",
        message=message,
        field="max_shelf_life",
        details=[ErrorDetail(field="max_shelf_life", message=f"{name}: {period}") for name, period in recipes],
    )


# --- lots (Inventory 17) ----------------------------------------------------------------------


def lot_not_found() -> AppError:
    # Also for a lot of another company, by id, by code or by the QR link (decision 79)
    return NotFoundError(code="LOT_NOT_FOUND", message="Lote não encontrado.")


def lot_not_expired() -> AppError:
    return ConflictError(
        code="LOT_NOT_EXPIRED",
        message="Só lote vencido pode ser descartado por aqui. Para outra perda, use Movimentações.",
    )


def lot_depleted(field: str | None = None) -> AppError:
    return ConflictError(code="LOT_DEPLETED", message="Este lote não tem saldo.", field=field)


# --- lots and labels (Inventory 17 and 19) --------------------------------------------------------


def lot_expired(message: str = "Lote vencido.", field: str | None = None) -> AppError:
    return ConflictError(code="LOT_EXPIRED", message=message, field=field)


def portion_not_found() -> AppError:
    return NotFoundError(code="PORTION_NOT_FOUND", message="Porção não encontrada neste lote.")


def portion_replaced() -> AppError:
    return ConflictError(code="PORTION_REPLACED", message="Etiqueta substituída: use a etiqueta da sobra.")


def portion_label_pending() -> AppError:
    return ConflictError(code="PORTION_LABEL_PENDING", message="Imprima a etiqueta antes de usar.")


# --- lot in the movements (Transactions 13) ---------------------------------------------------


# --- labels (Inventory 19) --------------------------------------------------------------------

PORTION_NOT_PRINTABLE_MESSAGE = "Esta porção não está mais no estoque."
LOT_EXPIRED_PRINT_MESSAGE = "Lote vencido: não imprime etiqueta nova."


def portion_not_printable() -> AppError:
    return ConflictError(code="PORTION_NOT_PRINTABLE", message=PORTION_NOT_PRINTABLE_MESSAGE)


# --- label readings (Inventory 30) -------------------------------------------------------------


def label_gone() -> AppError:
    # It left by a discard or a count: there is no reading to return
    return ConflictError(code="LABEL_ALREADY_USED", message="Esta etiqueta já saiu do estoque.")


def label_already_used(label: str, *, use_id: str, by: str, at_iso: str) -> AppError:
    """Who and when go in `details`: the screen offers to return it (count decision 123)."""
    return ConflictError(
        code="LABEL_ALREADY_USED",
        message=f"{label} já foi lida por {by}.",
        details=[
            ErrorDetail(field="use_id", message=use_id),
            ErrorDetail(field="used_by", message=by),
            ErrorDetail(field="used_at", message=at_iso),
        ],
    )


def label_lot_expired() -> AppError:
    return ConflictError(code="LABEL_LOT_EXPIRED", message="Lote vencido: descarte o lote.")


def label_use_not_found() -> AppError:
    # Also for a reading of another company
    return NotFoundError(code="LABEL_USE_NOT_FOUND", message="Leitura não encontrada.")


def label_use_already_reversed() -> AppError:
    return ConflictError(code="LABEL_USE_ALREADY_REVERSED", message="Esta leitura já foi estornada.")


def label_reversal_not_allowed() -> AppError:
    return ConflictError(
        code="LABEL_REVERSAL_NOT_ALLOWED", message="A etiqueta já voltou ao estoque ou foi usada de novo."
    )


def typed_code_admin_only() -> AppError:
    # Decision 168: only the admin types a label or lot code; same code as the auth role check
    return ForbiddenError(code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso.")


# --- ingredient spreadsheet import ------------------------------------------------------------

def import_file_unsupported(message: str = "Envie um CSV ou Excel (.xlsx) válido.") -> AppError:
    return _unprocessable("IMPORT_FILE_UNSUPPORTED", message, "file")


def import_file_too_large() -> AppError:
    return _unprocessable("IMPORT_FILE_TOO_LARGE", "O arquivo excede 5 MB.", "file")


def import_too_many_rows() -> AppError:
    return _unprocessable("IMPORT_TOO_MANY_ROWS", "O arquivo excede 5.000 linhas.", "file")


def import_empty() -> AppError:
    return _unprocessable("IMPORT_EMPTY", "O arquivo está vazio.", "file")


def import_headers(message: str) -> AppError:
    return _unprocessable("IMPORT_HEADERS", message, "mapping")


def import_selection(message: str) -> AppError:
    return _unprocessable("IMPORT_SELECTION", message, "lines")


def import_changed() -> AppError:
    return ConflictError(code="IMPORT_CHANGED", message="O arquivo ou os dados da prévia mudaram. Faça a prévia novamente.")


def import_review_required() -> AppError:
    return ConflictError(code="IMPORT_REVIEW_REQUIRED", message="Alguma linha mudou ou já existe. Revise a prévia novamente.")


# --- suppliers (Inventory 52) -----------------------------------------------------------------


def supplier_not_found(field: str | None = None) -> AppError:
    # Also for a supplier of another company: nothing about it is revealed. field: the row of a body (Inventory 58)
    return NotFoundError(code="SUPPLIER_NOT_FOUND", message="Fornecedor não encontrado.", field=field)


def supplier_already_exists(*, inactive: bool) -> AppError:
    message = (
        "Já existe um fornecedor inativo com este nome. Reative-o em vez de cadastrar outro."
        if inactive
        else "Já existe um fornecedor com este nome."
    )
    return ConflictError(code="SUPPLIER_ALREADY_EXISTS", message=message, field="name")


def vendor_not_found(field: str) -> AppError:
    # Also for a vendor of another supplier or company; field is the path of the row (vendors.1.id)
    return NotFoundError(code="VENDOR_NOT_FOUND", message="Vendedor não encontrado.", field=field)


def supplier_changed() -> AppError:
    return ConflictError(
        code="SUPPLIER_CHANGED",
        message=(
            "Este fornecedor foi alterado por outra pessoa depois que você abriu a tela. "
            "Recarregue para ver as mudanças."
        ),
    )


# --- supplier links and prices (Inventory 53) ------------------------------------------------


def supplier_item_not_found(field: str | None = None) -> AppError:
    return NotFoundError(
        code="SUPPLIER_ITEM_NOT_FOUND", message="Este insumo não está vinculado ao fornecedor.", field=field
    )


def item_not_found_at(field: str) -> AppError:
    # The item sent in a body: the same code as the item routes, tied to the field
    return NotFoundError(code="ITEM_NOT_FOUND", message="Insumo não encontrado.", field=field)


def item_inactive_at(field: str | None) -> AppError:
    return ConflictError(
        code="ITEM_INACTIVE", message="Este insumo está inativo. Reative-o antes de continuar.", field=field
    )


def supplier_item_already_linked(field: str) -> AppError:
    return ConflictError(
        code="SUPPLIER_ITEM_ALREADY_LINKED", message="Este insumo já está vinculado ao fornecedor.", field=field
    )


def supplier_inactive(field: str | None = None) -> AppError:
    return ConflictError(
        code="SUPPLIER_INACTIVE", message="Este fornecedor está inativo. Reative-o antes de continuar.", field=field
    )


def semi_prepared_supplier_not_allowed(field: str) -> AppError:
    return ConflictError(
        code="SEMI_PREPARED_SUPPLIER_NOT_ALLOWED", message="Insumos produzidos não têm fornecedor.", field=field
    )


def item_supplier_limit_reached(field: str | None = None) -> AppError:
    return ConflictError(
        code="ITEM_SUPPLIER_LIMIT_REACHED", message="Limite de 20 fornecedores por insumo atingido.", field=field
    )


# --- supplier on the Entrada (Inventory 54) --------------------------------------------------


def supplier_not_found_for_entry() -> AppError:
    return NotFoundError(code="SUPPLIER_NOT_FOUND", message="Fornecedor não encontrado.", field="supplier_id")


def supplier_not_linked() -> AppError:
    return _unprocessable(
        "SUPPLIER_NOT_LINKED",
        "Este fornecedor não está vinculado ao insumo. Vincule-o no detalhe do insumo ou no fornecedor.",
        "supplier_id",
    )


def purchase_movement_not_reversible() -> AppError:
    return ConflictError(
        code="PURCHASE_MOVEMENT_NOT_REVERSIBLE",
        message="Entradas de compras só podem ser estornadas pela compra, em Compras.",
    )
