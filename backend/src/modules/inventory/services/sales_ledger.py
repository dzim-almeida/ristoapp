"""Ledger lines of a sale posting, written only through public.py (Inventory 23; sales decisions
6, 7, 11 and 13 to 16; ADR-001 of the sales module).

The preview and the posting share one calculation (`_plan`): the number the review shows is the
number the confirmation writes (decision 15). A posting takes what the stored valid stock covers
and returns the rest as a shortfall; it never refuses for lack of stock and the ledger never goes
below zero (decision 6). Nothing here commits: the caller's use case owns the transaction. Errors
are the contract's own exceptions, never the API's.
"""

import logging
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import ROUND_DOWN, Decimal
from enum import StrEnum

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import (
    MONEY_PLACES,
    MOVEMENT_REASON_MAX_LENGTH,
    QUANTITY_PLACES,
    REFERENCE_CODE_MAX_LENGTH,
)
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, MovementType, StockMovement, StockOrigin
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, StockLevel, Unit
from src.modules.inventory.services import ledger, lots
from src.modules.inventory.services.categories import constraint_name
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.lots import LotAllocationInfo
from src.modules.inventory.services.reservations import StockReference
from src.modules.inventory.thresholds import load_thresholds, load_thresholds_cached
from src.modules.inventory.units import factor_to_base, round_to_base, to_display
from src.modules.inventory.valuation import BELOW_MINIMUM_LEVELS, replay_average, round_half_up, stock_level

logger = logging.getLogger(__name__)

_REVERSAL_UNIQUE_INDEX = "uq_stock_movements_reversal_of_id"


class SaleShortfallReason(StrEnum):
    NO_STOCK = "NO_STOCK"  # the stored valid stock ran out
    ONLY_EXPIRED = "ONLY_EXPIRED"  # what is missing would be covered by an expired lot alone


@dataclass(frozen=True, slots=True)
class SaleConsumptionRequest:
    """What a sale posting needs of one item. The caller sums per item before calling."""

    item_id: uuid.UUID
    quantity: Decimal  # base unit, > 0, before rounding (the inventory rounds once, decision 16)


@dataclass(frozen=True, slots=True)
class SaleConsumptionLine:
    """The outcome for one item, the same in the preview and in the posting."""

    item_id: uuid.UUID
    requested: Decimal  # base unit, rounded half up to a whole g/ml or 3 places in un; may be 0
    posted: Decimal  # base unit; 0 when nothing could be taken (no ledger line then)
    shortfall: Decimal  # requested - posted
    reason: SaleShortfallReason | None  # None when shortfall == 0
    total_value: Decimal  # 2 places, positive, posted x average of the moment; 0.00 when posted is 0
    unit_cost: Decimal | None  # average of the moment per base unit, 8 places; None without balance
    balance_after: Decimal  # base unit
    level_after: StockLevel
    below_minimum_after: bool  # level_after in OUT_OF_STOCK, CRITICAL or LOW
    allocations: list[LotAllocationInfo] = field(default_factory=list)  # semi-prepared only


@dataclass(frozen=True, slots=True)
class SaleConsumption:
    lines: list[SaleConsumptionLine]  # one per request, ordered by item id
    total_value: Decimal  # sum of the lines, 2 places


@dataclass(frozen=True, slots=True)
class _Coverage:
    available: Decimal  # stored valid stock, base unit, never below zero
    expired_stored: Decimal  # stored part of the expired lots; 0 for a raw item


def _validate(requests: Sequence[SaleConsumptionRequest]) -> None:
    """§6.3.1: nothing is read or written on a violation."""
    if not requests:
        raise InventoryContractError("the posting needs at least one item")
    ids = [request.item_id for request in requests]
    if len(set(ids)) != len(ids):
        raise InventoryContractError("an item appears more than once: the caller sums per item")
    if any(request.quantity <= 0 for request in requests):
        raise InventoryContractError("every quantity must be above zero")


def _validate_reference(reference: StockReference, reason: str | None) -> None:
    if reference.origin != StockOrigin.SALES:
        raise InventoryContractError("a sale posting carries the sales origin")
    if not 1 <= len(reference.code) <= REFERENCE_CODE_MAX_LENGTH:
        raise InventoryContractError(f"the reference code must have 1 to {REFERENCE_CODE_MAX_LENGTH} characters")
    if reason is not None and len(reason) > MOVEMENT_REASON_MAX_LENGTH:
        raise InventoryContractError(f"the reason must have up to {MOVEMENT_REASON_MAX_LENGTH} characters")


