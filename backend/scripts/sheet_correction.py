"""Correct the items of ONE company from a reviewed spreadsheet: names, units, average costs, balances and
the status, plus a few recipe lines that move from one item to another. The SKU is the key.

Everything is written through the services of the app (the same rules as the screens), as "Sistema". The
ledger is never edited: a wrong balance or cost gets a new line, a change of quantity kind (un to g) goes
through the replacement of the item (Inventory 62), which cannot be undone.

Usage (in backend/, with the DATABASE_URL of the target):

    uv run python -m scripts.sheet_correction --company <uuid> --items plano-insumos.csv --recipes plano-fichas.csv
    uv run python -m scripts.sheet_correction --company <uuid> --items ... --recipes ... --apply

Without --apply it only reports, in a READ ONLY transaction. With --apply it prints the same report, the
database host, and asks for the company id again. The database is compared with the plan at each phase:
an item whose name, unit, balance or cost is neither the one of the plan nor the corrected one is skipped
whole. Running it again skips what is already right and resumes what was left half done. Each run writes
a CSV with, per SKU, what it was, what it is and what is still pending.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import sys
import uuid
from collections import defaultdict
from collections.abc import Callable, Coroutine, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from fractions import Fraction
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import ValidationError
from sqlalchemy import func, or_, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload

from src.core.errors import AppError
from src.modules.auth.database.model import CompanyMember, User
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.constants import ITEM_NAME_MAX_LENGTH, REPLACED_NAME_TIMEZONE
from src.modules.inventory.conversion import UnitConversion
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    InventoryItem,
    InventoryItemReplacement,
    MovementType,
    StockMovement,
)
from src.modules.inventory.normalization import clean_name, normalize_name
from src.modules.inventory.schemas.items import (
    BaseUnit,
    CostAdjustmentRequest,
    ItemKind,
    Unit,
    UpdateItemRequest,
    UpdateItemStatusRequest,
)
from src.modules.inventory.schemas.movements import StockAdjustmentRequest
from src.modules.inventory.services import items as item_service
from src.modules.inventory.services import movements
from src.modules.inventory.services.cost_adjustment import adjust_cost
from src.modules.inventory.services.items import normalize_sku
from src.modules.inventory.services.references import claim_item_references
from src.modules.inventory.services.replacement import (
    ReplacementChoices,
    describe_item,
    opening_of,
    replacement_handlers,
    stage_replacement,
)
from src.modules.inventory.units import base_unit_of, factor_to_base, is_compatible
from src.modules.recipes.costing import net_from_factor
from src.modules.recipes.database import repository as recipes_repository
from src.modules.recipes.database.model import RecipeType
from src.modules.recipes.schemas.recipes import UpdateRecipeRequest
from src.modules.recipes.services.recipes import update_recipe
from src.modules.recipes.services.shelf_lives import load_shelf_lives

ACTOR = "Sistema"
REASON_PREFIX = "Correção por planilha"
TOKEN_PREFIX = "planilha-"  # + the id of the old item: one replacement per item, whatever the run

ITEM_COLUMNS = (
    "sku", "nome_atual", "nome_novo", "unidade_atual", "unidade_nova", "fator_troca", "saldo_base_atual",
    "custo_base_atual", "saldo_base_novo", "preco_novo", "preco_por", "inativar",
)  # fmt: skip
RECIPE_COLUMNS = (
    "ficha", "sku_atual", "quantidade_atual", "unidade_atual", "sku_novo", "quantidade_nova", "unidade_nova",
)  # fmt: skip

# The display unit a balance is typed in and a price is read in: whole grams fit in 3 places of kg
_BIG_UNIT = {BaseUnit.G: Unit.KG, BaseUnit.ML: Unit.L, BaseUnit.UN: Unit.UN}
# Two costs per base unit are the same when they agree to R$ 0.0001 per kg, l or un (4 places of a price)
_COST_TOLERANCE = {BaseUnit.G: Decimal("0.0000001"), BaseUnit.ML: Decimal("0.0000001"), BaseUnit.UN: Decimal("0.0001")}
_OPENING_REASONS = ("Troca de unidade", "Custo trazido de")  # the first line of a new item (replacement.py)


class Step(StrEnum):
    """The phases, in the order they run for the whole company."""

    RECIPE_BEFORE = "ficha"
    NAME = "nome"
    UNIT = "troca simples"
    REPLACE = "troca de grandeza"
    PRICE = "preço"
    BALANCE = "saldo"
    REPRICE = "custo após a entrada"
    DEACTIVATE = "inativação"
    RECIPE_AFTER = "ficha após a troca"


ITEM_STEPS = (Step.NAME, Step.UNIT, Step.REPLACE, Step.PRICE, Step.BALANCE, Step.REPRICE, Step.DEACTIVATE)


class PlanError(Exception):
    """The plan cannot be used: nothing is written."""

    def __init__(self, messages: Sequence[str]) -> None:
        super().__init__("\n".join(messages))
        self.messages = list(messages)


# --- the files -------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ItemPlan:
    line: int
    sku: str
    current_name: str
    new_name: str | None
    current_unit: Unit
    new_unit: Unit
    factor: Decimal | None  # 1 old base unit in new base units, on a change of quantity kind only
    current_balance: Decimal | None  # old base; None = no movement
    current_cost: Decimal | None  # per old base unit
    new_balance: Decimal | None  # new base; None = keep
    new_price: Decimal | None  # per price_unit; None = keep
    price_unit: Unit | None
    deactivate: bool
    notes: tuple[str, ...] = ()

    @property
    def old_base(self) -> BaseUnit:
        return base_unit_of(self.current_unit)

    @property
    def new_base(self) -> BaseUnit:
        return base_unit_of(self.new_unit)

    @property
    def changes_unit(self) -> bool:
        return self.new_unit is not self.current_unit

    @property
    def changes_base(self) -> bool:
        return self.new_base is not self.old_base

    @property
    def conversion(self) -> UnitConversion:
        assert self.factor is not None
        return UnitConversion(self.old_base, self.new_base, Decimal(1), self.factor)

    @property
    def balance_reached(self) -> Decimal:
        """The balance before the balance step, in the new base: the current one, converted by a
        replacement as the replacement rounds it."""
        current = self.current_balance or Decimal(0)
        if not self.changes_base or current <= 0:
            return current
        return self.conversion.quantity_above_zero(current)

    @property
    def changes_balance(self) -> bool:
        return self.new_balance is not None and self.new_balance != self.balance_reached

    @property
    def target_cost(self) -> Decimal | None:
        """R$ per new base unit, as adjust_cost stores it."""
        if self.new_price is None or self.price_unit is None:
            return None
        return (self.new_price / factor_to_base(self.price_unit)).quantize(Decimal("0.00000001"))


@dataclass(frozen=True, slots=True)
class RecipePlan:
    line: int
    recipe_name: str
    old_sku: str
    old_quantity: Decimal
    old_unit: Unit
    new_sku: str
    new_quantity: Decimal
    new_unit: Unit

    @property
    def key(self) -> str:
        return f"ficha:{self.line}"


def _rows(path: Path, columns: Sequence[str]) -> list[tuple[int, dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in columns if column not in (reader.fieldnames or [])]
        if missing:
            raise PlanError([f"{path.name}: faltam as colunas {', '.join(missing)}."])
        return [(number, {key: (value or "").strip() for key, value in row.items() if key}) for number, row in enumerate(reader, start=2)]


class _Parser:
    def __init__(self, file: str) -> None:
        self.file, self.errors = file, []

    def fail(self, line: int, message: str) -> None:
        self.errors.append(f"{self.file}, linha {line}: {message}")

    def unit(self, line: int, value: str, column: str, *, required: bool = True) -> Unit | None:
        if not value and not required:
            return None
        try:
            return Unit(value.lower())
        except ValueError:
            self.fail(line, f'{column} "{value}" não é g, kg, ml, l nem un.')
            return None

    def number(self, line: int, value: str, column: str, *, positive: bool = False) -> Decimal | None:
        if not value:
            return None
        try:
            number = Decimal(value)
        except InvalidOperation:
            self.fail(line, f'{column} "{value}" não é um número (use ponto como separador decimal).')
            return None
        if not number.is_finite() or number < 0 or (positive and number == 0):
            self.fail(line, f'{column} "{value}" precisa ser {"maior que zero" if positive else "zero ou mais"}.')
            return None
        return number

    def name(self, line: int, value: str, column: str) -> str | None:
        name = clean_name(value)
        if not name:
            return None
        if not 2 <= len(name) <= ITEM_NAME_MAX_LENGTH:
            self.fail(line, f"{column} precisa ter de 2 a {ITEM_NAME_MAX_LENGTH} caracteres.")
        return name


def _places(value: Decimal) -> int:
    return max(0, -value.as_tuple().exponent)  # type: ignore[operator]


def _check_balance(parser: _Parser, plan: ItemPlan) -> None:
    """The balance of the item may carry a fraction left by an import (0.2 g); what is typed in an
    adjustment is the difference, and it has to be whole in g and ml, 3 places in un."""
    if plan.new_balance is None:
        return
    if _places(plan.new_balance) > 3 or plan.new_balance > Decimal("999999.999"):
        parser.fail(plan.line, "saldo_base_novo aceita até 3 casas e no máximo 999999,999.")
        return
    base = plan.new_base
    difference = plan.new_balance - plan.balance_reached
    if difference != round(difference, 3 if base is BaseUnit.UN else 0):
        rule = "até 3 casas" if base is BaseUnit.UN else "inteira"
        parser.fail(
            plan.line,
            f"saldo_base_novo menos o saldo atual dá {show(difference)} {base.value}; em {base.value} a diferença precisa ser {rule}.",
        )


def read_item_plan(path: Path) -> list[ItemPlan]:
    parser, plans, seen = _Parser(path.name), [], {}
    for line, row in _rows(path, ITEM_COLUMNS):
        sku = row["sku"]
        if not sku:
            parser.fail(line, "sku vazio.")
            continue
        if (key := normalize_sku(sku)) in seen:
            parser.fail(line, f"o SKU {sku} já está na linha {seen[key]}.")
            continue
        seen[key] = line
        current_name = parser.name(line, row["nome_atual"], "nome_atual")
        new_name = parser.name(line, row["nome_novo"], "nome_novo")
        current_unit = parser.unit(line, row["unidade_atual"], "unidade_atual")
        new_unit = parser.unit(line, row["unidade_nova"], "unidade_nova", required=False) or current_unit
        factor = parser.number(line, row["fator_troca"], "fator_troca", positive=True)
        numbers = {
            column: parser.number(line, row[column], column)
            for column in ("saldo_base_atual", "custo_base_atual", "saldo_base_novo", "preco_novo")
        }
        price_unit = parser.unit(line, row["preco_por"], "preco_por", required=False)
        deactivate = row["inativar"].lower()
        if deactivate not in ("", "sim"):
            parser.fail(line, f'inativar "{row["inativar"]}" precisa ser "sim" ou vazio.')
        if current_name is None:
            parser.fail(line, "nome_atual vazio.")
        if current_unit is None or new_unit is None:
            continue
        old_base, new_base = base_unit_of(current_unit), base_unit_of(new_unit)
        if old_base is not new_base and factor is None:
            parser.fail(line, f"a troca de {current_unit.value} para {new_unit.value} precisa do fator_troca.")
        if old_base is new_base and factor is not None:
            parser.fail(line, "fator_troca só vale numa troca de grandeza (un, g ou ml).")
        notes: list[str] = []
        price = numbers["preco_novo"]
        if price is not None and price == 0:
            notes.append("preço zero ignorado: o custo não muda")
            price = None
        if price is not None:
            if price_unit is None:
                parser.fail(line, "preco_novo sem preco_por.")
            elif not is_compatible(price_unit, new_base):
                parser.fail(line, f"preco_por {price_unit.value} não combina com a unidade {new_unit.value}.")
            if _places(price) > 4 or price > Decimal("99999.9999"):
                parser.fail(line, "preco_novo aceita até 4 casas e no máximo 99999,9999.")
        plans.append(
            ItemPlan(
                line=line, sku=sku, current_name=current_name or "", new_name=new_name,
                current_unit=current_unit, new_unit=new_unit, factor=factor,
                current_balance=numbers["saldo_base_atual"], current_cost=numbers["custo_base_atual"],
                new_balance=numbers["saldo_base_novo"], new_price=price,
                price_unit=price_unit if price is not None else None,
                deactivate=deactivate == "sim", notes=tuple(notes),
            )
        )  # fmt: skip
        if old_base is new_base or factor is not None:
            _check_balance(parser, plans[-1])
    targets: dict[str, int] = {}
    for plan in plans:  # the name is unique per company: two rows cannot take the same one
        if plan.new_name and (other := targets.setdefault(normalize_name(plan.new_name), plan.line)) != plan.line:
            parser.fail(plan.line, f'o nome_novo "{plan.new_name}" já está na linha {other}.')
    if parser.errors:
        raise PlanError(parser.errors)
    return plans


def read_recipe_plan(path: Path) -> list[RecipePlan]:
    parser, plans = _Parser(path.name), []
    for line, row in _rows(path, RECIPE_COLUMNS):
        name = clean_name(row["ficha"])
        old_unit = parser.unit(line, row["unidade_atual"], "unidade_atual")
        new_unit = parser.unit(line, row["unidade_nova"], "unidade_nova")
        old_quantity = parser.number(line, row["quantidade_atual"], "quantidade_atual", positive=True)
        new_quantity = parser.number(line, row["quantidade_nova"], "quantidade_nova", positive=True)
        if not name or not row["sku_atual"] or not row["sku_novo"]:
            parser.fail(line, "ficha, sku_atual e sku_novo são obrigatórios.")
            continue
        if normalize_sku(row["sku_atual"]) == normalize_sku(row["sku_novo"]):
            parser.fail(line, "sku_atual e sku_novo são o mesmo.")
        if None in (old_unit, new_unit, old_quantity, new_quantity):
            if old_quantity is None or new_quantity is None:
                parser.fail(line, "informe quantidade_atual e quantidade_nova.")
            continue
        plans.append(
            RecipePlan(line, name, row["sku_atual"], old_quantity, old_unit, row["sku_novo"], new_quantity, new_unit)  # type: ignore[arg-type]
        )
    if parser.errors:
        raise PlanError(parser.errors)
    return plans


# --- what the database holds -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Snapshot:
    """An item and its ledger as read, in plain values: a rollback expires the ORM objects."""

    item: InventoryItem  # only right after the read (the preview of a replacement)
    item_id: uuid.UUID
    name: str
    sku: str | None
    unit: Unit
    base_unit: BaseUnit
    is_active: bool
    kind: str
    packages: tuple[str, ...]  # the active ones
    balance: Decimal
    cost: Decimal | None
    latest_is_ours: bool  # an increase of a correction, the average not set back yet maybe
    previous_cost: Decimal | None  # the average of the line before the latest
    opening: tuple[Decimal, Decimal | None] | None  # what a replacement gave this item
    replacement_ratio: Fraction | None  # of the replacement that created it


async def _load(session: AsyncSession, company_id: uuid.UUID, skus: Iterable[str]) -> dict[str, Snapshot]:
    """The items of the SKUs (normalized key), their last two lines, their first line and the replacement
    that created them, in four queries."""
    keys = sorted({normalize_sku(sku) for sku in skus})  # type: ignore[type-var]
    stmt = (
        select(InventoryItem)
        .where(InventoryItem.company_id == company_id, InventoryItem.normalized_sku.in_(keys))
        .options(selectinload(InventoryItem.packages))
        .execution_options(populate_existing=True)
    )
    found = {item.normalized_sku: item for item in await session.scalars(stmt)}
    ids = [item.id for item in found.values()]
    ranked = (
        select(
            StockMovement,
            func.row_number().over(partition_by=StockMovement.item_id, order_by=StockMovement.entry_number.desc()).label("back"),
            func.row_number().over(partition_by=StockMovement.item_id, order_by=StockMovement.entry_number).label("ahead"),
        )
        .where(StockMovement.company_id == company_id, StockMovement.item_id.in_(ids))
        .subquery()
    )
    line = aliased(StockMovement, ranked)
    lines: dict[uuid.UUID, dict[str, StockMovement]] = defaultdict(dict)
    rows = await session.execute(
        select(line, ranked.c.back, ranked.c.ahead)
        .where(or_(ranked.c.back <= 2, ranked.c.ahead == 1))
        .execution_options(populate_existing=True)
    )
    for movement, back, ahead in rows.all():
        if back == 1:
            lines[movement.item_id]["latest"] = movement
        if back == 2:
            lines[movement.item_id]["previous"] = movement
        if ahead == 1:
            lines[movement.item_id]["first"] = movement
    replacements = {
        row.new_item_id: row
        for row in await session.scalars(
            select(InventoryItemReplacement).where(
                InventoryItemReplacement.company_id == company_id, InventoryItemReplacement.new_item_id.in_(ids)
            )
        )
    }
    snapshots = {}
    for key, item in found.items():
        latest, previous, first = (lines[item.id].get(name) for name in ("latest", "previous", "first"))
        link = replacements.get(item.id)
        opening = None
        if link is not None:
            # The first line of an item made by a replacement is its opening, when it has one
            made = first is not None and (first.reason or "").startswith(_OPENING_REASONS)
            opening = (first.balance_after, first.average_cost_after) if made else (Decimal(0), None)
        snapshots[key] = Snapshot(
            item=item,
            item_id=item.id,
            name=item.name,
            sku=item.sku,
            unit=Unit(item.unit),
            base_unit=BaseUnit(item.base_unit),
            is_active=item.is_active,
            kind=item.kind,
            packages=tuple(package.name for package in item.packages if package.is_active),
            balance=latest.balance_after if latest else Decimal(0),
            cost=latest.average_cost_after if latest else None,
            latest_is_ours=_is_our_increase(latest),
            previous_cost=previous.average_cost_after if previous else None,
            opening=opening,
            replacement_ratio=Fraction(link.new_quantity) / Fraction(link.old_quantity) if link else None,
        )
    return snapshots


async def _foreign_skus(session: AsyncSession, company_id: uuid.UUID, keys: Iterable[str]) -> set[str]:
    stmt = select(InventoryItem.normalized_sku).where(
        InventoryItem.company_id != company_id, InventoryItem.normalized_sku.in_(sorted(keys))
    )
    return set(await session.scalars(stmt))


async def _names(session: AsyncSession, company_id: uuid.UUID) -> dict[str, InventoryItem]:
    """Every item of the company by normalized name (unique per company), replaced ones included."""
    stmt = select(InventoryItem).where(InventoryItem.company_id == company_id)
    return {item.normalized_name: item for item in await session.scalars(stmt)}


async def actor_of(session: AsyncSession, company_id: uuid.UUID) -> SecurityContext:
    """"Sistema", in the place of the oldest active admin of the company (created_by needs a user)."""
    stmt = (
        select(CompanyMember.user_id)
        .join(User, User.id == CompanyMember.user_id)
        .where(
            CompanyMember.company_id == company_id,
            CompanyMember.role == CompanyRole.ADMIN.value,
            CompanyMember.is_active.is_(True),
            User.is_active.is_(True),
        )
        .order_by(CompanyMember.created_at, CompanyMember.user_id)
        .limit(1)
    )
    user_id = await session.scalar(stmt)
    if user_id is None:
        raise PlanError([f"A empresa {company_id} não existe ou não tem um admin ativo."])
    return SecurityContext(user_id=user_id, company_id=company_id, role=CompanyRole.ADMIN, name=ACTOR)


# --- the review ------------------------------------------------------------------------------------


def _close(value: Decimal | None, expected: Decimal | None, tolerance: Decimal) -> bool:
    if value is None or expected is None:
        return value is None and expected is None
    return abs(value - expected) <= tolerance


def _csv_tolerance(value: Decimal | None) -> Decimal:
    """Half of the last place written in the plan."""
    return Decimal(5).scaleb(-_places(value) - 1) if value is not None else Decimal(0)


def show(value: Decimal | None) -> str:
    if value is None:
        return ""
    text_ = f"{value.normalize():f}"
    return "0" if text_ in ("-0", "0E0") else text_


@dataclass(slots=True)
class ReplacementPreview:
    conversion: UnitConversion
    balance: Decimal  # new base
    cost: Decimal | None
    recipes: list[str]
    moved: dict[str, int]
    blocks: list[str]


@dataclass(slots=True)
class ItemReview:
    plan: ItemPlan
    snapshot: Snapshot
    steps: list[Step] = field(default_factory=list)
    skip: str | None = None
    warnings: list[str] = field(default_factory=list)
    drift_from: Decimal | None = None  # the average before our own increase, to restore
    preview: ReplacementPreview | None = None
    waits_for: list[str] = field(default_factory=list)  # SKUs renamed first

    @property
    def key(self) -> str:
        return f"insumo:{normalize_sku(self.plan.sku)}"

    @property
    def item_id(self) -> uuid.UUID:
        return self.snapshot.item_id


@dataclass(slots=True)
class RecipeReview:
    plan: RecipePlan
    step: Step
    recipe_id: uuid.UUID | None = None
    old_item_id: uuid.UUID | None = None
    new_item_id: uuid.UUID | None = None
    pending: bool = False
    skip: str | None = None
    notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class Review:
    items: list[ItemReview]
    recipes: list[RecipeReview]
    names: list[ItemReview]  # NAME pending, in the order they can be written

    def pending(self, step: Step) -> list[ItemReview]:
        if step is Step.NAME:
            return [review for review in self.names if review.skip is None]
        return [review for review in self.items if review.skip is None and step in review.steps]


def _is_our_increase(line: StockMovement | None) -> bool:
    return (
        line is not None
        and line.movement_type == MovementType.STOCK_ADJUSTMENT
        and line.quantity > 0
        and (line.reason or "").startswith(REASON_PREFIX)
    )


def _assess(review: ItemReview) -> None:
    """Which steps are left, or why the item is skipped. Every field has to be the one of the plan or the
    corrected one; the steps run in phase order, so a field is only corrected after the ones before it."""
    plan, snap = review.plan, review.snapshot
    assert snap is not None

    def skip(reason: str) -> None:
        review.skip, review.steps = reason, []

    if snap.kind == ItemKind.SEMI_PREPARED:
        return skip("é semi-preparado: nome, custo e saldo seguem a ficha técnica")
    unit, base = snap.unit, snap.base_unit
    if unit is plan.current_unit and base is plan.old_base:
        converted = False
    elif plan.changes_unit and unit is plan.new_unit and base is plan.new_base:
        converted = True
    else:
        expected = plan.current_unit.value + (f" ou {plan.new_unit.value}" if plan.changes_unit else "")
        return skip(f"a unidade é {unit.value}; o plano espera {expected}")
    names = [plan.current_name] + ([plan.new_name] if plan.new_name else [])
    if snap.name not in names:
        return skip(f'o nome é "{snap.name}"; o plano espera ' + " ou ".join(f'"{name}"' for name in names))

    # Balance and cost where the plan starts, in the unit the item has now
    tolerance = _COST_TOLERANCE[base]
    if converted and plan.changes_base:
        if snap.opening is None:
            return skip("a unidade já é a nova, mas não por uma troca de unidade")
        if snap.replacement_ratio != plan.conversion.ratio:
            return skip("a troca de unidade já feita usou outra conversão")
        start_balance, start_cost = snap.opening
        balance_tolerance, cost_tolerance = Decimal(0), tolerance
    else:
        start_balance, start_cost = plan.current_balance or Decimal(0), plan.current_cost
        balance_tolerance = _csv_tolerance(plan.current_balance)
        cost_tolerance = max(_csv_tolerance(plan.current_cost), tolerance)
    moved_on = converted or not plan.changes_unit  # the steps after the unit may have run

    balance_now = snap.balance
    at_start = _close(balance_now, start_balance, balance_tolerance)
    at_new = moved_on and plan.new_balance is not None and balance_now == plan.new_balance
    if not (at_start or at_new):
        expected = show(start_balance) + (f" ou {show(plan.new_balance)}" if moved_on and plan.new_balance is not None else "")
        return skip(f"o saldo é {show(balance_now)} {base.value}; o plano espera {expected}")

    drift = snap.previous_cost if moved_on and snap.latest_is_ours else None
    seen = drift if drift is not None else snap.cost
    target = plan.target_cost if moved_on else None
    cost_at_start = _close(seen, start_cost, cost_tolerance)
    cost_at_target = target is not None and _close(seen, target, tolerance)
    if not (cost_at_start or cost_at_target):
        expected = (show(start_cost) or "sem custo") + (f" ou {show(target)}" if target is not None else "")
        return skip(f"o custo médio é {show(snap.cost) or 'vazio'} por {base.value}; o plano espera {expected}")

    steps: list[Step] = []
    if plan.new_name and snap.name != plan.new_name:
        steps.append(Step.NAME)
    if plan.changes_unit and not converted:
        steps.append(Step.REPLACE if plan.changes_base else Step.UNIT)
    if plan.target_cost is not None and not cost_at_target:
        steps.append(Step.PRICE)
    # Before a replacement, the balance it will reach on its own (the plan brings it converted)
    reached = None
    if plan.changes_base and not converted:
        reached = plan.conversion.quantity_above_zero(balance_now) if balance_now > 0 else Decimal(0)
    if plan.new_balance is not None and not at_new and reached != plan.new_balance:
        steps.append(Step.BALANCE)
    if drift is not None and Step.PRICE not in steps and not _close(snap.cost, drift, tolerance):
        steps.append(Step.REPRICE)
        review.drift_from = drift
    if plan.deactivate and snap.is_active:
        steps.append(Step.DEACTIVATE)
    if not snap.is_active and set(steps) & {Step.REPLACE, Step.PRICE, Step.BALANCE, Step.REPRICE}:
        return skip("está inativo: o sistema não troca a unidade, o custo nem o saldo de um insumo inativo")
    review.steps = steps
    if Step.REPLACE in steps and snap.packages:
        review.warnings.append(f"fardos que não acompanham a troca: {', '.join(snap.packages)}")


async def _preview(session: AsyncSession, ctx: SecurityContext, review: ItemReview) -> None:
    """What the replacement will do, read through the handlers of every module (read only)."""
    snap, plan = review.snapshot, review.plan
    assert snap is not None
    old = await describe_item(session, snap.item)
    conversion = plan.conversion
    balance, cost = opening_of(old, conversion)
    recipes, moved, blocks = [], {}, []
    for handler in replacement_handlers():
        result = await handler.plan(session, ctx, old, conversion)
        moved |= dict(result.moved)
        blocks += [block.message for block in result.blocks]
        for change in result.recipes:
            line = (
                f"{change.code} {change.name}: {show(change.old_quantity)} {change.old_unit.value}"
                f" → {show(change.new_quantity)} {change.new_unit.value}"
            )
            recipes.append(line + (" (ZERA: corrija antes)" if change.is_zero else ""))
            if change.is_zero:
                blocks.append(f"a quantidade fica zerada na ficha {change.name}")
    review.preview = ReplacementPreview(conversion, balance, cost, recipes, {k: v for k, v in moved.items() if v}, blocks)


def _order_names(reviews: list[ItemReview], names: dict[str, InventoryItem]) -> list[ItemReview]:
    """The renames in an order the unique name allows: one that takes the name another item leaves goes
    after it. A name held by an item that keeps it, or a cycle, skips the rename's item."""
    renaming = {review.item_id: review for review in reviews if Step.NAME in review.steps}  # type: ignore[union-attr]
    after: dict[uuid.UUID, uuid.UUID] = {}
    for item_id, review in renaming.items():
        holder = names.get(normalize_name(review.plan.new_name))  # type: ignore[arg-type]
        if holder is None or holder.id == item_id:
            continue
        leaving = renaming.get(holder.id)
        if leaving is None or normalize_name(leaving.plan.new_name) == normalize_name(holder.name):  # type: ignore[arg-type]
            sku = f" (SKU {holder.sku})" if holder.sku else ""
            review.skip, review.steps = f'o nome "{review.plan.new_name}" já é do insumo "{holder.name}"{sku}', []
            continue
        after[item_id] = holder.id
    ordered, placed = [], set()
    pending = sorted(renaming.values(), key=lambda review: review.plan.line)
    while pending:
        progress = False
        for review in list(pending):
            item_id = review.item_id
            first = after.get(item_id)
            if review.skip is not None:
                pending.remove(review)
                placed.add(item_id)
                progress = True
            elif first is None or first in placed:
                if first is not None:
                    blocker = renaming[first]
                    if blocker.skip is not None:
                        review.skip, review.steps = f"o nome novo só fica livre depois do SKU {blocker.plan.sku}, que foi pulado", []
                    else:
                        review.waits_for.append(blocker.plan.sku)
                ordered.append(review)
                pending.remove(review)
                placed.add(item_id)
                progress = True
        if not progress:
            for review in pending:
                review.skip, review.steps = "os nomes novos formam um ciclo com outros insumos do plano", []
            break
    return ordered


