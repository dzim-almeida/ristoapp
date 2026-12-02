# Error codes of the inventory module. Codes are stable (the frontend relies on
# them); messages are shown to the end user, hence PT-BR.
from fastapi import status

from decimal import Decimal

from src.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from src.core.schemas import ErrorDetail
from src.modules.inventory.constants import (
    CATEGORY_LIMIT_PER_COMPANY,
    CONSERVATION_MODES_ACTIVE_MAX,
    LABEL_RETURN_HOURS,
    PACKAGES_PER_ITEM_MAX,
)
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.units import format_quantity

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


UNIT_NOT_ALLOWED_MESSAGE = "Esta unidade não combina com a unidade de medida do insumo."
OTHER_QUANTITY_MESSAGE = "Para mudar de grandeza, use a troca de unidade base."
SAME_QUANTITY_MESSAGE = "A unidade nova é da mesma grandeza. Use a edição do insumo."


def unit_not_allowed(field: str, message: str = UNIT_NOT_ALLOWED_MESSAGE) -> AppError:
    return _unprocessable("UNIT_NOT_ALLOWED", message, field)


def resale_not_allowed() -> AppError:
    """Only raw items are resale items (sales decision 28)."""
    return _unprocessable("RESALE_NOT_ALLOWED", "Só insumos brutos podem ser itens de revenda.", "is_resale")


def initial_cost_required() -> AppError:
    return _unprocessable("INITIAL_COST_REQUIRED", "Informe o custo do estoque inicial.", "initial_cost")


# --- item lifecycle and packages (Inventory 04) -----------------------------------------------


def item_not_newly_created() -> AppError:
    return ConflictError(
        code="ITEM_NOT_NEWLY_CREATED",
        message="Este insumo já tem movimentações. Ele só pode ser inativado.",
    )


def item_inactive() -> AppError:
    return ConflictError(
        code="ITEM_INACTIVE", message="Este insumo está inativo. Reative-o antes de continuar."
    )


def package_not_found() -> AppError:
    # Also for a package of another item or company
    return NotFoundError(code="PACKAGE_NOT_FOUND", message="Embalagem não encontrada.")


def package_inactive() -> AppError:
    return ConflictError(
        code="PACKAGE_INACTIVE",
        message="Esta embalagem está inativa. Escolha outra ou reative-a no cadastro do insumo.",
        field="package_id",
    )


def manual_movement_not_allowed() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="MANUAL_MOVEMENT_NOT_ALLOWED",
        message="Só a Entrada é lançada à mão. Para corrigir o saldo, faça uma contagem.",
        field="movement_type",
    )


def received_at_in_future() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="RECEIVED_AT_IN_FUTURE",
        message="A data do recebimento não pode ser no futuro.",
        field="received_at",
    )


# --- declared losses (Inventory 29) -----------------------------------------------------------


def declared_loss_raw_only() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="DECLARED_LOSS_RAW_ONLY",
        message="A perda declarada é só de insumos comprados. Para o semi-preparado, leia a etiqueta.",
        field="item_id",
    )


def declared_loss_in_future() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="DECLARED_LOSS_IN_FUTURE",
        message="A data da perda não pode ser no futuro.",
        field="occurred_at",
    )


def declared_loss_quantity_invalid() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="DECLARED_LOSS_QUANTITY_INVALID",
        message="Use gramas ou mililitros inteiros.",
        field="quantity",
    )


def declared_loss_closed() -> AppError:
    return ConflictError(
        code="DECLARED_LOSS_CLOSED",
        message="Este insumo já foi contado depois desta data. Peça a um administrador.",
    )


def declared_loss_not_yours() -> AppError:
    return ForbiddenError(code="DECLARED_LOSS_NOT_YOURS", message="Só quem declarou pode alterar esta perda.")


def declared_loss_not_found() -> AppError:
    return NotFoundError(code="DECLARED_LOSS_NOT_FOUND", message="Perda declarada não encontrada.")


def package_quantity_not_exact() -> AppError:
    # A fractional factor can leave a fraction of a gram: the balance must stay exact (decision 41)
    return _unprocessable(
        "PACKAGE_QUANTITY_NOT_EXACT",
        "Com esta embalagem, a quantidade não fecha num valor exato do estoque. Lance pela unidade.",
        "quantity",
    )


def package_already_exists(field: str = "name") -> AppError:
    return ConflictError(
        code="PACKAGE_ALREADY_EXISTS",
        message="Este insumo já tem uma embalagem com este nome.",
        field=field,
    )


def package_in_use() -> AppError:
    return ConflictError(
        code="PACKAGE_IN_USE", message="Esta embalagem já foi usada em lançamentos. Inative-a."
    )


def package_limit_reached() -> AppError:
    return ConflictError(
        code="PACKAGE_LIMIT_REACHED",
        message=f"Limite de {PACKAGES_PER_ITEM_MAX} embalagens por insumo atingido.",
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
        message="Este insumo é de uma sub-receita. Altere-o pela ficha técnica.",
        field=field,
    )


def semi_prepared_purchase_not_allowed() -> AppError:
    return ConflictError(
        code="SEMI_PREPARED_PURCHASE_NOT_ALLOWED", message="Insumos semi-preparados não recebem entrada por compra."
    )