async def _coverage(
    session: AsyncSession, ctx: TenantContext, items: list[InventoryItem], balances: dict[uuid.UUID, Decimal], now: datetime
) -> dict[uuid.UUID, _Coverage]:
    """The stored valid stock: the manual Saída's account without the reservations (decisions 13
    and 15; D4). A raw item covers its balance; a semi-prepared item never gives its separated
    part nor an expired lot (decisions 62, 66 and 69)."""
    semi = [item.id for item in items if item.kind == ItemKind.SEMI_PREPARED]
    figures = await repository.lot_figures_by_item(session, company_id=ctx.company_id, item_ids=semi, now=now)
    held = await repository.separated_figures(session, company_id=ctx.company_id, item_ids=semi, now=now)
    coverage = {}
    for item in items:
        balance = balances[item.id]
        if item.kind != ItemKind.SEMI_PREPARED:
            coverage[item.id] = _Coverage(available=max(balance, Decimal(0)), expired_stored=Decimal(0))
            continue
        lot_figures, separated = figures.get(item.id), held.get(item.id)
        separated_total = separated.total if separated else Decimal(0)
        expired_stored = (lot_figures.expired if lot_figures else Decimal(0)) - (separated.expired if separated else Decimal(0))
        valid_stored = (balance - separated_total) - expired_stored
        coverage[item.id] = _Coverage(available=max(valid_stored, Decimal(0)), expired_stored=max(expired_stored, Decimal(0)))
    return coverage


def _exact_floor(quantity: Decimal, base: BaseUnit) -> Decimal:
    """What the stock can take of `quantity` in whole g/ml, or 3 places in un, never above it."""
    places = QUANTITY_PLACES if base is BaseUnit.UN else Decimal(1)
    return quantity.quantize(places, rounding=ROUND_DOWN)


async def _plan(
    session: AsyncSession,
    ctx: TenantContext,
    requests: Sequence[SaleConsumptionRequest],
    items: dict[uuid.UUID, InventoryItem],
    *,
    now: datetime,
    lock: bool,
) -> list[SaleConsumptionLine]:
    """The calculation shared by the preview and the posting (§6.2), one line per item in id order."""
    ordered = sorted(requests, key=lambda request: request.item_id)
    latest = {
        request.item_id: await repository.latest_line(session, company_id=ctx.company_id, item_id=request.item_id)
        for request in ordered
    }
    balances = {item_id: line.balance_after if line else Decimal(0) for item_id, line in latest.items()}
    coverage = await _coverage(session, ctx, [items[request.item_id] for request in ordered], balances, now)
    # The posting (lock=True) shares the cache of the ledger's notices: one read of the
    # parameters per sale (Inventory 28). The preview writes nothing and reads them directly.
    load = load_thresholds_cached if lock else load_thresholds
    critical_ratio = (await load(session, ctx.company_id)).critical_ratio
    planned = []
    for request in ordered:
        item, line = items[request.item_id], latest[request.item_id]
        base = BaseUnit(item.base_unit)
        balance, average = balances[item.id], line.average_cost_after if line else None
        covered = coverage[item.id]
        requested = round_to_base(request.quantity, base)
        posted = min(requested, _exact_floor(covered.available, base))
        shortfall = requested - posted
        reason = None
        if shortfall > 0:
            only_expired = covered.expired_stored > 0 and shortfall <= covered.expired_stored
            reason = SaleShortfallReason.ONLY_EXPIRED if only_expired else SaleShortfallReason.NO_STOCK
        allocations: list[LotAllocationInfo] = []
        if item.kind == ItemKind.SEMI_PREPARED and posted > 0:
            allocations = await lots.plan_outgoing_parts(
                session, ctx, item, need=posted, balance_before=balance, now=now, lock=lock
            )
        value = round_half_up(posted * average, MONEY_PLACES) if posted > 0 and average is not None else Decimal("0.00")
        balance_after = balance - posted
        level = stock_level(balance_after, item.min_stock, item.max_stock, critical_ratio)
        planned.append(
            SaleConsumptionLine(
                item_id=item.id,
                requested=requested,
                posted=posted,
                shortfall=shortfall,
                reason=reason,
                total_value=value,
                unit_cost=average,
                balance_after=balance_after,
                level_after=level,
                below_minimum_after=level in BELOW_MINIMUM_LEVELS,
                allocations=allocations,
            )
        )
    return planned


