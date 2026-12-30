"""The import workbook with the lists of the company (Tech-spec 25). Structure, texts and formulas
are the approved model's (.agent/docs/tech-spec/MODELO-PLANILHA-IMPORTACAO.md)."""

import io
from dataclasses import dataclass

from openpyxl import Workbook
from openpyxl.cell import Cell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import RecipeGroup
from src.modules.recipes.services.import_layout import (
    FIRST_ROW,
    HEADER_ROW,
    KEY_ROW,
    LISTS_SHEET,
    META_SHEET,
    SHEETS,
    START_SHEET,
    TEMPLATE_ID,
    TEMPLATE_VERSION,
    UNIT_LABELS,
    Column,
    Sheet,
)
from src.modules.recipes.services.import_values import unit_label

RED, SLATE, LIGHT, DARK, TAB_GREY = "FFDC2626", "FF475569", "FFE2E8F0", "FF0F172A", "FFCBD5E1"
WHITE = "FFFFFFFF"
_HEADER_FILL = {"required": RED, "optional": SLATE, "auto": LIGHT}
_NUMBER_FORMAT = {0: "0", 2: "#,##0.00", 3: "General"}  # "0.###" shows 8 as "8,"
_NO_CEILING = "Sem limite"

# Lists!K repeats the names of the two recipe sheets; Lists!L adds the productions to the items
_RECIPE_ROWS = 400
_PRODUCTION_ROWS = 200

_PRODUCTION_NAMES = "'Produções'!$A$5:$A$204"
_DISH_NAMES = "'Pratos'!$A$5:$A$204"
_LINE_RECIPES = "'Ingredientes'!$A$5:$A$2004"
_SHELF_LIFE_RECIPES = "'Conservação'!$A$5:$A$604"


@dataclass(frozen=True, slots=True)
class TemplateLists:
    items: list[tuple[str, str]]  # (name, unit label)
    dish_categories: list[str]
    production_categories: list[str]
    modes: list[tuple[str, str, str, str]]  # (name, temperature, default period, ceiling)


async def load_lists(session: AsyncSession, ctx: SecurityContext) -> TemplateLists:
    """Only the active registrations of the company, by name; no cost and no balance (decision 3)."""

    async def categories(group: RecipeGroup) -> list[str]:
        rows = await repository.list_active_categories(session, company_id=ctx.company_id, group=group)
        return [row.name for row in rows]

    items = await inventory_public.get_item_catalog(session, ctx)
    modes = await inventory_public.get_conservation_mode_catalog(session, ctx)
    describe = inventory_public.describe_shelf_life
    return TemplateLists(
        items=[(item.name, unit_label(item.unit)) for item in items if item.is_active],
        dish_categories=await categories(RecipeGroup.DISH),
        production_categories=await categories(RecipeGroup.PRODUCTION),
        modes=[
            (
                mode.name,
                mode.temperature_range,
                describe(mode.default_shelf_life.hours),
                describe(mode.max_shelf_life.hours) if mode.max_shelf_life else _NO_CEILING,
            )
            for mode in modes
            if mode.is_active
        ],
    )


def write_text(cell: Cell, value: str) -> None:
    """Company data is always text: a name such as "=1+1" must never run as a formula."""
    cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)  # openpyxl refuses the control characters
    cell.data_type = "s"


@dataclass(frozen=True, slots=True)
class _Ranges:
    """Absolute ranges of the lists, as long as the company's data (at least one line)."""

    lists: TemplateLists

    def _range(self, letter: str, size: int) -> str:
        return f"Listas!${letter}$5:${letter}${FIRST_ROW - 1 + max(size, 1)}"

    @property
    def items(self) -> str:
        return self._range("A", len(self.lists.items))

    @property
    def item_units(self) -> str:
        return self._range("B", len(self.lists.items))

    @property
    def dish_categories(self) -> str:
        return self._range("C", len(self.lists.dish_categories))

    @property
    def production_categories(self) -> str:
        return self._range("D", len(self.lists.production_categories))

    @property
    def units(self) -> str:
        return self._range("E", len(UNIT_LABELS))

    def modes(self, letter: str) -> str:
        return self._range(letter, len(self.lists.modes))

    @property
    def all_items(self) -> str:
        return self._range("L", len(self.lists.items) + _PRODUCTION_ROWS)

    @property
    def recipes(self) -> str:
        return self._range("K", _RECIPE_ROWS)