async def review_plan(
    session: AsyncSession,
    ctx: SecurityContext,
    item_plans: Sequence[ItemPlan],
    recipe_plans: Sequence[RecipePlan],
    *,
    failed: dict[str, str] | None = None,
    previews: bool = False,
) -> Review:
    """Compare the plan with the database now. A SKU missing or of another company is a PlanError: nothing
    can be written. `failed` holds what was refused in this run, skipped from then on."""
    failed = failed or {}
    skus = [plan.sku for plan in item_plans] + [sku for plan in recipe_plans for sku in (plan.old_sku, plan.new_sku)]
    snapshots = await _load(session, ctx.company_id, skus)
    missing = sorted({normalize_sku(sku) for sku in skus} - snapshots.keys())  # type: ignore[type-var]
    if missing:
        foreign = await _foreign_skus(session, ctx.company_id, missing)
        raise PlanError(
            [f"SKU {sku}: é de outra empresa." if sku in foreign else f"SKU {sku}: não existe nesta empresa." for sku in missing]
        )
    items = []
    for plan in item_plans:
        review = ItemReview(plan, snapshots[normalize_sku(plan.sku)])  # type: ignore[index]
        review.warnings += plan.notes
        _assess(review)
        if review.skip is None and review.key in failed:
            review.skip, review.steps = failed[review.key], []
        items.append(review)
    if previews:
        for review in items:
            if review.skip is None and Step.REPLACE in review.steps:
                await _preview(session, ctx, review)
                if review.preview and review.preview.blocks:
                    review.skip, review.steps = REPLACE_REFUSED + "; ".join(review.preview.blocks), []
    by_sku = {normalize_sku(review.plan.sku): review for review in items}

    recipes = []
    for plan in recipe_plans:
        new_review = by_sku.get(normalize_sku(plan.new_sku))
        step = Step.RECIPE_AFTER if new_review is not None and new_review.plan.changes_base else Step.RECIPE_BEFORE
        review = RecipeReview(plan, step)
        await _assess_recipe(session, ctx, review, snapshots, new_review)
        if review.skip is None and plan.key in failed:
            review.skip, review.pending = failed[plan.key], False
        recipes.append(review)
        # The item the line leaves waits for the recipe (Cebola: the recipe first, then the duplicate)
        held = by_sku.get(normalize_sku(plan.old_sku))
        if held is not None and held.skip is None and review.skip is not None:
            held.skip, held.steps = f"aguarda a ficha {plan.recipe_name}, que foi pulada", []
    names = _order_names([review for review in items if review.skip is None], await _names(session, ctx.company_id))
    return Review(items, recipes, names)