def item_in_use() -> AppError:
    return ConflictError(
        code="ITEM_IN_USE", message="Este insumo é usado em fichas técnicas e não pode ser excluído."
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


# --- separation (Inventory 18) ----------------------------------------------------------------


def lot_expired(message: str = "Lote vencido: não pode ser separado.", field: str | None = None) -> AppError:
    return ConflictError(code="LOT_EXPIRED", message=message, field=field)


def portion_not_found() -> AppError:
    return NotFoundError(code="PORTION_NOT_FOUND", message="Porção não encontrada neste lote.")


def portion_already_separated(label: str, by: str, at_iso: str) -> AppError:
    """The date goes in `details` (ISO, UTC): the screen shows it in the device time zone
    (decision 41), as the message cannot."""
    return ConflictError(
        code="PORTION_ALREADY_SEPARATED",
        message=f"{label} já separada por {by}.",
        details=[ErrorDetail(field="separated_at", message=at_iso), ErrorDetail(field="separated_by", message=by)],
    )


def portion_used() -> AppError:
    return ConflictError(code="PORTION_USED", message="Esta porção já foi usada.")


def portion_replaced() -> AppError:
    return ConflictError(code="PORTION_REPLACED", message="Etiqueta substituída: use a etiqueta da sobra.")


def portion_label_pending() -> AppError:
    return ConflictError(code="PORTION_LABEL_PENDING", message="Imprima a etiqueta antes de usar.")


def portions_required() -> AppError:
    # A portioned lot is separated by its labels (decision 60): the screen reads or picks them
    return _unprocessable("PORTIONS_REQUIRED", "Leia ou escolha as porções deste lote.", "portion_numbers")


def insufficient_stored_stock(available: Decimal, unit: Unit, *, in_lot: bool = True, field: str = "quantity") -> AppError:
    where = "guardados neste lote" if in_lot else "guardados sem lote"
    return ConflictError(
        code="INSUFFICIENT_STORED_STOCK", message=f"Só {format_quantity(available, unit)} {where}.", field=field
    )


def item_not_semi_prepared() -> AppError:
    return _unprocessable("ITEM_NOT_SEMI_PREPARED", "Só insumo semi-preparado é separado.", "item_id")


def return_total_mismatch(returned: Decimal, separated: Decimal, unit: Unit) -> AppError:
    return _unprocessable(
        "RETURN_TOTAL_MISMATCH",
        f"A devolução soma {format_quantity(returned, unit)}, mas há {format_quantity(separated, unit)} separados deste lote.",
        "portions",
    )


def separated_expired_not_returnable() -> AppError:
    return ConflictError(
        code="SEPARATED_EXPIRED_NOT_RETURNABLE", message="Separado vencido não volta ao estoque: registre a perda."
    )


def separated_not_expired() -> AppError:
    return ConflictError(code="SEPARATED_NOT_EXPIRED", message="Este separado ainda está na validade.")


def nothing_separated() -> AppError:
    return ConflictError(code="NOTHING_SEPARATED", message="Não há nada separado deste lote.")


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


def label_quantity_required() -> AppError:
    return _unprocessable("LABEL_QUANTITY_REQUIRED", "Informe a quantidade.", "quantity")


def label_quantity_not_allowed() -> AppError:
    return _unprocessable("LABEL_QUANTITY_NOT_ALLOWED", "Esta etiqueta sai inteira.", "quantity")


def label_quantity_invalid() -> AppError:
    return _unprocessable("LABEL_QUANTITY_INVALID", "Use uma quantidade inteira em g ou ml.", "quantity")


def label_quantity_exceeds_lot() -> AppError:
    # Never says what is left: the cook sees no balance (count decision 122)
    return ConflictError(
        code="LABEL_QUANTITY_EXCEEDS_LOT", message="O lote não tem essa quantidade.", field="quantity"
    )


def label_correction_invalid() -> AppError:
    return _unprocessable("LABEL_CORRECTION_INVALID", "Esta leitura não pode ser corrigida.", "corrects_use_id")


def label_use_not_found() -> AppError:
    # Also for a reading of another company
    return NotFoundError(code="LABEL_USE_NOT_FOUND", message="Leitura não encontrada.")


def label_return_expired() -> AppError:
    return ConflictError(
        code="LABEL_RETURN_EXPIRED",
        message=(
            f"Passou do prazo de {LABEL_RETURN_HOURS} horas: só o administrador devolve, com senha e justificativa."
        ),
    )


def label_return_counted() -> AppError:
    return ConflictError(
        code="LABEL_RETURN_COUNTED", message="Este insumo já foi contado depois da leitura: vale a contagem."
    )


def label_return_not_allowed() -> AppError:
    return ConflictError(code="LABEL_RETURN_NOT_ALLOWED", message="Esta leitura não pode ser devolvida.")


def label_return_exceeds_use() -> AppError:
    return ConflictError(
        code="LABEL_RETURN_EXCEEDS_USE", message="A quantidade passa do que resta desta leitura.", field="quantity"
    )


def label_leftover_invalid() -> AppError:
    return _unprocessable("LABEL_LEFTOVER_INVALID", "Não dá para etiquetar esta sobra.", "quantity")