def _total(lines: list[SaleConsumptionLine]) -> Decimal:
    return sum((line.total_value for line in lines), Decimal("0.00"))


@dataclass(frozen=True, slots=True)
class ReversedSaleLine:
    """What came back to the stock of one item. Base unit; values positive."""

    item_id: uuid.UUID
    quantity: Decimal  # sum of the reversed lines of the item
    total_value: Decimal  # 2 places, the sum of the original values
    lines: int  # how many ledger lines were reversed for the item
    average_cost_after: Decimal | None  # the replayed average, 8 places; None when the balance stays 0


@dataclass(frozen=True, slots=True)
class SaleReversal:
    lines: list[ReversedSaleLine]  # one per item, ordered by item id
    total_value: Decimal  # sum, 2 places
    reversed_lines: int  # ledger lines written


class SaleReversalConflictError(InventoryContractError):
    """The posting's lines are already reversed (or reversed in part): the sales module maps it
    to POSTING_ALREADY_REVERSED."""


async def preview_sale_consumption(
    session: AsyncSession, ctx: TenantContext, requests: list[SaleConsumptionRequest]
) -> SaleConsumption:
    """The posting's calculation without writing and without locks (D3): the balance may change
    until the confirmation, which recalculates (decision 15)."""
    _validate(requests)
    found = await repository.get_items_by_ids(
        session, company_id=ctx.company_id, item_ids=[request.item_id for request in requests]
    )
    if len(found) != len(requests):
        raise InventoryContractError("unknown item")
    lines = await _plan(session, ctx, requests, {item.id: item for item in found}, now=lots.now_utc(), lock=False)
    return SaleConsumption(lines=lines, total_value=_total(lines))


async def post_sale_consumption(
    session: AsyncSession,
    ctx: SecurityContext,
    reference: StockReference,
    requests: list[SaleConsumptionRequest],
    *,
    reason: str | None,
) -> SaleConsumption:
    """One sale_consumption line per item with coverage, with the items locked one at a time in id
    order (decision 15). Takes what the stored valid stock covers and returns the rest (decision
    6); an item without coverage writes no line (D5). Inactive items are posted (D6). The same
    reference may post again: the shortfall resolution does so (D7)."""
    _validate(requests)
    _validate_reference(reference, reason)
    items = {}
    for item_id in sorted(request.item_id for request in requests):
        item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
        if item is None:
            raise InventoryContractError("unknown item")
        items[item_id] = item
    now = lots.now_utc()
    planned = await _plan(session, ctx, requests, items, now=now, lock=True)
    lines = []
    for line in planned:
        if line.posted == 0:
            lines.append(line)
            continue
        item = items[line.item_id]
        unit = Unit(item.unit)
        movement = await ledger.append(
            session,
            ctx,
            StockMovement(
                item_id=item.id,
                movement_type=MovementType.SALE_CONSUMPTION,
                input_quantity=-to_display(line.posted, unit),
                input_unit=unit,
                applied_factor=factor_to_base(unit),
                quantity=-line.posted,
                total_value=-line.total_value,
                unit_cost=line.unit_cost,
                average_cost_after=line.unit_cost,  # an outgoing line keeps the average
                reason=reason,
                origin=reference.origin,
                reference_id=reference.id,
                reference_code=reference.code,
            ),
        )
        allocations = await lots.allocate(session, ctx, item, movement, order=lots.AllocationOrder.OUTGOING, now=now)
        lines.append(
            SaleConsumptionLine(
                item_id=line.item_id,
                requested=line.requested,
                posted=line.posted,
                shortfall=line.shortfall,
                reason=line.reason,
                total_value=line.total_value,
                unit_cost=line.unit_cost,
                balance_after=line.balance_after,
                level_after=line.level_after,
                below_minimum_after=line.below_minimum_after,
                allocations=allocations,
            )
        )
    # No values, as the other logs of the module
    logger.info(
        "inventory_sale_posted",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "reference_id": str(reference.id),
            "lines": sum(1 for line in lines if line.posted > 0),
            "shortfalls": sum(1 for line in lines if line.shortfall > 0),
        },
    )
    return SaleConsumption(lines=lines, total_value=_total(lines))