REPLACE_REFUSED = "a troca de unidade foi recusada: "


async def _assess_recipe(
    session: AsyncSession,
    ctx: SecurityContext,
    review: RecipeReview,
    snapshots: dict[str, Snapshot],
    new_review: ItemReview | None,
) -> None:
    plan = review.plan
    recipe = await recipes_repository.find_recipe_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalize_name(plan.recipe_name)
    )
    if recipe is None:
        review.skip = f'a ficha "{plan.recipe_name}" não existe'
        return
    old, new = snapshots[normalize_sku(plan.old_sku)], snapshots[normalize_sku(plan.new_sku)]  # type: ignore[index]
    review.recipe_id, review.old_item_id, review.new_item_id = recipe.id, old.item_id, new.item_id
    if review.step is Step.RECIPE_AFTER:
        review.notes.append(f"depende da troca de unidade do SKU {plan.new_sku}")
    lines = (await recipes_repository.load_lines(session, company_id=ctx.company_id, recipe_ids=[recipe.id])).get(recipe.id, [])
    old_line = next((line for line in lines if line.inventory_item_id == old.item_id), None)
    new_line = next((line for line in lines if line.inventory_item_id == new.item_id), None)
    if old_line is None and new_line is not None and (new_line.gross_quantity, new_line.input_unit) == (plan.new_quantity, plan.new_unit.value):
        return  # done
    if old_line is not None and new_line is None and (old_line.gross_quantity, old_line.input_unit) == (plan.old_quantity, plan.old_unit.value):
        if recipe.recipe_type == RecipeType.SUB_RECIPE and not (
            await load_shelf_lives(session, company_id=ctx.company_id, recipe_ids=[recipe.id])
        ).get(recipe.id):
            # update_recipe refuses any edit of such a sub-recipe (Tech-spec 10, decision 56)
            review.skip = f"a ficha {plan.recipe_name} é uma sub-receita sem validade cadastrada: cadastre a validade antes"
        elif is_compatible(plan.new_unit, new.base_unit):
            review.pending = True
        elif new_review is not None and new_review.skip is None and Step.REPLACE in new_review.steps:
            review.pending = True  # the replacement runs first, in this same run
        else:
            review.skip = f"o SKU {plan.new_sku} está em {new.unit.value}: a ficha aguarda a troca de unidade dele"
        return

    def describe(line) -> str:
        return f"{show(line.gross_quantity)} {line.input_unit}" if line is not None else "nada"

    review.skip = (
        f"a linha do SKU {plan.old_sku} tem {describe(old_line)} e a do SKU {plan.new_sku} tem {describe(new_line)};"
        f" o plano espera {show(plan.old_quantity)} {plan.old_unit.value} no SKU {plan.old_sku}"
    )


