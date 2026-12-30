"""Validation of the import workbook (Tech-spec 26 §6.5 to §6.11): every recipe of the file as it
would be saved, with all its errors and warnings. Nothing is written.

`build_plan` returns the preview and, for each recipe that can enter, the request body that the
confirmation writes. An ingredient made in the same file has no item yet: its body carries
`file_item_id(id)`, a UUID that no registration has, in its place.
"""

import logging
import uuid
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import Decimal

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory import public as inventory_public
from src.modules.inventory.public import BaseUnit, ConservationModeInfo, ItemCatalogEntry, ItemKind, ShelfLifeUnit, Unit
from src.modules.recipes import errors
from src.modules.recipes.constants import (
    DEFAULT_MARKUP,
    IMPORT_MAX_RECIPES,
    ITEMS_PER_RECIPE_MAX,
    MAX_SUB_RECIPE_LEVELS,
    QUANTITY_PLACES,
    RECIPE_NAME_MAX_LENGTH,
    SHELF_LIFE_MAX_HOURS,
    SHELF_LIVES_PER_RECIPE_MAX,
    STEPS_PER_RECIPE_MAX,
)
from src.modules.recipes.costing import correction_factor_of, round_half_up
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import GROUP_OF_TYPE, RecipeCategory, RecipeGroup, RecipeType
from src.modules.recipes.schemas.imports import (
    ImportBlockOut,
    ImportDishOut,
    ImportExistingOut,
    ImportIssueOut,
    ImportLineOut,
    ImportMissingItemOut,
    ImportProductionOut,
    ImportShelfLifeOut,
    ImportSplitMoneyOut,
    ImportStatus,
)
from src.modules.recipes.schemas.recipes import CreateFinalDishRequest, ImportSubRecipeRequest
from src.modules.recipes.services.costing import DraftLine, cost_lines
from src.modules.recipes.services.import_layout import DISHES, LINES, PRODUCTIONS, SHELF_LIVES, STEPS, Sheet
from src.modules.recipes.services.import_reader import SheetRow
from src.modules.recipes.services.import_values import (
    QUANTITY_MAX,
    CellError,
    format_number,
    out_of_range,
    parse_number,
    parse_period_unit,
    parse_unit,
    singular_key,
    split_line,
    split_money,
    text_of,
    unit_label,
)
from src.modules.recipes.services.tree import saved_heights

logger = logging.getLogger(__name__)

_ZERO = Decimal("0.00")
_NO_NAME = "(sem nome)"
_REQUIRED = "Preencha este campo."
_GROUP_LABEL = {RecipeGroup.DISH: "Pratos", RecipeGroup.PRODUCTION: "Produção"}
_CONTROL_UNITS = (Unit.KG, Unit.L, Unit.UN)
_UNITS_OF = {BaseUnit.G: "kg ou g", BaseUnit.ML: "L ou ml", BaseUnit.UN: "un"}


def file_item_id(recipe_id: int) -> uuid.UUID:
    """Stands for the item a production of the file will have. Never a real id: those are random."""
    return uuid.UUID(int=recipe_id)


@dataclass(frozen=True, slots=True)
class PlannedRecipe:
    """A recipe that can enter, ready to be written (Tech-spec 27)."""

    id: int
    payload: CreateFinalDishRequest | ImportSubRecipeRequest
    category: RecipeCategory
    uses: list[int]  # productions of the file, direct
    has_warning: bool


@dataclass(frozen=True, slots=True)
class ImportPlan:
    productions: list[ImportProductionOut]
    dishes: list[ImportDishOut]
    missing_items: list[ImportMissingItemOut]
    unassigned: list[ImportIssueOut]
    recipes: dict[int, PlannedRecipe]  # only the ones that can enter, by id


@dataclass(frozen=True, slots=True)
class _Registrations:
    """Everything of the company the file can point to, by normalized name."""

    items: dict[str, ItemCatalogEntry]
    modes: dict[str, ConservationModeInfo]
    categories: list[tuple[RecipeCategory, frozenset[RecipeGroup]]]
    recipes: dict[str, tuple[uuid.UUID, RecipeType, bool]]  # id, type, is_active


@dataclass(slots=True)
class _Ingredient:
    """One ingredient of a recipe, with its repeated lines already added up."""

    name: str
    item: ItemCatalogEntry | None
    production: int | None  # id of a production of the file
    base_unit: BaseUnit
    unit: Unit
    gross: Decimal
    net: Decimal  # not rounded yet
    lines: list[int]


@dataclass(frozen=True, slots=True)
class _ShelfLife:
    mode: ConservationModeInfo
    hours: int
    is_mode_default: bool