async def reverse_sale_posting(
    session: AsyncSession, ctx: SecurityContext, reference: StockReference, *, reason: str
) -> SaleReversal:
    """Reverses every consumption line of a sale posting (confirmation and shortfall resolutions),
    as a whole or not at all (ADR-001; D1): one reversal line per original line, back to the same
    lots, with the average replayed as if the whole set had never existed. The items are locked
    one at a time in id order; inactive items are reversed too (D2). The sales module checks the
    password and locks the posting first; the unique index on reversal_of_id is the last defence
    (D4). Never commits (D6)."""
    if reference.origin != StockOrigin.SALES:
        raise InventoryContractError("a sale posting carries the sales origin")
    if not 1 <= len(reason) <= MOVEMENT_REASON_MAX_LENGTH:
        raise InventoryContractError(f"the reason must have 1 to {MOVEMENT_REASON_MAX_LENGTH} characters")
    originals = await repository.sale_lines_of(session, company_id=ctx.company_id, reference_id=reference.id)
    if not originals:
        # Unknown, of another company, or a posting that wrote no line
        raise InventoryContractError("the reference has no sale consumption line")
    if any(line.reference_code != reference.code for line in originals):
        raise InventoryContractError("the reference does not match its lines")
    links = await repository.reversal_links(
        session, company_id=ctx.company_id, movement_ids=[line.id for line in originals]
    )
    if links:
        raise SaleReversalConflictError("the posting is already reversed")

    by_item: dict[uuid.UUID, list[StockMovement]] = {}
    for line in originals:  # already by item and ledger order
        by_item.setdefault(line.item_id, []).append(line)
    reversed_lines: list[ReversedSaleLine] = []
    for item_id in sorted(by_item):
        item = await repository.get_item(session, company_id=ctx.company_id, item_id=item_id, for_update=True)
        if item is None:
            raise InventoryContractError("unknown item")
        lines = by_item[item_id]
        history = await repository.ledger_for_replay(session, company_id=ctx.company_id, item_id=item_id)
        # The same average for every line of the item (D3): the set leaves the replay together
        average = replay_average(history, skip={line.id for line in lines})
        for original in lines:
            latest = await repository.latest_line(session, company_id=ctx.company_id, item_id=item_id)
            assert latest is not None  # the original itself is a line of the item
            parts = await lots.plan_reversal(session, ctx, item, original, latest.balance_after)
            assert parts is not None  # a Saída coming back always fits its lots (decision 71)
            reversal = StockMovement(
                item_id=item_id,
                movement_type=MovementType.REVERSAL,
                reversal_of_id=original.id,
                input_quantity=-original.input_quantity,
                input_unit=original.input_unit,
                package_id=original.package_id,
                applied_factor=original.applied_factor,
                quantity=-original.quantity,
                total_value=-original.total_value if original.total_value is not None else None,
                unit_cost=original.unit_cost,  # an outgoing line comes back at the cost it left with
                average_cost_after=average,
                reason=reason,
                origin=original.origin,
                reference_id=original.reference_id,
                reference_code=original.reference_code,
            )
            try:
                async with session.begin_nested():
                    await ledger.append(session, ctx, reversal)
                    await lots.write_parts(session, ctx, reversal, parts)
            except IntegrityError as exc:
                # A race lost on the unique index: the caller rolls the whole transaction back
                if constraint_name(exc) == _REVERSAL_UNIQUE_INDEX:
                    raise SaleReversalConflictError("the posting is already reversed") from None
                raise
        reversed_lines.append(
            ReversedSaleLine(
                item_id=item_id,
                quantity=-sum((line.quantity for line in lines), Decimal(0)),
                total_value=-sum((line.total_value or Decimal(0) for line in lines), Decimal("0.00")),
                lines=len(lines),
                average_cost_after=average,
            )
        )
    # No values, as the other logs of the module
    logger.info(
        "inventory_sale_reversed",
        extra={
            "company_id": str(ctx.company_id),
            "actor_id": str(ctx.user_id),
            "reference_id": str(reference.id),
            "lines": len(originals),
            "items": len(reversed_lines),
        },
    )
    return SaleReversal(
        lines=reversed_lines,
        total_value=sum((line.total_value for line in reversed_lines), Decimal("0.00")),
        reversed_lines=len(originals),
    )