# --- the writes ------------------------------------------------------------------------------------


def reason_of(now: datetime | None = None) -> str:
    day = (now or datetime.now(UTC)).astimezone(ZoneInfo(REPLACED_NAME_TIMEZONE)).strftime("%d/%m/%Y")
    return f"{REASON_PREFIX} {day}"


class StepRefused(Exception):
    """The system refused a step: the item is skipped for the rest of the run."""


def _refusal(exc: Exception) -> str:
    if isinstance(exc, AppError):
        return exc.message
    if isinstance(exc, ValidationError):
        return "; ".join(error["msg"] for error in exc.errors())
    if isinstance(exc, DBAPIError):
        return f"o banco recusou ({getattr(exc.orig, 'sqlstate', None) or type(exc.orig).__name__})"
    return str(exc)


async def _rename(session, ctx, review: ItemReview, reason: str) -> None:
    await item_service.update_item(session, ctx, review.item_id, UpdateItemRequest(name=review.plan.new_name))  # type: ignore[union-attr]


async def _change_unit(session, ctx, review: ItemReview, reason: str) -> None:
    await item_service.update_item(session, ctx, review.item_id, UpdateItemRequest(unit=review.plan.new_unit))  # type: ignore[union-attr]


async def _replace(session, ctx, review: ItemReview, reason: str) -> None:
    """The flow of unit_change.change_unit without the password and the review token of the screen: the
    plan was checked by the person, the blocks are checked again here under the lock of the references."""
    plan, item_id = review.plan, review.item_id  # type: ignore[union-attr]
    await claim_item_references(session, ctx)
    item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
    if item is None or item.replaced_by_id is not None or not item.is_active:
        raise StepRefused("o insumo mudou durante a correção")
    old = await describe_item(session, item)
    if old.balance != review.snapshot.balance:  # type: ignore[union-attr]
        raise StepRefused("o saldo mudou durante a correção")
    conversion = plan.conversion
    blocks = []
    for handler in replacement_handlers():
        blocks += [block.message for block in (await handler.plan(session, ctx, old, conversion)).blocks]
    if blocks:
        raise StepRefused("a troca de unidade foi recusada: " + "; ".join(blocks))
    old, new = await stage_replacement(
        session, ctx, item, conversion, plan.new_unit,
        from_balance=old.balance > 0, review_token=f"{TOKEN_PREFIX}{item.id.hex}",
    )  # fmt: skip
    for handler in replacement_handlers():
        await handler.apply(session, ctx, old, new, conversion, ReplacementChoices())
    await session.commit()


