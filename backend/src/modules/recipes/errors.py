# Error codes of the recipes module. Codes are stable (the frontend relies on them);
# messages are shown to the end user, hence PT-BR. Category codes are the same as the
# inventory's, on the module's own routes (Tech-spec 01 D1).
from math import ceil

from fastapi import status

from src.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from src.modules.recipes.constants import (
    CATEGORIES_PER_RECIPE_GROUP_MAX,
    CATEGORY_LIMIT_PER_COMPANY,
    IMPORT_MAX_RECIPES,
    MAX_SUB_RECIPE_LEVELS,
)
from src.modules.recipes.database.model import RecipeType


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


# --- category groups (Tech-spec 20) ----------------------------------------------------------

_GROUP_LABEL = {"dish": "Pratos", "production": "Preparos"}


def recipe_group_category_limit_reached() -> AppError:
    return ConflictError(
        code="RECIPE_GROUP_CATEGORY_LIMIT_REACHED",
        message=(
            f"Limite de {CATEGORIES_PER_RECIPE_GROUP_MAX} categorias neste grupo atingido. "
            "Desvincule uma categoria antes de adicionar outra."
        ),
    )


def category_already_in_recipe_group() -> AppError:
    return ConflictError(code="CATEGORY_ALREADY_IN_RECIPE_GROUP", message="Esta categoria já está neste grupo.")


def category_in_use_in_recipe_group() -> AppError:
    return ConflictError(
        code="CATEGORY_IN_USE_IN_RECIPE_GROUP",
        message=(
            "Esta categoria tem fichas deste grupo e não pode ser desvinculada. "
            "Troque a categoria dessas fichas antes."
        ),
    )


def category_not_in_recipe_group(group: str) -> AppError:
    return _unprocessable(
        "CATEGORY_NOT_IN_RECIPE_GROUP",
        f"Esta categoria não está no grupo {_GROUP_LABEL[group]}. Escolha outra ou vincule-a em Categorias de Ficha.",
        "category_id",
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
        f"A composição passa do limite de {MAX_SUB_RECIPE_LEVELS} níveis de preparos.",
        "items",
    )


# --- recipes (Tech-spec 03) -------------------------------------------------------------------


def recipe_not_found() -> AppError:
    # Also for a recipe of another company: nothing about it is revealed
    return NotFoundError(code="RECIPE_NOT_FOUND", message="Ficha técnica não encontrada.")


# --- deletion (Tech-spec 33) ------------------------------------------------------------------

_NAMES_SHOWN = 3


def _listed(names: list[str]) -> str:
    """"A", "A e B", "A, B e C"; above three, "A, B, C e mais 2"."""
    if len(names) > _NAMES_SHOWN:
        return f"{', '.join(names[:_NAMES_SHOWN])} e mais {len(names) - _NAMES_SHOWN}"
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])} e {names[-1]}"


def recipe_used_in_composition(names: list[str]) -> AppError:
    return ConflictError(
        code="RECIPE_USED_IN_COMPOSITION",
        message=(
            f"Este preparo está na composição de {_listed(names)} e não pode ser excluído."
            " Tire-o dessas fichas ou inative-o."
        ),
    )


def recipe_in_use(recipe_type: RecipeType) -> AppError:
    """Only a preparation opens orders and only a dish is sold: the type says why (D1)."""
    message = (
        "Este preparo já teve ordem de produção e não pode ser excluído. Inative-o."
        if recipe_type == RecipeType.SUB_RECIPE
        else "Este prato já entrou em vendas ou está ligado a um produto do caixa e não pode ser excluído. Inative-o."
    )
    return ConflictError(code="RECIPE_IN_USE", message=message)


def recipe_item_in_use() -> AppError:
    return ConflictError(
        code="RECIPE_ITEM_IN_USE",
        message=(
            "O insumo deste preparo já tem movimentação, lote ou contagem no Estoque."
            " A ficha não pode ser excluída. Inative-a."
        ),
    )


def recipe_already_exists(*, inactive: bool) -> AppError:
    message = (
        "Já existe uma ficha inativa com este nome. Reative-a em vez de cadastrar outra."
        if inactive
        else "Já existe uma ficha com este nome."
    )
    return ConflictError(code="RECIPE_ALREADY_EXISTS", message=message, field="name")