@dataclass(slots=True)
class _Draft:
    """A recipe of the file being checked."""

    id: int
    type: RecipeType
    sheet: Sheet
    row: SheetRow
    name: str
    key: str  # normalized name; "" without a name
    existing: ImportExistingOut | None = None
    errors: list[ImportIssueOut] = field(default_factory=list)
    warnings: list[ImportIssueOut] = field(default_factory=list)
    blocked_by: list[ImportBlockOut] = field(default_factory=list)
    category: RecipeCategory | None = None
    category_name: str | None = None
    values: dict[str, object] = field(default_factory=dict)  # parsed fields of the row; None = unreadable
    ingredients: list[_Ingredient] = field(default_factory=list)
    ingredient_keys: set[str] = field(default_factory=set)  # also the ones that couldn't be read
    split: list[ImportLineOut] = field(default_factory=list)  # one per ingredient, in order
    uses: dict[int, list[int]] = field(default_factory=dict)  # production of the file -> lines of Ingredientes
    shelf_lives: list[_ShelfLife] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    has_lines: bool = False
    has_shelf_life_lines: bool = False

    @property
    def is_production(self) -> bool:
        return self.type == RecipeType.SUB_RECIPE

    @property
    def dishes_in_batch(self) -> int:
        """1 when it couldn't be read: the recipe is in error, the lines are still shown."""
        return self.values.get("batch_dishes") or 1  # type: ignore[return-value]

    def error(self, message: str, field_title: str | None, lines: list[int] | None = None, sheet: Sheet | None = None) -> None:
        self.errors.append(_issue(message, field_title, lines or [self.row.line], sheet or self.sheet))

    def warn(self, message: str, field_title: str | None, lines: list[int] | None = None, sheet: Sheet | None = None) -> None:
        self.warnings.append(_issue(message, field_title, lines or [self.row.line], sheet or self.sheet))


def _issue(message: str, field_title: str | None, lines: list[int], sheet: Sheet) -> ImportIssueOut:
    return ImportIssueOut(sheet=sheet.title, lines=sorted(lines), field=field_title, message=message)


def _too_long(text: str, limit: int) -> str | None:
    return f"Use até {format_number(Decimal(limit))} letras." if len(text) > limit else None