def _formulas(ranges: _Ranges) -> dict[str, str]:
    """By column key, with {r} for the line."""
    in_both = f"COUNTIF({_PRODUCTION_NAMES},A{{r}})+COUNTIF({_DISH_NAMES},A{{r}})"
    mode_names = ranges.modes("F")
    return {
        "productions.auto_12": (
            f'=IF(TRIM(A{{r}})="","",IF({in_both}>1,"Nome repetido",'
            f'IF(COUNTIF({ranges.items},A{{r}})>0,"Já existe no Estoque",'
            'IF(B{r}="","Falta a categoria",IF(C{r}="","Falta a unidade",IF(D{r}="","Falta a quantidade produzida",'
            f'IF(COUNTIF({_LINE_RECIPES},A{{r}})=0,"Falta lançar os ingredientes",'
            f'IF(COUNTIF({_SHELF_LIFE_RECIPES},A{{r}})=0,"Falta a conservação",'
            'IF(AND(I{r}<>"",J{r}<>"",J{r}<=I{r}),"Máximo deve passar do mínimo","Pronta")))))))))'
        ),
        "dishes.auto_11": (
            f'=IF(TRIM(A{{r}})="","",IF({in_both}>1,"Nome repetido",'
            'IF(B{r}="","Falta a categoria",IF(C{r}="","Falta o preço no cardápio",'
            f'IF(COUNTIF({_LINE_RECIPES},A{{r}})=0,"Falta lançar os ingredientes",'
            'IF(N(D{r})>1,"Pronto: será dividido por "&D{r},"Pronto"))))))'
        ),
        "lines.auto_7": (
            f'=IF(B{{r}}="","",IFERROR(INDEX({ranges.item_units},MATCH(B{{r}},{ranges.items},0)),'
            f"IFERROR(INDEX('Produções'!$C$5:$C$204,MATCH(B{{r}},{_PRODUCTION_NAMES},0)),\"\")))"
        ),
        "lines.auto_8": (
            '=IF(AND(A{r}="",B{r}=""),"",IF(A{r}="","Falta a ficha",'
            f'IF({in_both}=0,"Ficha não está nas abas",IF(B{{r}}="","Falta o insumo",'
            # Only a production: a dish sold as it comes (water, soda) has the name of its item
            f'IF(AND(A{{r}}=B{{r}},COUNTIF({_PRODUCTION_NAMES},B{{r}})>0),"A ficha não pode usar ela mesma",'
            f'IF(COUNTIF({ranges.items},B{{r}})+COUNTIF({_PRODUCTION_NAMES},B{{r}})=0,"Insumo não cadastrado",'
            'IF(C{r}="","Falta a unidade",IF(D{r}="","Falta a quantidade bruta",'
            'IF(N(E{r})>N(D{r}),"Líquida maior que a bruta",'
            'IF(AND(E{r}<>"",F{r}<>""),IF(ABS(D{r}/E{r}-F{r})>0.01,"Líquida e fator não batem","Pronto"),"Pronto"))))))))))'
        ),
        "shelf_lives.auto_5": (
            f'=IF(B{{r}}="","",IFERROR(INDEX({ranges.modes("H")},MATCH(B{{r}},{mode_names},0)),"Modo não cadastrado"))'
        ),
        "shelf_lives.auto_6": (
            f'=IF(B{{r}}="","",IFERROR(INDEX({ranges.modes("I")},MATCH(B{{r}},{mode_names},0)),"Modo não cadastrado"))'
        ),
        "steps.auto_3": '=IF(A{r}="","",COUNTIF(A$5:A{r},A{r}))',
    }


def _head(page: Worksheet, title: str, intro: str) -> None:
    page["A1"].value = title
    page["A1"].font = Font(name="Arial", size=16, bold=True, color=DARK)
    page["A2"].value = intro
    page["A2"].font = Font(name="Arial", size=10, color=SLATE)
    page.sheet_view.showGridLines = page.title != START_SHEET


def _header(cell: Cell, title: str, kind: str) -> None:
    cell.value = f"{title} *" if kind == "required" else title
    cell.font = Font(name="Arial", size=10, bold=True, color=DARK if kind == "auto" else WHITE)
    cell.fill = PatternFill("solid", fgColor=_HEADER_FILL[kind])
    cell.alignment = Alignment(vertical="center", wrap_text=True)


def _validation(column: Column) -> DataValidation:
    shown = {
        "allow_blank": True,
        "showInputMessage": True,
        "showErrorMessage": True,
        "promptTitle": column.title,
        "prompt": column.hint,
        "errorTitle": "Confira este campo",
        "error": column.hint,
        "errorStyle": "warning" if column.options_warn_only else "stop",
    }
    if column.options is not None:
        source = f'"{column.options}"' if "," in column.options else column.options
        return DataValidation(type="list", formula1=source, **shown)
    if column.places is None:
        return DataValidation(type="textLength", operator="lessThanOrEqual", formula1=str(column.max_length), **shown)
    return DataValidation(
        type="decimal" if column.places else "whole",
        operator="between",
        formula1=str(column.minimum),
        formula2=str(column.maximum),
        **shown,
    )