def item_already_exists(*, inactive: bool) -> AppError:
    # The item of a sub-recipe takes its name (tech-spec decision 7)
    message = "Já existe um insumo inativo com este nome." if inactive else "Já existe um insumo com este nome."
    return ConflictError(code="ITEM_ALREADY_EXISTS", message=message, field="name")


def category_not_found_for_recipe() -> AppError:
    # Same code as the category routes, attached to the field of the recipe form
    return NotFoundError(code="CATEGORY_NOT_FOUND", message="Categoria não encontrada.", field="category_id")


def composition_item_not_found(index: int) -> AppError:
    return _unprocessable(
        "COMPOSITION_ITEM_NOT_FOUND", "Insumo não encontrado.", f"items.{index}.inventory_item_id"
    )


def composition_item_inactive(index: int) -> AppError:
    return _unprocessable(
        "COMPOSITION_ITEM_INACTIVE",
        "Este insumo está inativo. Escolha outro ou reative-o no estoque.",
        f"items.{index}.inventory_item_id",
    )


def duplicate_item(index: int) -> AppError:
    return _unprocessable(
        "DUPLICATE_ITEM",
        "Este insumo já está na composição. Ajuste a quantidade da linha existente.",
        f"items.{index}.inventory_item_id",
    )


def unit_not_allowed(index: int) -> AppError:
    return _unprocessable(
        "UNIT_NOT_ALLOWED", "Esta unidade não combina com a unidade do insumo.", f"items.{index}.unit"
    )


def net_quantity_zero(index: int) -> AppError:
    return _unprocessable(
        "NET_QUANTITY_ZERO",
        "Com este fator, a quantidade líquida fica zerada.",
        f"items.{index}.correction_factor",
    )


def theoretical_cost_required() -> AppError:
    # Agreement P2 (Tech-spec 03 D2): an initial balance at R$ 0 would zero the average cost
    return _unprocessable(
        "THEORETICAL_COST_REQUIRED",
        "Os insumos ainda não têm custo. Salve sem estoque inicial e lance um ajuste no estoque depois.",
        "initial_stock",
    )


def field_not_applicable(field: str) -> AppError:
    return _unprocessable("FIELD_NOT_APPLICABLE", "Este campo não se aplica a este tipo de ficha.", field)


def final_dish_yield_fixed(field: str) -> AppError:
    # Tech-spec 13: a dish is always 1 dish; dishes saved before keep what they had
    return _unprocessable("FINAL_DISH_YIELD_FIXED", "Prato rende sempre 1 prato.", field)


# --- a dish saved with more than 1 portion (Tech-spec 28) -------------------------------------


def recipe_not_final_dish() -> AppError:
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="RECIPE_NOT_FINAL_DISH",
        message="Só a ficha de um prato pode ser dividida.",
    )


def recipe_portions_changed() -> AppError:
    return ConflictError(
        code="RECIPE_PORTIONS_CHANGED", message="Esta ficha mudou. Abra de novo para ver como está."
    )


def single_dish_quantity_zero(names: list[str]) -> AppError:
    shown = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} e {names[-1]}"
    return AppError(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        code="SINGLE_DISH_QUANTITY_ZERO",
        message=f"A quantidade de {shown} fica zerada depois de dividir. Ajuste a ficha antes.",
    )


# --- list (Tech-spec 04) ----------------------------------------------------------------------


def health_filter_forbidden() -> AppError:
    # The health band reveals the CMV (decision 31): same code and text as the auth's 403
    return ForbiddenError(code="FORBIDDEN_ROLE", message="Operação não autorizada para o seu perfil de acesso.")


# --- shelf lives (Tech-spec 10) ---------------------------------------------------------------


def shelf_life_required() -> AppError:
    return _unprocessable("SHELF_LIFE_REQUIRED", "Cadastre pelo menos um modo de conservação.", "shelf_lives")


def shelf_life_above_max(index: int, ceiling: str) -> AppError:
    return _unprocessable("SHELF_LIFE_ABOVE_MAX", f"Acima do teto do modo ({ceiling}).", f"shelf_lives.{index}.value")