async def _price(session, ctx, review: ItemReview, reason: str) -> None:
    plan = review.plan
    payload = CostAdjustmentRequest.model_validate(
        {"unit_cost": str(plan.new_price), "unit": plan.price_unit.value, "reason": reason}  # type: ignore[union-attr]
    )
    await adjust_cost(session, ctx, review.item_id, payload)  # type: ignore[union-attr]


async def _restore_cost(session, ctx, item_id: uuid.UUID, base: BaseUnit, cost: Decimal, reason: str) -> None:
    unit = _BIG_UNIT[base]
    price = (cost * factor_to_base(unit)).quantize(Decimal("0.0001"))
    payload = CostAdjustmentRequest.model_validate({"unit_cost": show(price), "unit": unit.value, "reason": reason})
    await adjust_cost(session, ctx, item_id, payload)


async def _balance(session, ctx, review: ItemReview, reason: str) -> None:
    """One adjustment line to the balance of the plan, typed in kg, l or un. An increase enters at the
    average of the moment, and the average it moves by rounding is set back right after."""
    item_id, base, target = review.item_id, review.snapshot.base_unit, review.plan.new_balance
    assert target is not None
    latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item_id)
    balance = latest.balance_after if latest else Decimal(0)
    average = latest.average_cost_after if latest else None
    if balance != review.snapshot.balance:
        raise StepRefused("o saldo mudou durante a correção")
    if balance == target:
        return
    unit = _BIG_UNIT[base]
    body = {
        "movement_type": "stock_adjustment", "item_id": str(item_id),
        "quantity": show(abs(target - balance) / factor_to_base(unit)), "unit": unit.value, "reason": reason,
    }  # fmt: skip
    if target > balance:
        price = (average * factor_to_base(unit)).quantize(Decimal("0.0001")) if average is not None else Decimal(0)
        if price <= 0:
            raise StepRefused("o insumo não tem custo médio para a entrada do saldo: informe preco_novo")
        body |= {"direction": "increase", "unit_price": show(price)}
    else:
        body["direction"] = "decrease"
    await movements.create_movement(session, ctx, StockAdjustmentRequest.model_validate(body))
    if target > balance:
        after = await repository.latest_line(session, company_id=ctx.company_id, item_id=item_id)
        assert after is not None and average is not None
        if not _close(after.average_cost_after, average, _COST_TOLERANCE[base]):
            await _restore_cost(session, ctx, item_id, base, average, reason)