def _fill_sheet(page: Worksheet, sheet: Sheet, formulas: dict[str, str]) -> None:
    _head(page, sheet.title, sheet.intro)
    page.row_dimensions[KEY_ROW].hidden = True
    page.row_dimensions[HEADER_ROW].height = 32
    page.freeze_panes = f"B{FIRST_ROW}"
    body = Font(name="Arial", size=10, color=DARK)
    calculated = Font(name="Arial", size=10, color=SLATE)
    for index, column in enumerate(sheet.columns, 1):
        letter = get_column_letter(index)
        page.cell(KEY_ROW, index, column.key)
        _header(page.cell(HEADER_ROW, index), column.title, column.kind)
        page.column_dimensions[letter].width = column.width
        if column.kind == "auto":
            formula = formulas[column.key]
            for row in range(FIRST_ROW, sheet.last_row + 1):
                page.cell(row, index, formula.replace("{r}", str(row))).font = calculated
            continue
        number_format = _NUMBER_FORMAT[column.places] if column.places is not None else "General"
        for row in range(FIRST_ROW, sheet.last_row + 1):
            cell = page.cell(row, index)
            cell.font = body
            cell.number_format = number_format
        rule = _validation(column)
        rule.add(f"{letter}{FIRST_ROW}:{letter}{sheet.last_row}")
        page.add_data_validation(rule)


_LIST_COLUMNS = (
    ("A", "Insumos do Estoque", 32),
    ("B", "Unidade no estoque", 12),
    ("C", "Categorias de Pratos", 25),
    ("D", "Categorias de Produção", 25),
    ("E", "Unidades", 11),
    ("F", "Modos de conservação", 24),
    ("G", "Temperatura", 16),
    ("H", "Prazo padrão", 16),
    ("I", "Prazo máximo", 16),
    ("K", "Fichas (auxiliar)", 32),
    ("L", "Insumos e produções (auxiliar)", 32),
)


def _fill_lists(page: Worksheet, lists: TemplateLists) -> None:
    _head(page, LISTS_SHEET, "Cadastros ativos da sua empresa quando o modelo foi baixado. Só leitura.")
    page.freeze_panes = f"A{FIRST_ROW}"
    for letter, title, width in _LIST_COLUMNS:
        _header(page[f"{letter}{HEADER_ROW}"], title, "auto")
        page.column_dimensions[letter].width = width
    page.column_dimensions["K"].hidden = page.column_dimensions["L"].hidden = True

    columns: dict[str, list[str]] = {
        "A": [name for name, _ in lists.items],
        "B": [unit for _, unit in lists.items],
        "C": lists.dish_categories,
        "D": lists.production_categories,
        "E": list(UNIT_LABELS),
    }
    for index, letter in enumerate("FGHI"):
        columns[letter] = [mode[index] for mode in lists.modes]
    body = Font(name="Arial", size=10, color=DARK)
    for letter, values in columns.items():
        for row, value in enumerate(values, FIRST_ROW):
            cell = page[f"{letter}{row}"]
            write_text(cell, value)
            cell.font = body

    productions, dishes = f'COUNTIF({_PRODUCTION_NAMES},"?*")', f'COUNTIF({_DISH_NAMES},"?*")'
    for row in range(FIRST_ROW, FIRST_ROW + _RECIPE_ROWS):
        page[f"K{row}"].value = (
            f"=IF(ROW()-4<={productions},INDEX({_PRODUCTION_NAMES},ROW()-4)&\"\","
            f"IF(ROW()-4<={productions}+{dishes},INDEX({_DISH_NAMES},ROW()-4-{productions})&\"\",\"\"))"
        )
    count = len(lists.items)
    for row in range(FIRST_ROW, FIRST_ROW + count):
        page[f"L{row}"].value = f"=A{row}"
    for row in range(FIRST_ROW + count, FIRST_ROW + count + _PRODUCTION_ROWS):
        page[f"L{row}"].value = (
            f"=IF(ROW()-4-{count}<={productions},INDEX({_PRODUCTION_NAMES},ROW()-4-{count})&\"\",\"\")"
        )


