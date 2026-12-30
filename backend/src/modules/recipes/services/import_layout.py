"""The sheets and columns of the import workbook, version 2 (Tech-spec 25 §6.1; the names follow the ADR-005).

One definition for writing the template and for reading it back (D1): the titles, the keys and the
limits can't drift apart. Pure data: no openpyxl and no database. The texts are shown to the end
user, hence PT-BR.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from src.modules.recipes.constants import (
    DESCRIPTION_MAX_LENGTH,
    RECIPE_NAME_MAX_LENGTH,
    SERVING_CONTAINER_MAX_LENGTH,
    STEP_TEXT_MAX_LENGTH,
)

TEMPLATE_ID = "ristoapp-recipes"
TEMPLATE_VERSION = 2  # 1: the sheets had other names; it is refused, as the template in blocks
KEY_ROW = 3
HEADER_ROW = 4
FIRST_ROW = 5
META_SHEET = "_ristoapp"
START_SHEET = "Comece aqui"
LISTS_SHEET = "Listas"

UNIT_LABELS = ("kg", "g", "L", "ml", "un")


@dataclass(frozen=True, slots=True)
class Column:
    key: str  # "lines.gross"; "lines.auto_7" for a calculated one
    title: str  # as shown, without the " *"
    kind: Literal["required", "optional", "auto"]
    width: int
    hint: str = ""
    # Limits of the approved model, for the Excel validation and for the preview (Tech-spec 26 §6.3)
    minimum: Decimal | None = None
    maximum: Decimal | None = None
    places: int | None = None  # 0 = whole number; None = text
    max_length: int | None = None
    options: str | None = None  # defined name or literal list
    options_warn_only: bool = False

    @property
    def field(self) -> str:
        """The key without the prefix of the sheet: "gross"."""
        return self.key.partition(".")[2]


@dataclass(frozen=True, slots=True)
class Sheet:
    title: str
    intro: str
    columns: tuple[Column, ...]
    last_row: int

    def column(self, field: str) -> Column:
        return next(column for column in self.columns if column.field == field)


_QUANTITY_MAX = Decimal("999999.999")
_QUANTITY_MIN = Decimal("0.001")
_MONEY_MAX = Decimal(9999999)
_ZERO = Decimal(0)
_ONE = Decimal(1)

PRODUCTIONS = Sheet(
    title="Preparos",
    intro=(
        "Molhos, massas, bases e tudo que a cozinha prepara e guarda no estoque. "
        "Uma linha por preparo, com as quantidades do lote inteiro."
    ),
    last_row=204,
    columns=(
        Column(
            "productions.name", "Nome do preparo", "required", 32, max_length=RECIPE_NAME_MAX_LENGTH,
            hint="Como vai aparecer no RistoApp. Não pode repetir o nome de outra ficha ou insumo.",
        ),
        Column(
            "productions.category", "Categoria", "required", 25, options="categorias_producao",
            hint="Escolha uma categoria do grupo Preparos.",
        ),
        Column(
            "productions.control_unit", "Unidade", "required", 11, options="kg,L,un",
            hint="kg, L ou un: a unidade em que o preparo é guardado no estoque.",
        ),
        Column(
            "productions.yield_quantity", "Quantidade produzida", "required", 16,
            minimum=_QUANTITY_MIN, maximum=_QUANTITY_MAX, places=3,
            hint="Quanto o lote rende, na unidade escolhida. Ex.: 8 (kg).",
        ),
        Column(
            "productions.portions", "Porções do lote", "optional", 13, minimum=_ONE, maximum=Decimal(9999), places=0,
            hint="Quantas porções o lote rende. Vazio vale 1.",
        ),
        Column(
            "productions.prep_time_minutes", "Tempo de preparo (min)", "optional", 16,
            minimum=_ZERO, maximum=Decimal(5999), places=0,
            hint="Minutos inteiros. 1 h 30 vira 90.",
        ),
        Column(
            "productions.labor_cost", "Mão de obra do lote (R$)", "optional", 17,
            minimum=_ZERO, maximum=_MONEY_MAX, places=2,
            hint="Valor em reais do lote inteiro.",
        ),
        Column(
            "productions.losses_cost", "Perdas do lote (R$)", "optional", 15,
            minimum=_ZERO, maximum=_MONEY_MAX, places=2,
            hint="Valor em reais do lote inteiro.",
        ),
        Column(
            "productions.min_stock", "Estoque mínimo", "optional", 13,
            minimum=_ZERO, maximum=_QUANTITY_MAX, places=3,
            hint="Na unidade do preparo. Pode ficar vazio e ser definido depois no Estoque.",
        ),
        Column(
            "productions.max_stock", "Estoque máximo", "optional", 13,
            minimum=_QUANTITY_MIN, maximum=_QUANTITY_MAX, places=3,
            hint="Maior que o mínimo. Pode ficar vazio.",
        ),
        Column(
            "productions.description", "Descrição", "optional", 48, max_length=DESCRIPTION_MAX_LENGTH,
            hint="Observações da ficha. Até 1.000 letras.",
        ),
        Column("productions.auto_12", "Conferência", "auto", 34),
    ),
)

DISHES = Sheet(
    title="Pratos",
    intro=(
        "O que é vendido ao cliente. Uma linha por prato. Se a ficha rende mais de 1 prato, "
        "diga quantos: o RistoApp divide para você."
    ),
    last_row=204,
    columns=(
        Column(
            "dishes.name", "Nome do prato", "required", 32, max_length=RECIPE_NAME_MAX_LENGTH,
            hint="Como vai aparecer no RistoApp. Não pode repetir o nome de outra ficha.",
        ),
        Column(
            "dishes.category", "Categoria", "required", 22, options="categorias_pratos",
            hint="Escolha uma categoria do grupo Pratos.",
        ),
        Column(
            "dishes.menu_price", "Preço de venda (R$)", "required", 17,
            minimum=Decimal("0.01"), maximum=_MONEY_MAX, places=2,
            hint="Preço de 1 prato. Não é dividido pelo rendimento.",
        ),
        Column(
            "dishes.batch_dishes", "Rende quantos pratos", "optional", 16,
            minimum=_ONE, maximum=Decimal(9999), places=0,
            hint="Quantos pratos saem com os insumos que você lançou. Vazio vale 1.",
        ),
        Column(
            "dishes.markup", "Markup", "optional", 10, minimum=Decimal("0.01"), maximum=Decimal("999.99"), places=2,
            hint="Vazio vale 2,80.",
        ),
        Column(
            "dishes.serving_container", "Recipiente de serviço", "optional", 24, max_length=SERVING_CONTAINER_MAX_LENGTH,
            hint="Onde o prato é servido ou enviado. Ex.: Marmita 500 ml.",
        ),
        Column(
            "dishes.prep_time_minutes", "Tempo de preparo (min)", "optional", 16,
            minimum=_ZERO, maximum=Decimal(5999), places=0,
            hint="Minutos inteiros. 1 h 30 vira 90.",
        ),
        Column(
            "dishes.labor_cost", "Mão de obra (R$)", "optional", 15, minimum=_ZERO, maximum=_MONEY_MAX, places=2,
            hint="Valor da ficha inteira. O RistoApp divide pelo rendimento.",
        ),
        Column(
            "dishes.additional_costs", "Gastos adicionais (R$)", "optional", 16,
            minimum=_ZERO, maximum=_MONEY_MAX, places=2,
            hint="Embalagem, gás e outros, da ficha inteira. O RistoApp divide pelo rendimento.",
        ),
        Column(
            "dishes.description", "Descrição", "optional", 48, max_length=DESCRIPTION_MAX_LENGTH,
            hint="Observações da ficha. Até 1.000 letras.",
        ),
        Column("dishes.auto_11", "Conferência", "auto", 34),
    ),
)

LINES = Sheet(
    title="Insumos",
    intro=(
        "O que vai em cada ficha. Uma linha por insumo. "
        "Um prato pode usar um preparo desta planilha: escolha pelo nome."
    ),
    last_row=2004,
    columns=(
        Column(
            "lines.recipe", "Ficha", "required", 32, options="fichas", options_warn_only=True,
            hint="Escolha o preparo ou o prato que você cadastrou nas outras abas.",
        ),
        Column(
            "lines.item", "Insumo ou preparo", "required", 32, options="insumos", options_warn_only=True,
            hint="Escolha um insumo do Estoque ou um preparo desta planilha.",
        ),
        Column("lines.unit", "Unidade", "required", 11, options="unidades", hint="kg, g, L, ml ou un."),
        Column(
            "lines.gross", "Quantidade bruta", "required", 14,
            minimum=_QUANTITY_MIN, maximum=_QUANTITY_MAX, places=3,
            hint="Antes de limpar e aparar.",
        ),
        Column(
            "lines.net", "Quantidade líquida", "optional", 14,
            minimum=_QUANTITY_MIN, maximum=_QUANTITY_MAX, places=3,
            hint="Depois de limpar e aparar. Preencha esta ou o fator de correção.",
        ),
        Column(
            "lines.correction_factor", "Fator de correção", "optional", 12,
            minimum=_ONE, maximum=Decimal("99.99"), places=2,
            hint="A partir de 1,00. Vazio, vale o do cadastro do insumo.",
        ),
        Column("lines.auto_7", "Unidade no estoque", "auto", 12),
        Column("lines.auto_8", "Conferência", "auto", 34),
    ),
)

SHELF_LIVES = Sheet(
    title="Conservação",
    intro=(
        "Como cada preparo é guardado e por quanto tempo. "
        "Todo preparo precisa de ao menos uma linha; a primeira é o modo padrão."
    ),
    last_row=604,
    columns=(
        Column(
            "shelf_lives.recipe", "Preparo", "required", 32, options="producoes", options_warn_only=True,
            hint="Escolha um preparo da aba Preparos.",
        ),
        Column(
            "shelf_lives.mode", "Modo de conservação", "required", 24, options="modos",
            hint="Escolha um modo ativo da sua empresa.",
        ),
        Column(
            "shelf_lives.value", "Prazo", "optional", 10, minimum=_ONE, maximum=Decimal(8760), places=0,
            hint="Número inteiro. Vazio, vale o prazo padrão do modo.",
        ),
        Column(
            "shelf_lives.unit", "Horas ou dias", "optional", 13, options="horas,dias",
            hint="Preencha junto com o prazo.",
        ),
        Column("shelf_lives.auto_5", "Prazo padrão do modo", "auto", 16),
        Column("shelf_lives.auto_6", "Prazo máximo", "auto", 16),
    ),
)

STEPS = Sheet(
    title="Modo de preparo",
    intro="Opcional. Uma linha por passo, na ordem em que a cozinha faz.",
    last_row=1004,
    columns=(
        Column(
            "steps.recipe", "Ficha", "required", 32, options="fichas", options_warn_only=True,
            hint="Escolha o preparo ou o prato.",
        ),
        Column(
            "steps.text", "Passo", "required", 90, max_length=STEP_TEXT_MAX_LENGTH,
            hint="Um passo por linha. Até 2.000 letras.",
        ),
        Column("steps.auto_3", "Ordem", "auto", 9),
    ),
)

SHEETS: tuple[Sheet, ...] = (PRODUCTIONS, DISHES, LINES, SHELF_LIVES, STEPS)