async def _reprice(session, ctx, review: ItemReview, reason: str) -> None:
    """An earlier run stopped between the increase and setting the average back."""
    assert review.drift_from is not None
    await _restore_cost(session, ctx, review.item_id, review.snapshot.base_unit, review.drift_from, reason)


async def _deactivate(session, ctx, review: ItemReview, reason: str) -> None:
    await item_service.set_item_status(session, ctx, review.item_id, UpdateItemStatusRequest(is_active=False))


async def _move_recipe_line(session, ctx, review: RecipeReview, reason: str) -> None:
    """The whole composition again, with the line of the old item now on the new one; the correction
    factor of the line stays."""
    plan = review.plan
    assert review.recipe_id is not None
    lines = (await recipes_repository.load_lines(session, company_id=ctx.company_id, recipe_ids=[review.recipe_id]))[review.recipe_id]
    items = []
    for line in lines:
        if line.inventory_item_id == review.old_item_id:
            net = net_from_factor(plan.new_quantity, line.correction_factor)
            items.append({"inventory_item_id": str(review.new_item_id), "unit": plan.new_unit.value, "gross_quantity": show(plan.new_quantity), "net_quantity": show(net)})
        else:
            items.append({"inventory_item_id": str(line.inventory_item_id), "unit": line.input_unit, "gross_quantity": show(line.gross_quantity), "net_quantity": show(line.net_quantity)})
    await update_recipe(session, ctx, review.recipe_id, UpdateRecipeRequest.model_validate({"items": items}))


_ITEM_WRITERS: dict[Step, Callable] = {
    Step.NAME: _rename,
    Step.UNIT: _change_unit,
    Step.REPLACE: _replace,
    Step.PRICE: _price,
    Step.BALANCE: _balance,
    Step.REPRICE: _reprice,
    Step.DEACTIVATE: _deactivate,
}
PHASES = (Step.RECIPE_BEFORE, Step.NAME, Step.UNIT, Step.REPLACE, Step.PRICE, (Step.BALANCE, Step.REPRICE), Step.DEACTIVATE, Step.RECIPE_AFTER)