def conservation_mode_not_found(index: int) -> AppError:
    # A value of the form: 422 with the field, as the composition lines treat items
    return _unprocessable(
        "CONSERVATION_MODE_NOT_FOUND",
        "Modo de conservação não encontrado.",
        f"shelf_lives.{index}.conservation_mode_id",
    )


def conservation_mode_inactive(index: int) -> AppError:
    return _unprocessable(
        "CONSERVATION_MODE_INACTIVE",
        "Este modo de conservação está inativo.",
        f"shelf_lives.{index}.conservation_mode_id",
    )


def duplicate_conservation_mode(index: int) -> AppError:
    return _unprocessable(
        "DUPLICATE_CONSERVATION_MODE", "Este modo já está na ficha.", f"shelf_lives.{index}.conservation_mode_id"
    )


# --- change of the unit of an item (Tech-spec 23) ---------------------------------------------


def unit_change_zero_quantity(names: list[str]) -> AppError:
    return ConflictError(
        code="UNIT_CHANGE_ZERO_QUANTITY",
        message=f"A quantidade ficou zerada em: {', '.join(names)}. Informe a quantidade nova.",
    )


def unit_change_recipe_invalid(index: int) -> AppError:
    # Also for a recipe of another company: nothing about it is revealed
    return _unprocessable(
        "UNIT_CHANGE_RECIPE_INVALID", "Esta ficha não usa o insumo. Confira de novo.", f"recipes.{index}.recipe_id"
    )


def unit_change_quantity_invalid(index: int) -> AppError:
    return _unprocessable(
        "VALIDATION_ERROR",
        "Informe uma quantidade maior que zero: g e ml sem casas decimais, un com até 3.",
        f"recipes.{index}.quantity",
    )


# --- import (Tech-spec 26 §4.2) ----------------------------------------------------------------
# The first three are the FileErrors of core/tabular.py: this module is the implementation.

_COUNT_WORDS = {2: "dois", 3: "três", 4: "quatro", 5: "cinco", 6: "seis", 7: "sete", 8: "oito", 9: "nove", 10: "dez"}


def import_file_unsupported() -> AppError:
    return _unprocessable("IMPORT_FILE_UNSUPPORTED", "Envie um arquivo Excel (.xlsx) no modelo do RistoApp.", "file")


def import_file_too_large() -> AppError:
    return _unprocessable("IMPORT_FILE_TOO_LARGE", "O arquivo excede o limite de 5 MB.", "file")


def import_too_many_rows() -> AppError:
    return _unprocessable(
        "IMPORT_TOO_MANY_ROWS", "O arquivo tem mais de 5.000 linhas preenchidas. Divida em mais arquivos.", "file"
    )


def import_file_required() -> AppError:
    return _unprocessable("IMPORT_FILE_REQUIRED", "Selecione um arquivo Excel.", "file")


def import_template_invalid() -> AppError:
    return _unprocessable(
        "IMPORT_TEMPLATE_INVALID",
        "Este arquivo não está no modelo atual. Baixe o modelo novo e copie os dados para ele. Nada foi cadastrado.",
        "file",
    )


def import_too_many_recipes(count: int) -> AppError:
    files = ceil(count / IMPORT_MAX_RECIPES)
    return _unprocessable(
        "IMPORT_TOO_MANY_RECIPES",
        f"O arquivo tem {count} fichas e o limite é {IMPORT_MAX_RECIPES}. "
        f"Divida em {_COUNT_WORDS.get(files, files)} arquivos.",
        "file",
    )


def import_empty() -> AppError:
    return _unprocessable("IMPORT_EMPTY", "Nenhuma ficha preenchida nas abas Preparos e Pratos.", "file")


def import_changed() -> AppError:
    return ConflictError(
        code="IMPORT_CHANGED",
        message=(
            "Os cadastros mudaram desde a conferência. Nada foi cadastrado. Confira de novo para ver o que mudou."
        ),
    )


def import_selection_invalid() -> AppError:
    return _unprocessable(
        "IMPORT_SELECTION_INVALID",
        "Marque ao menos uma ficha pronta, junto com os preparos que ela usa.",
        "ids",
    )


def import_request_invalid() -> AppError:
    return _unprocessable("IMPORT_REQUEST_INVALID", "Envio inválido. Selecione o arquivo outra vez.", "file")