_STEP_BY_STEP = (
    ("1", "Produções", "Cadastre o que a cozinha prepara e guarda: molhos, massas, bases. Se não tiver, deixe a aba vazia."),
    ("2", "Pratos", 'Cadastre o que vai para o cardápio. Se a receita rende 8 pratos, escreva 8 em "Rende quantos pratos".'),
    ("3", "Ingredientes", "Diga o que vai em cada ficha, uma linha por ingrediente. A ficha e o insumo saem das listas."),
    ("4", "Conservação", "Diga como cada produção é guardada: refrigerada, congelada ou quente."),
    ("5", "Modo de preparo", "Se quiser, escreva os passos de cada ficha, um por linha."),
)
_COLORS = (
    ("required", "Obrigatório", "Título vermelho com *. Sem esse campo, a ficha não entra."),
    ("optional", "Opcional", "Título cinza-escuro. Pode ficar vazio."),
    ("auto", "Automático", "Título cinza-claro. A planilha preenche sozinha; não digite aqui."),
)
_BEFORE_SENDING = (
    ("!", "Insumo fora da lista", "Cadastre no Estoque e baixe o modelo de novo. A importação não cria insumos."),
    ("!", "Prato que rende mais de 1", "Lance as quantidades da receita inteira. O preço no cardápio continua sendo o de 1 prato."),
    ("!", "Ficha que já existe", "É ignorada: a importação só cadastra fichas novas."),
    ("!", "Limites", "Até 200 fichas e 5 MB por arquivo, em Excel (.xlsx). Não renomeie as abas."),
)


def _fill_start(page: Worksheet) -> None:
    _head(
        page,
        "Importar pratos e produções",
        "Preencha as abas em vermelho, salve e envie o arquivo em Fichas Técnicas > Importar fichas.",
    )
    for letter, width in (("A", 8), ("B", 28), ("C", 100)):
        page.column_dimensions[letter].width = width
    row = 4

    def section(title: str) -> None:
        nonlocal row
        page.cell(row, 1, title).font = Font(name="Arial", size=12, bold=True, color=DARK)
        row += 1

    def line(mark: str, title: str, text: str) -> Cell:
        nonlocal row
        marker = page.cell(row, 1, mark)
        marker.font = Font(name="Arial", size=10, bold=True, color=RED)
        marker.alignment = Alignment(horizontal="center", vertical="center")
        page.cell(row, 2, title).font = Font(name="Arial", size=10, bold=True, color=DARK)
        page.cell(row, 3, text).font = Font(name="Arial", size=10, color=SLATE)
        row += 1
        return marker

    section("Passo a passo")
    for entry in _STEP_BY_STEP:
        line(*entry)
    row += 1
    section("Como ler as cores")
    for kind, title, text in _COLORS:
        marker = line("Aa", title, text)
        marker.fill = PatternFill("solid", fgColor=_HEADER_FILL[kind])
        marker.font = Font(name="Arial", size=10, bold=True, color=DARK if kind == "auto" else WHITE)
    row += 1
    section("Antes de enviar")
    for entry in _BEFORE_SENDING:
        line(*entry)


def _dynamic(range_: str) -> str:
    """The filled part of a range that starts at its first cell; never empty (Excel refuses it)."""
    first = range_.split(":", 1)[0]
    return f'OFFSET({first},0,0,MAX(1,COUNTIF({range_},"?*")),1)'


def build_template(lists: TemplateLists) -> bytes:
    """Pure CPU: the route runs it in a thread."""
    ranges = _Ranges(lists)
    book = Workbook()
    start = book.active
    start.title = START_SHEET
    _fill_start(start)
    start.sheet_properties.tabColor = DARK
    start.protection.enable()

    formulas = _formulas(ranges)
    for sheet in SHEETS:
        page = book.create_sheet(sheet.title)
        _fill_sheet(page, sheet, formulas)
        page.sheet_properties.tabColor = TAB_GREY if sheet is SHEETS[-1] else RED

    page = book.create_sheet(LISTS_SHEET)
    _fill_lists(page, lists)
    page.sheet_properties.tabColor = TAB_GREY
    page.protection.enable()

    meta = book.create_sheet(META_SHEET)
    for row in (
        ("template", TEMPLATE_ID), ("version", TEMPLATE_VERSION), ("header_row", HEADER_ROW), ("first_row", FIRST_ROW),
    ):
        meta.append(row)
    meta.sheet_state = "veryHidden"

    for name, target in {
        "categorias_producao": ranges.production_categories,
        "categorias_pratos": ranges.dish_categories,
        "modos": ranges.modes("F"),
        "unidades": ranges.units,
        "producoes": _dynamic(_PRODUCTION_NAMES),
        "fichas": _dynamic(ranges.recipes),
        "insumos": _dynamic(ranges.all_items),
    }.items():
        book.defined_names[name] = DefinedName(name, attr_text=target)
    book.calculation.fullCalcOnLoad = True  # the file leaves without computed values

    output = io.BytesIO()
    book.save(output)
    return output.getvalue()