@dataclass(slots=True)
class RunLog:
    done: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    failed: dict[str, str] = field(default_factory=dict)


async def apply_plan(
    session: AsyncSession,
    ctx: SecurityContext,
    item_plans: Sequence[ItemPlan],
    recipe_plans: Sequence[RecipePlan],
    *,
    log: RunLog | None = None,
    reason: str | None = None,
) -> RunLog:
    """Every phase for the whole company, each one after reading the database again. Each step commits
    (the services do); a refused one skips its item for the rest of the run."""
    log = log or RunLog()
    reason = reason or reason_of()
    first = await review_plan(session, ctx, item_plans, recipe_plans, previews=True)
    for review in first.items:  # a refused replacement skips the whole item, its name included
        if review.skip and review.skip.startswith(REPLACE_REFUSED):
            log.failed[review.key] = review.skip
    await session.rollback()
    for phase in PHASES:
        steps = phase if isinstance(phase, tuple) else (phase,)
        review = await review_plan(session, ctx, item_plans, recipe_plans, failed=log.failed)
        await session.rollback()
        if steps[0] in (Step.RECIPE_BEFORE, Step.RECIPE_AFTER):
            for recipe in review.recipes:
                if recipe.step is steps[0] and recipe.pending and recipe.skip is None:
                    await _run(session, log, recipe.plan.key, steps[0], _move_recipe_line(session, ctx, recipe, reason))
            continue
        for step in steps:
            for item in review.pending(step):
                if item.key not in log.failed:
                    await _run(session, log, item.key, step, _ITEM_WRITERS[step](session, ctx, item, reason))
    return log


async def _run(session: AsyncSession, log: RunLog, key: str, step: Step, write: Coroutine) -> None:
    try:
        await write
    except (AppError, StepRefused, ValidationError, DBAPIError) as exc:
        await session.rollback()
        log.failed[key] = f"{step.value} recusado: {_refusal(exc)}"
        print(f"  ! {key}: {log.failed[key]}")
        return
    log.done[key].append(step.value)
    print(f"  ✓ {key}: {step.value}")


# --- the report ------------------------------------------------------------------------------------


def _state(snap: Snapshot | None) -> tuple[str, str, str, str, str]:
    """As read then: the ORM object behind it may already show the corrections."""
    if snap is None:
        return ("", "", "", "", "")
    return (snap.name, snap.unit.value, show(snap.balance), show(snap.cost), "ativo" if snap.is_active else "inativo")


def print_report(review: Review, *, out=print) -> None:
    items, recipes = review.items, review.recipes
    plans = [entry.plan for entry in items]

    def count(predicate) -> int:
        return sum(1 for plan in plans if predicate(plan))

    def pending(step: Step) -> int:
        return len(review.pending(step))

    out("\nNO PLANO                         planejado  pendente agora")
    rows = [
        ("nomes", count(lambda plan: plan.new_name and plan.new_name != plan.current_name), pending(Step.NAME)),
        ("preços", count(lambda plan: plan.new_price is not None), pending(Step.PRICE)),
        ("saldos", count(lambda plan: plan.changes_balance), pending(Step.BALANCE)),
        ("trocas de grandeza", count(lambda plan: plan.changes_base), pending(Step.REPLACE)),
        ("trocas simples", count(lambda plan: plan.changes_unit and not plan.changes_base), pending(Step.UNIT)),
        ("inativações", count(lambda plan: plan.deactivate), pending(Step.DEACTIVATE)),
        ("fichas", len(recipes), sum(1 for recipe in recipes if recipe.pending and recipe.skip is None)),
    ]
    for label, planned, left in rows:
        out(f"  {label:<30} {planned:>9}  {left:>14}")
    out(f"  {'insumos pulados':<30} {'':>9}  {sum(1 for entry in items if entry.skip):>14}")

    changes = [entry for entry in items if entry.plan.changes_base]
    out("\nTROCAS DE GRANDEZA (NÃO TÊM VOLTA: o insumo antigo fica inativo, sem SKU, e um novo assume o lugar)")
    for entry in changes:
        plan = entry.plan
        state = "já feita" if entry.skip is None and Step.REPLACE not in entry.steps else ("PULADA" if entry.skip else "a fazer")
        out(
            f"  SKU {plan.sku} {plan.new_name or plan.current_name}: {plan.current_unit.value} → {plan.new_unit.value},"
            f" 1 {plan.old_base.value} = {show(plan.factor)} {plan.new_base.value} [{state}]"
        )
        if entry.preview:
            preview = entry.preview
            out(f"      saldo {show(entry.snapshot.balance)} {plan.old_base.value} → {show(preview.balance)} {plan.new_base.value};"  # type: ignore[union-attr]
                f" custo {show(entry.snapshot.cost) or 'vazio'} → {show(preview.cost) or 'vazio'} por {plan.new_base.value}")  # type: ignore[union-attr]  # fmt: skip
            for line in preview.recipes:
                out(f"      ficha {line}")
            if preview.moved:
                out("      acompanham: " + ", ".join(f"{key} {value}" for key, value in sorted(preview.moved.items())))
        for warning in entry.warnings:
            if warning.startswith("fardos"):
                out(f"      ATENÇÃO: {warning}")
        if entry.skip:
            out(f"      motivo: {entry.skip}")

    out("\nFICHAS")
    for recipe in recipes:
        plan = recipe.plan
        state = "a fazer" if recipe.pending and recipe.skip is None else ("PULADA" if recipe.skip else "já feita")
        out(
            f"  {plan.recipe_name}: SKU {plan.old_sku} {show(plan.old_quantity)} {plan.old_unit.value}"
            f" → SKU {plan.new_sku} {show(plan.new_quantity)} {plan.new_unit.value} [{state}]"
        )
        for note in recipe.notes:
            out(f"      {note}")
        if recipe.skip:
            out(f"      motivo: {recipe.skip}")

    waiting = [entry for entry in review.names if entry.waits_for and entry.skip is None]
    if waiting:
        out("\nORDEM DOS NOMES (o nome novo só fica livre depois de outro insumo)")
        for entry in waiting:
            out(f"  SKU {entry.plan.sku} → \"{entry.plan.new_name}\" depois do SKU {', '.join(entry.waits_for)}")

    skipped = [entry for entry in items if entry.skip]
    out(f"\nPULADOS ({len(skipped)}): nada é gravado neles")
    for entry in skipped:
        out(f"  SKU {entry.plan.sku} {entry.plan.current_name}: {entry.skip}")
    notes = [(entry, warning) for entry in items for warning in entry.warnings if not warning.startswith("fardos")]
    if notes:
        out("\nAVISOS")
        for entry, warning in notes:
            out(f"  SKU {entry.plan.sku}: {warning}")