class _Builder:
    def __init__(self, rows: dict[str, list[SheetRow]], known: _Registrations, *, is_admin: bool) -> None:
        self.rows = rows
        self.known = known
        self.is_admin = is_admin
        self.missing: dict[str, ImportMissingItemOut] = {}
        self.unassigned: list[ImportIssueOut] = []
        self._mode_lines: dict[tuple[int, uuid.UUID], int] = {}  # (recipe, mode) -> first line
        self.drafts = self._drafts()
        self.by_id = {draft.id: draft for draft in self.drafts}
        self.by_name: dict[str, _Draft] = {}  # a repeated name keeps the first
        for draft in self.drafts:
            if draft.key:
                self.by_name.setdefault(draft.key, draft)
        self.new_productions = {
            draft.key: draft
            for draft in reversed(self.drafts)
            if draft.is_production and draft.existing is None and draft.key
        }
        self.file_dishes = {draft.key for draft in self.drafts if not draft.is_production and draft.key}

    def _drafts(self) -> list[_Draft]:
        found = [
            (sheet, recipe_type, row)
            for sheet, recipe_type in ((PRODUCTIONS, RecipeType.SUB_RECIPE), (DISHES, RecipeType.FINAL_DISH))
            for row in self.rows[sheet.title]
        ]
        if not found:
            raise errors.import_empty()
        if len(found) > IMPORT_MAX_RECIPES:
            raise errors.import_too_many_recipes(len(found))
        drafts = []
        for index, (sheet, recipe_type, row) in enumerate(found, 1):
            name = str(inventory_public.clean_name(text_of(row.values["name"])))
            draft = _Draft(
                id=index,
                type=recipe_type,
                sheet=sheet,
                row=row,
                name=name or _NO_NAME,
                key=inventory_public.normalize_name(name),
            )
            saved = self.known.recipes.get(draft.key)
            if saved is not None and saved[1] == recipe_type:
                draft.existing = ImportExistingOut(id=saved[0], is_active=saved[2])
            drafts.append(draft)
        return drafts

    # --- cells of the recipe row ----------------------------------------------------------------

    def _number(self, draft: _Draft, name: str, *, default: Decimal | None = None, required: bool = False) -> Decimal | None:
        column, cell = draft.sheet.column(name), draft.row.values[name]
        if cell is None:
            if required:
                draft.error(_REQUIRED, column.title)
            return default
        try:
            return parse_number(cell, column)
        except CellError as exc:
            draft.error(exc.message, column.title)
            return None

    def _integer(self, draft: _Draft, name: str, *, default: int | None = None) -> int | None:
        value = self._number(draft, name, default=None if default is None else Decimal(default))
        return None if value is None else int(value)

    def _text(self, draft: _Draft, name: str) -> str | None:
        column, text = draft.sheet.column(name), text_of(draft.row.values[name])
        assert column.max_length is not None  # every text column has one
        if message := _too_long(text, column.max_length):
            draft.error(message, column.title)
            return None
        return text or None

    def read_recipes(self) -> None:
        for draft in self.drafts:
            self._check_name(draft)
            self._read_category(draft)
            values = draft.values
            if draft.is_production:
                values["control_unit"] = self._control_unit(draft)
                values["yield_quantity"] = self._number(draft, "yield_quantity", required=True)
                values["portions"] = self._integer(draft, "portions", default=1)
                values["prep_time_minutes"] = self._integer(draft, "prep_time_minutes")
                values["labor_cost"] = self._number(draft, "labor_cost", default=_ZERO)
                values["losses_cost"] = self._number(draft, "losses_cost", default=_ZERO)
                minimum = values["min_stock"] = self._number(draft, "min_stock")
                maximum = values["max_stock"] = self._number(draft, "max_stock")
                if minimum is not None and maximum is not None and maximum <= minimum:
                    draft.error("O estoque máximo deve ser maior que o mínimo.", draft.sheet.column("max_stock").title)
            else:
                values["menu_price"] = self._number(draft, "menu_price", required=True)
                values["batch_dishes"] = self._integer(draft, "batch_dishes", default=1)
                values["markup"] = self._number(draft, "markup", default=DEFAULT_MARKUP)
                values["serving_container"] = self._text(draft, "serving_container")
                values["prep_time_minutes"] = self._integer(draft, "prep_time_minutes")
                values["labor_cost"] = self._number(draft, "labor_cost", default=_ZERO)
                values["additional_costs"] = self._number(draft, "additional_costs", default=_ZERO)
            values["description"] = self._text(draft, "description")

    def _check_name(self, draft: _Draft) -> None:
        title = draft.sheet.column("name").title
        if not draft.key:
            draft.error(_REQUIRED, title)
            return
        if len(draft.name) < 2:
            draft.error("Use pelo menos 2 letras.", title)
        elif message := _too_long(draft.name, RECIPE_NAME_MAX_LENGTH):
            draft.error(message, title)
        twin = next(
            (other for other in self.drafts if other.key == draft.key and other is not draft and other.existing is None),
            None,
        )
        if twin is not None:
            draft.error(
                f"“{draft.name}” se repete na linha {twin.row.line} de {twin.sheet.title}. "
                "Cada ficha precisa de um nome só dela.",
                title,
            )
        saved = self.known.recipes.get(draft.key)
        if saved is not None:  # of the other type: one of the same type is `existing`
            kind = "uma produção" if saved[1] == RecipeType.SUB_RECIPE else "um prato"
            draft.error(f"Já existe {kind} com este nome.", title)
        elif draft.is_production and draft.key in self.known.items:
            draft.error("Já existe um insumo com este nome no Estoque.", title)

    def _control_unit(self, draft: _Draft) -> Unit | None:
        cell, title = draft.row.values["control_unit"], draft.sheet.column("control_unit").title
        if cell is None:
            draft.error(_REQUIRED, title)
            return None
        unit = parse_unit(cell)
        if unit not in _CONTROL_UNITS:
            draft.error("Use kg, L ou un.", title)
            return None
        return unit

    # --- category (import decision 31) ------------------------------------------------------------

    def _read_category(self, draft: _Draft) -> None:
        title = draft.sheet.column("category").title
        typed = str(inventory_public.clean_name(text_of(draft.row.values["category"])))
        if not typed:
            draft.error(_REQUIRED, title)
            return
        group = GROUP_OF_TYPE[draft.type]
        found = self._find_category(typed, group)
        if found is None:
            draft.category_name = typed
            draft.error(self._unknown_category(typed, group), title)
            return
        category, groups = found
        draft.category_name = category.name
        label = _GROUP_LABEL[group]
        if not category.is_active:
            draft.error(
                f"“{typed}” está inativa. "
                + (
                    "Reative em Categorias de Ficha ou escolha outra."
                    if self.is_admin
                    else "Peça a um administrador para reativar ou escolha outra."
                ),
                title,
            )
        elif group not in groups:
            draft.error(
                f"“{typed}” não está no grupo {label}. Escolha outra ou "
                + (
                    "vincule a categoria em Categorias de Ficha."
                    if self.is_admin
                    else "peça a um administrador para vincular a categoria."
                ),
                title,
            )
        else:
            draft.category = category

    def _find_category(
        self, typed: str, group: RecipeGroup
    ) -> tuple[RecipeCategory, frozenset[RecipeGroup]] | None:
        """The exact name; without it, the only one with the same singular key, first among the ones
        that serve and then among the others (to say what is wrong with it)."""
        normalized, key = inventory_public.normalize_name(typed), singular_key(typed)
        for entry in self.known.categories:
            if entry[0].normalized_name == normalized:
                return entry
        alike = [entry for entry in self.known.categories if singular_key(entry[0].name) == key]
        usable = [entry for entry in alike if entry[0].is_active and group in entry[1]]
        candidates = usable or alike
        return candidates[0] if len(candidates) == 1 else None

    def _unknown_category(self, typed: str, group: RecipeGroup) -> str:
        words = _long_words(typed)
        suggestion = next(
            (
                category.name
                for category, groups in self.known.categories
                if category.is_active and group in groups and words & _long_words(category.name)
            ),
            None,
        )
        start = f"“{typed}” não existe no grupo {_GROUP_LABEL[group]}. "
        ask = "eça a um administrador para cadastrar a categoria."
        if suggestion is not None:
            return start + f"Use “{suggestion}” ou " + ("cadastre a categoria." if self.is_admin else f"p{ask}")
        return start + ("Cadastre a categoria em Categorias de Ficha." if self.is_admin else f"P{ask}")

    # --- rows of the other sheets -----------------------------------------------------------------

    def _owner(self, row: SheetRow, sheet: Sheet) -> _Draft | None:
        """The recipe of a row; without one the row is listed apart and blocks nothing (D4)."""
        name = str(inventory_public.clean_name(text_of(row.values["recipe"])))
        draft = self.by_name.get(inventory_public.normalize_name(name)) if name else None
        if draft is not None:
            return draft
        if not name:
            message = "Escolha a ficha desta linha."
        elif sheet is SHELF_LIVES:
            message = f"“{name}” não está na aba Produções. Esta linha não entra em nenhuma ficha."
        else:
            message = f"“{name}” não está nas abas Produções nem Pratos. Esta linha não entra em nenhuma ficha."
        self.unassigned.append(_issue(message, sheet.column("recipe").title, [row.line], sheet))
        return None

    def read_ingredients(self) -> None:
        for row in self.rows[LINES.title]:
            draft = self._owner(row, LINES)
            if draft is not None:
                draft.has_lines = True
                self._read_ingredient(draft, row)
        for draft in self.drafts:
            if not draft.has_lines:
                draft.error("Lance ao menos 1 ingrediente na aba Ingredientes.", None)
            if len(draft.ingredients) > ITEMS_PER_RECIPE_MAX:
                extra = [line for entry in draft.ingredients[ITEMS_PER_RECIPE_MAX:] for line in entry.lines]
                draft.error(f"A ficha aceita até {ITEMS_PER_RECIPE_MAX} insumos.", None, extra, LINES)
            for entry in draft.ingredients:
                if len(entry.lines) > 1:
                    times = "duas" if len(entry.lines) == 2 else len(entry.lines)
                    draft.warn(
                        f"{entry.name} aparece {times} vezes. As quantidades foram somadas: "
                        f"{inventory_public.format_quantity(entry.gross, entry.unit)}.",
                        LINES.column("item").title,
                        entry.lines,
                        LINES,
                    )
                self._split(draft, entry)

    def _read_ingredient(self, draft: _Draft, row: SheetRow) -> None:
        def fail(name: str, message: str) -> None:
            draft.error(message, LINES.column(name).title, [row.line], LINES)

        def number(name: str) -> Decimal | None:
            try:
                return parse_number(row.values[name], LINES.column(name))
            except CellError as exc:
                fail(name, exc.message)
                return None

        before = len(draft.errors)
        target = self._target(draft, row, fail)

        unit: Unit | None = None
        if row.values["unit"] is None:
            fail("unit", _REQUIRED)
        else:
            unit = parse_unit(row.values["unit"])
            if unit is None:
                fail("unit", f"“{text_of(row.values['unit'])}” não é uma unidade aceita. Use kg, g, L, ml ou un.")
            elif target is not None and target.base_unit is not None and not inventory_public.is_compatible(unit, target.base_unit):
                fail(
                    "unit",
                    f"{target.name} é medido em {unit_label(target.unit)} no Estoque. Use {_UNITS_OF[target.base_unit]}.",
                )

        if row.values["gross"] is None:
            fail("gross", _REQUIRED)
        gross, net, factor = number("gross"), number("net"), number("correction_factor")
        if gross is not None and net is not None:
            if net > gross:
                fail("net", "A quantidade líquida não pode ser maior que a bruta.")
            elif factor is not None and abs(gross / net - factor) > Decimal("0.01"):
                shown = [
                    inventory_public.format_quantity(value, unit) if unit else format_number(value) for value in (gross, net)
                ]
                fail(
                    "correction_factor",
                    f"Bruta de {shown[0]} com líquida de {shown[1]} dá fator {_two_places(gross / net)}, "
                    f"mas a planilha tem {_two_places(factor)}. Deixe só um dos dois.",
                )
        if len(draft.errors) > before or target is None or target.base_unit is None or unit is None or gross is None:
            return
        if net is None:
            net = gross / (factor if factor is not None else target.factor)
        self._add(draft, target, unit, gross, net, row.line)

    def _target(self, draft: _Draft, row: SheetRow, fail) -> "_Target | None":
        """What the line points to: a production of the file that isn't registered yet, then an item."""
        name = str(inventory_public.clean_name(text_of(row.values["item"])))
        key = inventory_public.normalize_name(name)
        draft.ingredient_keys.add(key or f"#{row.line}")  # a line without a name still counts as one
        if not key:
            fail("item", _REQUIRED)
            return None
        production = self.new_productions.get(key)
        if production is draft:
            fail("item", "A ficha não pode usar ela mesma.")
            return None
        if production is not None:
            draft.uses.setdefault(production.id, []).append(row.line)
            unit = production.values["control_unit"]
            assert unit is None or isinstance(unit, Unit)
            return _Target(
                name=production.name,
                item=None,
                production=production.id,
                unit=unit or Unit.UN,
                base_unit=inventory_public.base_unit_of(unit) if unit else None,
                factor=Decimal(1),
            )
        item = self.known.items.get(key)
        if item is not None:
            if item.is_active:
                return _Target(item.name, item, None, item.unit, item.base_unit, item.correction_factor)
            if item.kind == ItemKind.SEMI_PREPARED:
                fail("item", f"“{name}” está inativa. Reative a ficha dela ou use outro insumo.")
            else:
                fail("item", f"“{name}” está inativo. Reative no Estoque ou use outro insumo.")
            return None
        if key == draft.key:
            fail("item", "A ficha não pode usar ela mesma.")
        elif key in self.file_dishes or key in self.known.recipes:  # a production would be an item
            fail("item", f"“{name}” é um prato e não pode entrar em outra ficha.")
        else:
            fail("item", f"“{name}” não está no Estoque nem nas produções deste arquivo.")
            if draft.existing is None:
                entry = self.missing.setdefault(key, ImportMissingItemOut(name=name, recipes=[], lines=[]))
                if draft.name not in entry.recipes:
                    entry.recipes.append(draft.name)
                entry.lines.append(row.line)
        return None

    def _add(self, draft: _Draft, target: "_Target", unit: Unit, gross: Decimal, net: Decimal, line: int) -> None:
        """Adds up a repeated ingredient: in the unit of the lines when it is one, else in the base (decision 24)."""
        assert target.base_unit is not None  # checked by the caller
        for entry in draft.ingredients:
            if entry.production == target.production and entry.item is target.item:
                if entry.unit is not unit:
                    base = Unit(target.base_unit.value)
                    for_entry, for_line = (inventory_public.factor_to_base(value) for value in (entry.unit, unit))
                    entry.gross, entry.net, entry.unit = entry.gross * for_entry, entry.net * for_entry, base
                    gross, net = gross * for_line, net * for_line
                entry.gross += gross
                entry.net += net
                entry.lines.append(line)
                return
        draft.ingredients.append(
            _Ingredient(target.name, target.item, target.production, target.base_unit, unit, gross, net, [line])
        )

    def _split(self, draft: _Draft, entry: _Ingredient) -> None:
        count = 1 if draft.is_production else draft.dishes_in_batch
        unit, gross, net = split_line(entry.gross, entry.net, entry.unit, count)
        if gross > QUANTITY_MAX:
            message = out_of_range(QUANTITY_PLACES, QUANTITY_MAX).message
            draft.error(message, LINES.column("gross").title, entry.lines, LINES)
            return
        if gross == 0 or net == 0:
            draft.error(
                f"Dividida por {count}, a quantidade fica zerada."
                if count > 1
                else "Com este fator, a quantidade líquida fica zerada.",
                LINES.column("gross" if gross == 0 else "correction_factor").title,
                entry.lines,
                LINES,
            )
            return
        draft.split.append(
            ImportLineOut(
                name=entry.name,
                from_file=entry.production is not None,
                sheet_quantity=round_half_up(entry.gross, QUANTITY_PLACES),
                sheet_unit=entry.unit,
                unit=unit,
                gross_quantity=gross,
                net_quantity=net,
                correction_factor=round_half_up(correction_factor_of(gross, net), Decimal("0.01")),
            )
        )

    def read_shelf_lives(self) -> None:
        for row in self.rows[SHELF_LIVES.title]:
            draft = self._owner(row, SHELF_LIVES)
            if draft is None:
                continue
            if not draft.is_production:
                draft.error("Só produção tem modo de conservação.", None, [row.line], SHELF_LIVES)
                continue
            draft.has_shelf_life_lines = True
            self._read_shelf_life(draft, row)
        for draft in self.drafts:
            if draft.is_production and not draft.has_shelf_life_lines:
                draft.error("Lance ao menos 1 modo na aba Conservação.", None)
            if len(draft.shelf_lives) > SHELF_LIVES_PER_RECIPE_MAX:
                draft.error(f"A ficha aceita até {SHELF_LIVES_PER_RECIPE_MAX} modos de conservação.", None)

    def _read_shelf_life(self, draft: _Draft, row: SheetRow) -> None:
        def fail(name: str, message: str) -> None:
            draft.error(message, SHELF_LIVES.column(name).title, [row.line], SHELF_LIVES)

        before = len(draft.errors)
        typed = str(inventory_public.clean_name(text_of(row.values["mode"])))
        mode = self.known.modes.get(inventory_public.normalize_name(typed)) if typed else None
        if not typed:
            fail("mode", _REQUIRED)
        elif mode is None:
            fail("mode", f"“{typed}” não é um modo de conservação da sua empresa. Escolha um da lista.")
        elif not mode.is_active:
            fail("mode", f"“{typed}” está inativo. Escolha outro modo ou reative este.")
        else:
            first = self._mode_lines.setdefault((draft.id, mode.id), row.line)
            if first != row.line:
                fail("mode", f"Este modo já está na linha {first}.")

        value_cell, unit_cell = row.values["value"], row.values["unit"]
        if (value_cell is None) != (unit_cell is None):
            fail(
                "value" if value_cell is None else "unit",
                "Preencha o prazo e a unidade juntos, ou deixe os dois vazios.",
            )
            return
        hours: int | None = None
        if value_cell is not None:
            unit = parse_period_unit(unit_cell)
            if unit is None:
                fail("unit", "Use horas ou dias.")
            try:
                value = parse_number(value_cell, SHELF_LIVES.column("value"))
                assert value is not None  # not blank
                if unit is not None:
                    hours = inventory_public.to_hours(int(value), unit)
                    if hours > SHELF_LIFE_MAX_HOURS:  # only in days: the column already stops the hours
                        raise out_of_range(Decimal(1), Decimal(SHELF_LIFE_MAX_HOURS // 24))
            except CellError as exc:
                fail("value", exc.message)
                hours = None
        if mode is None:
            return
        if len(draft.errors) > before:
            return
        ceiling = mode.max_shelf_life
        if hours is not None and ceiling is not None and hours > ceiling.hours:
            # Still listed: the period was read, it is only too long
            describe = inventory_public.describe_shelf_life
            fail("value", f"{mode.name} aceita até {describe(ceiling.hours)}. A planilha tem {describe(hours)}.")
        if hours is None:
            hours = mode.default_shelf_life.hours
            draft.warn(
                f"Prazo vazio. Vale o padrão de {mode.name}, {inventory_public.describe_shelf_life(hours)}.",
                SHELF_LIVES.column("value").title,
                [row.line],
                SHELF_LIVES,
            )
        draft.shelf_lives.append(_ShelfLife(mode, hours, value_cell is None))

    def read_steps(self) -> None:
        column = STEPS.column("text")
        assert column.max_length is not None
        lines: dict[int, list[int]] = defaultdict(list)
        for row in self.rows[STEPS.title]:
            draft = self._owner(row, STEPS)
            if draft is None:
                continue
            text = text_of(row.values["text"])
            message = _too_long(text, column.max_length) if text else "Escreva o passo ou apague a linha."
            if message:
                draft.error(message, column.title, [row.line], STEPS)
                continue
            draft.steps.append(text)
            lines[draft.id].append(row.line)
        for draft in self.drafts:
            if len(draft.steps) > STEPS_PER_RECIPE_MAX:
                extra = lines[draft.id][STEPS_PER_RECIPE_MAX:]
                draft.error(f"A ficha aceita até {STEPS_PER_RECIPE_MAX} passos.", None, extra, STEPS)

    def forget_existing(self) -> None:
        """A registered recipe is ignored (decision 5): what is wrong with it doesn't matter."""
        for draft in self.drafts:
            if draft.existing is not None:
                draft.errors, draft.warnings, draft.uses = [], [], {}

    # --- costs, cycles, depth and blocks ----------------------------------------------------------

    def used_items(self) -> list[uuid.UUID]:
        used = {
            entry.item.id: None
            for draft in self.drafts
            if draft.existing is None
            for entry in draft.ingredients
            if entry.item is not None
        }
        return list(used)

    def warn_costs(self, without_cost: dict[uuid.UUID, bool]) -> None:
        """`without_cost`: item -> True when it is a production already registered."""
        for draft in self.drafts:
            if draft.existing is not None:
                continue
            whose = "da produção" if draft.is_production else "do prato"
            for entry in draft.ingredients:
                if entry.item is None or entry.item.id not in without_cost:
                    continue
                draft.warn(
                    f"{entry.name} está com o custo incompleto. O custo {whose} também fica."
                    if without_cost[entry.item.id]
                    else f"{entry.name} não tem custo no Estoque. O custo {whose} fica incompleto.",
                    LINES.column("item").title,
                    entry.lines,
                    LINES,
                )

    def check_cycles(self) -> set[int]:
        """One cycle per production, the first in the order of the lines. Returns who is in one."""
        in_cycle: set[int] = set()
        for draft in self.drafts:
            path = self._path(draft.id, draft.id) if draft.is_production else None
            if path is None:
                continue
            in_cycle.add(draft.id)
            names = [self.by_id[step].name for step in path]
            lines = [line for user, used in zip(path, path[1:]) for line in self.by_id[user].uses[used]]
            which = "um dos dois" if len(path) == 3 else "um deles"
            draft.error(
                f"{names[0]} usa {', que usa '.join(names[1:])}. Tire {which} para fechar a conta.",
                LINES.column("item").title,
                lines,
                LINES,
            )
        return in_cycle

    def _path(self, start: int, goal: int) -> list[int] | None:
        """From a recipe down to a production it uses at any level, the first in the order of the lines."""
        stack = [(used, [start, used]) for used in reversed(self.by_id[start].uses)]
        seen: set[int] = set()
        while stack:
            node, path = stack.pop()
            if node == goal:
                return path
            if node in seen:
                continue
            seen.add(node)
            stack.extend((used, [*path, used]) for used in reversed(self.by_id[node].uses))
        return None

    def check_depth(self, saved: dict[uuid.UUID, int], in_cycle: set[int]) -> None:
        """Same limit of tree.check_depth: 5 levels of productions, the registered ones included."""
        heights: dict[int, int] = {}

        def below(draft: _Draft) -> list[tuple[int, list[int]]]:
            levels = [(height(used) + 1, lines) for used, lines in draft.uses.items()]
            levels += [
                (saved[entry.item.id] + 1, entry.lines)
                for entry in draft.ingredients
                if entry.item is not None and entry.item.id in saved
            ]
            return levels

        def height(recipe_id: int) -> int:
            if recipe_id not in heights:
                heights[recipe_id] = 0  # a cycle has its own error; never loop on one
                heights[recipe_id] = max((level for level, _ in below(self.by_id[recipe_id])), default=0)
            return heights[recipe_id]

        for draft in self.drafts:
            if draft.id in in_cycle or draft.existing is not None:
                continue
            limit = MAX_SUB_RECIPE_LEVELS - 1 if draft.is_production else MAX_SUB_RECIPE_LEVELS
            too_deep = [line for level, lines in below(draft) if level > limit for line in lines]
            if too_deep:
                draft.error(
                    f"A composição passa do limite de {MAX_SUB_RECIPE_LEVELS} níveis de produções.", None, too_deep, LINES
                )

    def block(self) -> None:
        """A production that can't enter blocks who uses it directly (decision 14); the effect goes
        down by itself, since a blocked recipe can't enter either. Two productions of one cycle don't
        block each other: the error of the cycle already says it, and it is solved in one place."""
        fails: dict[int, bool] = {}

        def in_error(recipe_id: int) -> bool:
            if recipe_id not in fails:
                draft = self.by_id[recipe_id]
                # A cycle always has own errors: the search stops there
                fails[recipe_id] = bool(draft.errors) or any(in_error(used) for used in draft.uses)
            return fails[recipe_id]

        for draft in self.drafts:
            draft.blocked_by = [
                ImportBlockOut(
                    id=used, name=self.by_id[used].name, line=lines[0], error_count=len(self.by_id[used].errors)
                )
                for used, lines in draft.uses.items()
                if in_error(used) and self._path(used, draft.id) is None
            ]

    # --- request bodies ---------------------------------------------------------------------------

    def bodies(self, ctx: SecurityContext) -> dict[int, CreateFinalDishRequest | ImportSubRecipeRequest]:
        """Of every recipe without an error of its own. A refusal here is a fault of this planner:
        the recipe gets a generic error and the log tells the fields."""
        found = {}
        for draft in self.drafts:
            if draft.errors or draft.existing is not None:
                continue
            try:
                found[draft.id] = self._body(draft)
            except ValidationError as exc:
                draft.error("Confira os dados desta ficha.", None)
                logger.error(
                    "recipes_import_plan_rejected",
                    extra={
                        "company_id": str(ctx.company_id),
                        "actor_id": str(ctx.user_id),
                        "problems": sorted({f"{'.'.join(map(str, error['loc']))}:{error['type']}" for error in exc.errors()}),
                    },
                )
        return found

    def _body(self, draft: _Draft) -> CreateFinalDishRequest | ImportSubRecipeRequest:
        assert draft.category is not None  # without one the recipe is in error
        values = draft.values
        body: dict[str, object] = {
            "recipe_type": draft.type.value,
            "name": draft.name,
            "category_id": draft.category.id,
            "prep_time_minutes": values["prep_time_minutes"],
            "description": values["description"],
            "steps": draft.steps,
            "items": [
                {
                    "inventory_item_id": entry.item.id if entry.item else file_item_id(entry.production),
                    "unit": line.unit,
                    "gross_quantity": _plain(line.gross_quantity),
                    "net_quantity": _plain(line.net_quantity),
                }
                for entry, line in zip(draft.ingredients, draft.split, strict=True)
            ],
        }
        if draft.is_production:
            return ImportSubRecipeRequest.model_validate(
                body
                | {
                    "control_unit": values["control_unit"],
                    "yield_quantity": _plain(values["yield_quantity"]),
                    "portions": values["portions"],
                    "labor_cost": _plain(values["labor_cost"]),
                    "losses_cost": _plain(values["losses_cost"]),
                    "min_stock": _plain(values["min_stock"]),
                    "max_stock": _plain(values["max_stock"]),
                    "shelf_lives": [
                        {
                            "conservation_mode_id": entry.mode.id,
                            "value": entry.hours,
                            "unit": ShelfLifeUnit.HOURS,
                        }
                        for entry in draft.shelf_lives
                    ],
                }
            )
        count = draft.dishes_in_batch
        return CreateFinalDishRequest.model_validate(
            body
            | {
                "portions": 1,
                "serving_container": values["serving_container"],
                "labor_cost": _plain(split_money(values["labor_cost"], count)),
                "additional_costs": _plain(split_money(values["additional_costs"], count)),
                "markup": _plain(values["markup"]),
                "menu_price": _plain(values["menu_price"]),
            }
        )

    # --- response ---------------------------------------------------------------------------------

    def _status(self, draft: _Draft) -> ImportStatus:
        if draft.existing is not None:
            return ImportStatus.EXISTING
        if draft.errors or draft.blocked_by:
            return ImportStatus.ERROR
        return ImportStatus.WARNING if draft.warnings else ImportStatus.READY

    def _common(self, draft: _Draft) -> dict[str, object]:
        return {
            "id": draft.id,
            "line": draft.row.line,
            "name": draft.name,
            "category": draft.category_name,
            "status": self._status(draft),
            "items_count": len(draft.ingredient_keys),
            "items": draft.split,
            "uses": list(draft.uses),
            "errors": draft.errors,
            "blocked_by": draft.blocked_by,
            "warnings": draft.warnings,
            "existing": draft.existing,
        }

    def production_out(self, draft: _Draft) -> ImportProductionOut:
        shown = ("yield_quantity", "control_unit", "portions", "labor_cost", "losses_cost", "min_stock", "max_stock")
        return ImportProductionOut(
            **self._common(draft),
            **{name: draft.values[name] for name in shown},
            shelf_lives=[
                ImportShelfLifeOut(
                    mode=entry.mode.name,
                    shelf_life=inventory_public.shelf_life_out(entry.hours),
                    is_mode_default=entry.is_mode_default,
                )
                for entry in draft.shelf_lives
            ],
        )

    def dish_out(self, draft: _Draft) -> ImportDishOut:
        count = draft.values["batch_dishes"]

        def money(name: str) -> ImportSplitMoneyOut | None:
            value = draft.values[name]
            if value is None or count is None:
                return None
            return ImportSplitMoneyOut(sheet=value, value=split_money(value, count))

        return ImportDishOut(
            **self._common(draft),
            batch_dishes=count,
            menu_price=draft.values["menu_price"],
            markup=draft.values["markup"],
            is_default_markup=draft.row.values["markup"] is None,
            labor_cost=money("labor_cost"),
            additional_costs=money("additional_costs"),
        )


@dataclass(frozen=True, slots=True)
class _Target:
    """What a line of Ingredientes points to."""

    name: str
    item: ItemCatalogEntry | None
    production: int | None
    unit: Unit
    base_unit: BaseUnit | None  # None: a production whose unit couldn't be read
    factor: Decimal


def _two_places(value: Decimal) -> str:
    return f"{round_half_up(value, Decimal('0.01')):f}".replace(".", ",")


def _plain(value: object) -> str | None:
    """Request bodies take decimals as text."""
    return None if value is None else format(value, "f")


def _long_words(name: str) -> set[str]:
    return {word for word in singular_key(name).replace(",", " ").split() if len(word) >= 4}


async def _registrations(session: AsyncSession, ctx: SecurityContext) -> _Registrations:
    recipes = await repository.list_recipe_names(session, company_id=ctx.company_id)
    return _Registrations(
        items={item.normalized_name: item for item in await inventory_public.get_item_catalog(session, ctx)},
        modes={
            inventory_public.normalize_name(mode.name): mode
            for mode in await inventory_public.get_conservation_mode_catalog(session, ctx)
        },
        categories=await repository.list_categories_with_groups(session, company_id=ctx.company_id),
        recipes={row.normalized_name: (row.id, RecipeType(row.recipe_type), row.is_active) for row in recipes},
    )


async def _without_cost(
    session: AsyncSession, ctx: SecurityContext, item_ids: Iterable[uuid.UUID]
) -> dict[uuid.UUID, bool]:
    costs = await cost_lines(session, ctx, [DraftLine(item_id=item_id, gross_base=Decimal(1)) for item_id in item_ids])
    return {cost.item_id: cost.sub_recipe_id is not None for cost in costs if cost.missing_cost}


async def build_plan(session: AsyncSession, ctx: SecurityContext, rows: dict[str, list[SheetRow]]) -> ImportPlan:
    """A fixed number of queries, whatever the size of the file (§6.5)."""
    builder = _Builder(rows, await _registrations(session, ctx), is_admin=ctx.role == CompanyRole.ADMIN)
    builder.read_recipes()
    builder.read_ingredients()
    builder.read_shelf_lives()
    builder.read_steps()
    builder.forget_existing()

    used = builder.used_items()
    builder.warn_costs(await _without_cost(session, ctx, used))
    in_cycle = builder.check_cycles()
    builder.check_depth(await saved_heights(session, ctx, used), in_cycle)
    bodies = builder.bodies(ctx)
    builder.block()

    productions = [builder.production_out(draft) for draft in builder.drafts if draft.is_production]
    dishes = [builder.dish_out(draft) for draft in builder.drafts if not draft.is_production]
    recipes = {}
    for draft in builder.drafts:
        if draft.id in bodies and not draft.blocked_by:
            assert draft.category is not None
            recipes[draft.id] = PlannedRecipe(
                id=draft.id,
                payload=bodies[draft.id],
                category=draft.category,
                uses=list(draft.uses),
                has_warning=bool(draft.warnings),
            )
    return ImportPlan(productions, dishes, list(builder.missing.values()), builder.unassigned, recipes)
