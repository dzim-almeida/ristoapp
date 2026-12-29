"""A new item takes the place of one whose unit of measure changed (Inventory 62; unit agreement,
decisions 23 to 40): the inventory's part, and the contract through which the other modules take theirs.

The inventory imports no business module: each one registers a handler (main.py). Nothing here commits:
the use case of the change (Inventory 63) owns the transaction and holds the references of the company
(services/references.py)."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import ITEM_NAME_MAX_LENGTH, REPLACED_NAME_TIMEZONE
from src.modules.inventory.conversion import ItemLineage, UnitConversion, smallest_step
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    AuditAction,
    InventoryItem,
    InventoryItemReplacement,
    MovementType,
    StockMovement,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.services import audit, ledger, supplier_bridge
from src.modules.inventory.services.items import audit_item, item_snapshot, normalize_sku
from src.modules.inventory.units import base_unit_of, factor_to_base, to_display, unit_label
from src.modules.inventory.valuation import stock_value, unit_cost

_ZERO = Decimal(0)


# --- contract of the modules -----------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ReplacedItem:
    """The item that gives way, as it stands before the change. Quantity and cost in its base unit."""

    id: uuid.UUID
    name: str
    sku: str | None
    unit: Unit
    base_unit: BaseUnit
    balance: Decimal
    average_cost: Decimal | None


@dataclass(frozen=True, slots=True)
class NewItem:
    """The item that takes its place, already written."""

    id: uuid.UUID
    name: str
    sku: str | None
    unit: Unit
    base_unit: BaseUnit
    balance: Decimal
    average_cost: Decimal | None


@dataclass(frozen=True, slots=True)
class ReplacementBlock:
    """Why the change is refused, and what the person does about it."""

    code: str  # e.g. "ITEM_IN_OPEN_COUNT"
    message: str  # PT-BR, ready for the screen


@dataclass(frozen=True, slots=True)
class RecipeChange:
    """A recipe line before and after the change (Tech-spec 23 §5), for the person to check."""

    recipe_id: uuid.UUID
    code: str
    name: str
    is_active: bool
    old_quantity: Decimal  # gross, as typed
    old_unit: Unit
    new_quantity: Decimal  # gross, new base unit
    new_unit: Unit
    old_line_cost: Decimal | None  # R$, 2 places
    new_line_cost: Decimal | None  # with the rounded quantity
    deviation_percent: Decimal | None  # new over old line cost, signed, 1 place
    is_zero: bool  # rounds to zero: the person has to correct it


@dataclass(frozen=True, slots=True)
class ReplacementPlan:
    """What a module will do, or why it will not."""

    blocks: tuple[ReplacementBlock, ...] = ()
    moved: Mapping[str, int] = field(default_factory=dict)  # "purchases": 2
    recipes: tuple[RecipeChange, ...] = ()
    fingerprint: str = ""  # changes whenever what the person checked changes


@dataclass(frozen=True, slots=True)
class ReplacementChoices:
    """The recipe quantities the person corrected, in the order of the request: (recipe, new gross
    quantity in the new base unit)."""

    recipe_quantities: tuple[tuple[uuid.UUID, Decimal], ...] = ()


class ReplacementHandler(Protocol):
    """How a module follows the change. `plan` only reads; `apply` writes, without committing, with the
    references of the company claimed."""

    name: str

    async def plan(
        self, session: AsyncSession, ctx: SecurityContext, item: ReplacedItem, conversion: UnitConversion
    ) -> ReplacementPlan: ...

    async def apply(
        self,
        session: AsyncSession,
        ctx: SecurityContext,
        item: ReplacedItem,
        new_item: NewItem,
        conversion: UnitConversion,
        choices: ReplacementChoices,
    ) -> None: ...


_handlers: dict[str, ReplacementHandler] = {}


def register_replacement_handler(handler: ReplacementHandler) -> None:
    """Called by main.py, in the order the modules take their part. The same name takes the same place:
    create_app runs more than once in the tests."""
    _handlers[handler.name] = handler


def replacement_handlers() -> tuple[ReplacementHandler, ...]:
    return tuple(_handlers.values())


# --- reads -----------------------------------------------------------------------------------------


async def get_item_lineage(session: AsyncSession, ctx: TenantContext) -> ItemLineage:
    """Every change of unit of the company, in one query. Whoever sums the past of an item reads the
    older ones through it."""
    return ItemLineage(await repository.replacement_links(session, company_id=ctx.company_id))


async def describe_item(session: AsyncSession, item: InventoryItem) -> ReplacedItem:
    latest = await repository.latest_line(session, company_id=item.company_id, item_id=item.id)
    return ReplacedItem(
        id=item.id,
        name=item.name,
        sku=item.sku,
        unit=Unit(item.unit),
        base_unit=BaseUnit(item.base_unit),
        balance=latest.balance_after if latest else _ZERO,
        average_cost=latest.average_cost_after if latest else None,
    )


# --- the inventory's part --------------------------------------------------------------------------


def converted_limits(
    minimum: Decimal | None, maximum: Decimal | None, conversion: UnitConversion
) -> tuple[Decimal | None, Decimal | None]:
    """Minimum and maximum in the new base. A minimum above zero never becomes zero (it would turn the
    warning off), and the maximum stays above the minimum, one step at least."""
    if minimum is not None:
        minimum = conversion.quantity_above_zero(minimum) if minimum > 0 else _ZERO
    if maximum is not None:
        maximum = conversion.quantity_above_zero(maximum)
        if minimum is not None and maximum <= minimum:
            maximum = minimum + smallest_step(conversion.new_base)
    return minimum, maximum


def replaced_name(name: str, unit: Unit, day: str, attempt: int = 1) -> str:
    """"Queijo (antigo, kg, 23/12/2026)". The name is cut so that the suffix always fits (§6.5)."""
    suffix = f" (antigo, {unit_label(unit)}, {day}{f' {attempt}' if attempt > 1 else ''})"
    return name[: ITEM_NAME_MAX_LENGTH - len(suffix)].rstrip() + suffix


async def free_replaced_name(
    session: AsyncSession, company_id: uuid.UUID, name: str, unit: Unit, *, now: datetime | None = None
) -> str:
    day = (now or datetime.now(UTC)).astimezone(ZoneInfo(REPLACED_NAME_TIMEZONE)).strftime("%d/%m/%Y")
    attempt = 1
    while True:  # a change there and back on the same day repeats the name
        candidate = replaced_name(name, unit, day, attempt)
        taken = await repository.find_item_by_normalized_name(
            session, company_id=company_id, normalized_name=normalize_name(candidate)
        )
        if taken is None:
            return candidate
        attempt += 1


def opening_of(old: ReplacedItem, conversion: UnitConversion) -> tuple[Decimal, Decimal | None]:
    """The balance and the average cost the new item starts with. The cost is the old one per new unit, so
    that the recipes keep theirs; only when its rounding would move the stock value by a cent does it come
    from the value. The other way around, the last gram of a cheap item, worth R$ 0.00, would cost nothing."""
    cost = conversion.unit_cost(old.average_cost) if old.average_cost is not None else None
    if old.balance <= 0:
        return _ZERO, cost
    quantity, value = conversion.quantity_above_zero(old.balance), stock_value(old.balance, old.average_cost)
    if cost is None or stock_value(quantity, cost) != value:
        cost = unit_cost(value, quantity)
    return quantity, cost


async def stage_replacement(
    session: AsyncSession,
    ctx: SecurityContext,
    item: InventoryItem,
    conversion: UnitConversion,
    unit: Unit,
    *,
    from_balance: bool,
    review_token: str,
) -> tuple[ReplacedItem, NewItem]:
    """The new item with the value of the old one, and the old one locked for good (§6.4). The item is
    locked and the references of the company are claimed; the caller has checked that it is an active raw
    item. No commit."""
    old = await describe_item(session, item)
    before = item_snapshot(item)
    now = datetime.now(UTC)
    value = stock_value(old.balance, old.average_cost)
    unit_name = unit_label(unit)
    # 1. What the old item holds goes out, before the bank refuses its lines
    if old.balance > 0:
        await ledger.append(
            session,
            ctx,
            StockMovement(
                item_id=item.id,
                movement_type=MovementType.UNIT_CHANGE,
                input_quantity=-to_display(old.balance, old.unit),
                input_unit=old.unit,
                applied_factor=factor_to_base(old.unit),
                quantity=-old.balance,
                total_value=-value,
                unit_cost=old.average_cost if old.average_cost is not None else _ZERO,
                average_cost_after=old.average_cost,
                reason=f"Troca de unidade: passou para {old.name} em {unit_name}",
            ),
            effective_at=now,
        )
    # 2. The old item gives its name and SKU away
    item.name = await free_replaced_name(session, ctx.company_id, old.name, old.unit, now=now)
    item.normalized_name, item.normalized_sku = normalize_name(item.name), None
    sku_key = normalize_sku(old.sku)
    item.sku, item.is_active = None, False
    await session.flush()
    # 3. The new one takes everything a person registered, but the packages (decision 30)
    minimum, maximum = converted_limits(item.min_stock, item.max_stock, conversion)
    new = InventoryItem(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        group_id=item.group_id,
        category_id=item.category_id,
        name=old.name,
        normalized_name=normalize_name(old.name),
        sku=old.sku,
        normalized_sku=sku_key,
        description=item.description,
        base_unit=base_unit_of(unit),
        unit=unit,
        min_stock=minimum,
        max_stock=maximum,
        is_active=True,
        kind=ItemKind.RAW,
        correction_factor=item.correction_factor,
        is_resale=item.is_resale and unit is Unit.UN,  # sold at the register in units (sales decision 28)
        last_counted_at=item.last_counted_at,
    )
    await repository.add_item(session, new)
    # 4. The link: from here on the database refuses any line of the old item
    await repository.add_replacement(
        session,
        InventoryItemReplacement(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            old_item_id=item.id,
            new_item_id=new.id,
            old_name=old.name,
            old_base_unit=conversion.old_base,
            new_base_unit=conversion.new_base,
            old_quantity=conversion.old_quantity,
            new_quantity=conversion.new_quantity,
            from_balance=from_balance,
            transferred_value=value,
            review_token=review_token,
            actor_name=ctx.name,
        ),
    )
    item.replaced_by_id = new.id
    await session.flush()
    # 5. What the new one starts with
    line = _opening_line(new, old, item.name, conversion, value)
    if line is not None:
        await ledger.append(session, ctx, line, effective_at=now)
    # 6. The same suppliers, with the price per new unit
    await supplier_bridge.copy_item_links(session, ctx, item.id, new.id, conversion)
    # 7. Who did it
    after = item_snapshot(item) | {"replaced_by_id": str(new.id)}
    await audit_item(session, ctx, item, AuditAction.UPDATE, audit.diff(before | {"replaced_by_id": None}, after))
    created = item_snapshot(new) | {"replaces": str(item.id)}
    await audit_item(session, ctx, new, AuditAction.CREATE, audit.diff({}, created))
    return old, NewItem(
        id=new.id,
        name=new.name,
        sku=new.sku,
        unit=unit,
        base_unit=conversion.new_base,
        balance=line.quantity if line is not None else _ZERO,
        average_cost=line.average_cost_after if line is not None else None,
    )


def _opening_line(
    new: InventoryItem, old: ReplacedItem, replaced: str, conversion: UnitConversion, value: Decimal
) -> StockMovement | None:
    """The balance with the value that left the old item; without balance, only the cost, so that the
    recipes keep it; without either, nothing."""
    unit = Unit(new.unit)
    quantity, cost = opening_of(old, conversion)
    if old.balance > 0:
        return StockMovement(
            item_id=new.id,
            movement_type=MovementType.UNIT_CHANGE,
            input_quantity=to_display(quantity, unit),
            input_unit=unit,
            applied_factor=factor_to_base(unit),
            quantity=quantity,
            total_value=value,
            unit_cost=cost,
            average_cost_after=cost,
            reason=f"Troca de unidade: veio de {replaced}",
        )
    if cost is None:
        return None
    return StockMovement(
        item_id=new.id,
        movement_type=MovementType.COST_ADJUSTMENT,
        input_quantity=_ZERO,
        input_unit=unit,
        applied_factor=factor_to_base(unit),
        quantity=_ZERO,
        total_value=Decimal("0.00"),
        unit_cost=cost,
        average_cost_after=cost,
        reason=f"Custo trazido de {replaced}",
    )