def _foreseen(entry: ItemReview) -> tuple[str, str, str, str, str]:
    """What the item will be once its pending steps are written (the report)."""
    snap, plan, steps, preview = entry.snapshot, entry.plan, entry.steps, entry.preview
    if entry.skip:
        return _state(snap)
    replaced = Step.REPLACE in steps and preview is not None
    name = plan.new_name if Step.NAME in steps else snap.name
    unit = plan.new_unit if {Step.UNIT, Step.REPLACE} & set(steps) else snap.unit
    balance = plan.new_balance if Step.BALANCE in steps else (preview.balance if replaced else snap.balance)  # type: ignore[union-attr]
    if Step.PRICE in steps:
        cost = plan.target_cost
    elif Step.REPRICE in steps:
        cost = entry.drift_from
    else:
        cost = preview.cost if replaced else snap.cost  # type: ignore[union-attr]
    active = snap.is_active and Step.DEACTIVATE not in steps
    return (name or "", unit.value, show(balance), show(cost), "ativo" if active else "inativo")


def write_outcome(
    path: Path, before: Review, after: Review, log: RunLog | None = None, reasons: Review | None = None
) -> None:
    """Per SKU: what it was at the start of the run, and what it is now and what is still left; without
    a log (the report), what it will be. `reasons` is the review with this run's refusals: it says why an
    item held by a refused step is still pending."""
    after_by_key = {entry.key: entry for entry in after.items}
    reason_of_item = {entry.key: entry.skip for entry in (reasons or after).items}
    reason_of_recipe = {recipe.plan.key: recipe.skip for recipe in (reasons or after).recipes}
    later = "previsto" if log is None else "depois"
    columns = [
        "sku", "situacao", "nome_antes", "unidade_antes", "saldo_base_antes", "custo_base_antes", "status_antes",
        f"nome_{later}", f"unidade_{later}", f"saldo_base_{later}", f"custo_base_{later}", f"status_{later}",
        "feito_nesta_execucao", "pendente", "motivo", "avisos",
    ]  # fmt: skip
    with path.open("w", encoding="utf-8-sig", newline="") as handle:  # the BOM lets Excel read the accents
        writer = csv.writer(handle)
        writer.writerow(columns)
        for entry in before.items:
            now = after_by_key[entry.key]
            done = log.done.get(entry.key, []) if log else []
            reason = (log.failed.get(entry.key) if log else None) or now.skip or reason_of_item.get(entry.key) or ""
            if now.steps or reason:
                situation = "pulado" if reason and not done else "pendente"
            else:
                situation = "corrigido" if done or entry.steps else "já estava certo"
            state = _foreseen(now) if log is None else _state(now.snapshot)
            writer.writerow([
                entry.plan.sku, situation, *_state(entry.snapshot), *state,
                "; ".join(done), "; ".join(step.value for step in now.steps), reason, "; ".join(now.warnings),
            ])  # fmt: skip
        for recipe in after.recipes:
            done = log.done.get(recipe.plan.key, []) if log else []
            reason = (log.failed.get(recipe.plan.key) if log else None) or recipe.skip or reason_of_recipe.get(recipe.plan.key) or ""
            left = recipe.pending and not reason
            situation = "pulado" if reason else ("pendente" if left else ("corrigido" if done else "já estava certo"))
            writer.writerow([
                f"ficha {recipe.plan.recipe_name}", situation, f"SKU {recipe.plan.old_sku} {show(recipe.plan.old_quantity)} {recipe.plan.old_unit.value}",
                "", "", "", "", f"SKU {recipe.plan.new_sku} {show(recipe.plan.new_quantity)} {recipe.plan.new_unit.value}",
                "", "", "", "", "; ".join(done), "ficha" if left else "", reason, "; ".join(recipe.notes),
            ])  # fmt: skip


async def run(
    *, apply: bool, company_id: uuid.UUID, items_path: Path, recipes_path: Path | None, out_path: Path
) -> None:
    import src.main  # noqa: F401  # registers the modules that follow a replacement (main.py)
    from src.core.config import get_settings
    from src.core.database.session import AsyncSessionLocal, engine

    item_plans = read_item_plan(items_path)
    recipe_plans = read_recipe_plan(recipes_path) if recipes_path else []
    print(f"database host: {make_url(get_settings().DATABASE_URL).host}")
    try:
        async with AsyncSessionLocal() as session:
            if not apply:
                await session.execute(text("SET TRANSACTION READ ONLY"))
            ctx = await actor_of(session, company_id)
            print(f"company {company_id}, written as {ACTOR} (user {ctx.user_id})")
            before = await review_plan(session, ctx, item_plans, recipe_plans, previews=True)
            print_report(before)
            if not apply:
                write_outcome(out_path, before, before)
                print(f"\nReport only: nothing was written. Per SKU: {out_path}")
                return
            await session.rollback()
            if input("\nType the company id again to write these corrections: ").strip() != str(company_id):
                print("Nothing was written.")
                return
            log = await apply_plan(session, ctx, item_plans, recipe_plans)
            after = await review_plan(session, ctx, item_plans, recipe_plans)
            reasons = await review_plan(session, ctx, item_plans, recipe_plans, failed=log.failed)
            await session.rollback()
            write_outcome(out_path, before, after, log, reasons)
            left = sum(1 for entry in after.items if entry.steps or entry.skip) + sum(1 for recipe in after.recipes if recipe.pending or recipe.skip)
            print(f"\n{sum(len(steps) for steps in log.done.values())} steps written, {len(log.failed)} refused, {left} rows still pending or skipped.")
            print(f"Per SKU: {out_path}")
    except PlanError as exc:
        print("\nThe plan cannot be used; nothing was written:")
        for message in exc.messages:
            print(f"  - {message}")
        raise SystemExit(1) from None
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Correct the items of one company from a reviewed spreadsheet.")
    parser.add_argument("--company", type=uuid.UUID, required=True)
    parser.add_argument("--items", type=Path, required=True, help="plano-insumos.csv")
    parser.add_argument("--recipes", type=Path, help="plano-fichas.csv")
    parser.add_argument("--apply", action="store_true", help="write the corrections (asks for the company id again)")
    parser.add_argument("--out", type=Path, help="the CSV per SKU (default: next to --items)")
    args = parser.parse_args()
    # Next to the plan, never in the repository: it holds the data of the restaurant
    moment = datetime.now(UTC).astimezone(ZoneInfo(REPLACED_NAME_TIMEZONE)).strftime("%Y%m%d-%H%M%S")
    out = args.out or args.items.resolve().parent / f"correcao-insumos-{moment}.csv"
    # A redirected stdout on Windows is cp1252, which has no arrow nor check mark
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    # psycopg async does not work on the Windows default ProactorEventLoop (as scripts/seed.py)
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    try:
        asyncio.run(
            run(apply=args.apply, company_id=args.company, items_path=args.items, recipes_path=args.recipes, out_path=out),
            loop_factory=loop_factory,
        )
    except PlanError as exc:
        print("The plan cannot be used; nothing was written:")
        for message in exc.messages:
            print(f"  - {message}")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
