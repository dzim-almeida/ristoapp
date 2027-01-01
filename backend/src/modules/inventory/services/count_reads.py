"""Reads and locks for the stock count module (Inventory 27 §6.2; Inventory 28 §6.7). Exposed by
public.py. No commit and no ledger write: what a count writes is in count_ledger.py.
"""

import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from itertools import pairwise

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.constants import EXPIRED_LOSS_REASON
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import MovementType, StockOrigin
from src.modules.inventory.services.contract import InventoryContractError
from src.modules.inventory.services.count_ledger import lock_rows


@dataclass(frozen=True, slots=True)
class StockMarker:
    """The ledger marker of an item: the entry number of its last line that is not a cost adjustment,
    with the balance and average cost of its last line of all (base unit; cost per base unit, 8
    places). Inventory 60 §6.4: a cost adjustment moves no quantity, so it never moves the marker."""

    item_id: uuid.UUID
    entry_number: int  # 0 without lines
    balance: Decimal
    average_cost: Decimal | None


@dataclass(frozen=True, slots=True)
class ItemPackageInfo:
    id: uuid.UUID
    item_id: uuid.UUID
    name: str
    factor: Decimal  # base units per package, 4 places
    is_active: bool


async def get_stock_markers(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, StockMarker]:
    """The ledger marker of each item with its balance and average cost, read in one statement (a cost
    adjustment does not move the marker, but its average is the one returned; Inventory 60 §6.4). Reads
    only (no lock, no commit). A reader that needs consistency compares markers: a changed
    `entry_number` means a line that moves quantity was written, even if the balance came back to the
    same value."""
    if not item_ids:
        return {}
    # One statement decides who is absent and reads the three values together (D2)
    rows = await repository.get_latest_markers(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    return {
        item_id: StockMarker(item_id=item_id, entry_number=entry, balance=balance, average_cost=cost)
        for item_id, (entry, balance, cost) in rows.items()
    }


async def get_unlotted_balances(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    """"Sem lote" of each item: balance − sum of its lots (base unit). Two reads: a caller that needs
    them of one moment locks the items first. Ids of other companies are absent."""
    markers = await get_stock_markers(session, ctx, item_ids)
    figures = await repository.lot_figures_by_item(
        session, company_id=ctx.company_id, item_ids=list(markers), now=datetime.now(UTC)
    )
    return {
        item_id: marker.balance - (figures[item_id].lotted if item_id in figures else Decimal(0))
        for item_id, marker in markers.items()
    }


async def get_item_packages(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[ItemPackageInfo]]:
    """Packages of each item, active or not, by name. Items of the company without packages map to [];
    ids of other companies are absent."""
    if not item_ids:
        return {}
    items = await repository.get_items_by_ids(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    result: dict[uuid.UUID, list[ItemPackageInfo]] = {item.id: [] for item in items}
    if not result:
        return result
    packages = await repository.get_packages_of_items(session, company_id=ctx.company_id, item_ids=list(result))
    for package in packages:
        result[package.item_id].append(
            ItemPackageInfo(
                id=package.id,
                item_id=package.item_id,
                name=package.name,
                factor=package.factor,
                is_active=package.is_active,
            )
        )
    return result


async def list_active_item_ids(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    category_ids: Collection[uuid.UUID] | None = None,
    limit: int = 1000,
) -> list[uuid.UUID]:
    """Ids of the company's active items (any kind), optionally in the given categories, by category
    name then item name. `limit` bounds the answer: a caller that must refuse an oversized selection
    asks for its maximum plus one."""
    return await repository.list_active_item_ids(
        session,
        company_id=ctx.company_id,
        category_ids=list(category_ids) if category_ids is not None else None,
        limit=limit,
    )


async def list_countable_item_ids(session: AsyncSession, ctx: TenantContext, *, limit: int) -> list[uuid.UUID]:
    """What a complete count holds (count decision 115): the active items and the inactive ones with a
    balance, by category name then item name."""
    return await repository.list_countable_item_ids(session, company_id=ctx.company_id, limit=limit)


async def list_cmv_countable_item_ids(session: AsyncSession, ctx: TenantContext, *, limit: int) -> list[uuid.UUID]:
    """What a complete count holds since the CMV groups agreement (decisions 150 and 180): the active
    items and the inactive ones with a balance, of the groups that count in the CMV, by category name
    then item name."""
    return await repository.list_countable_item_ids(session, company_id=ctx.company_id, limit=limit, cmv_only=True)


@dataclass(frozen=True, slots=True)
class ItemGroupRef:
    """The item group of an item (Inventory 47: every item has one), as the stock count freezes it."""

    id: uuid.UUID
    name: str
    color_position: int | None  # None only for the system group (Preparos); without a default on purpose
    counts_in_cmv: bool  # the mark of now, not the one of an older count (Inventory 72)
    is_system: bool  # the group of the semi-prepared items


async def get_item_groups(
    session: AsyncSession, ctx: TenantContext, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ItemGroupRef]:
    """The item group of each item of the company (Stock-Count 38: a complete count is divided by them).
    Reads only; ids of another company or unknown ones are absent."""
    rows = await repository.get_item_group_refs(session, company_id=ctx.company_id, item_ids=list(set(item_ids)))
    return {
        item_id: ItemGroupRef(group_id, name, color_position, counts_in_cmv, is_system)
        for item_id, (group_id, name, color_position, counts_in_cmv, is_system) in rows.items()
    }


async def get_group_refs(
    session: AsyncSession, ctx: TenantContext, group_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ItemGroupRef]:
    """The item groups of the company among the given ids (remodeling decision 186: a partial count
    by item group refuses an unknown one). Reads only; another company's or unknown ids are absent.
    The system group (Preparos) is a group like the others."""
    rows = await repository.get_group_refs(session, company_id=ctx.company_id, group_ids=list(set(group_ids)))
    return {
        group_id: ItemGroupRef(group_id, name, color_position, counts_in_cmv, is_system)
        for group_id, (name, color_position, counts_in_cmv, is_system) in rows.items()
    }


async def list_countable_item_ids_of_groups(
    session: AsyncSession, ctx: TenantContext, group_ids: Collection[uuid.UUID], *, limit: int
) -> list[uuid.UUID]:
    """What a partial count by item group holds (remodeling decision 186): the active items and the
    inactive ones with a balance of the given groups, CMV or not, by category name then item name.
    `limit` bounds the answer: the caller asks for its maximum plus one."""
    if not group_ids:
        return []
    return await repository.list_countable_item_ids(
        session, company_id=ctx.company_id, limit=limit, group_ids=list(set(group_ids))
    )


async def has_cmv_group(session: AsyncSession, ctx: TenantContext) -> bool:
    """Whether some group of the company counts in the CMV (L3: a complete count needs one)."""
    return await repository.has_cmv_group(session, company_id=ctx.company_id)


# --- what the validation of a count reads (Inventory 28) ------------------------------------------


@dataclass(frozen=True, slots=True)
class LedgerLineInfo:
    """A ledger line written after the marker of an item (count decision 109)."""

    movement_id: uuid.UUID
    item_id: uuid.UUID
    entry_number: int
    movement_type: MovementType
    origin: StockOrigin | None
    reference_id: uuid.UUID | None
    reference_code: str | None
    reversal_of_id: uuid.UUID | None
    reversed: bool
    quantity: Decimal  # base unit, signed
    actor_name: str
    reason: str | None
    effective_at: datetime  # the receipt, for an Entrada (decision 130)
    created_at: datetime


async def lock_stock_items(session: AsyncSession, ctx: SecurityContext, item_ids: Collection[uuid.UUID]) -> None:
    """Locks the items one at a time in id order, as every writer does. Unknown ids raise
    InventoryContractError. The caller reads the markers again after this (write-off decision 52).
    It only locks: a replaced item is refused by whoever writes in the ledger, with its own code (Inventory 62)."""
    await lock_rows(session, ctx, item_ids)


async def get_lines_since(
    session: AsyncSession, ctx: TenantContext, markers: Mapping[uuid.UUID, int]
) -> dict[uuid.UUID, list[LedgerLineInfo]]:
    """Ledger lines of each item written after its marker, in ledger order, with the date of the fact:
    the reference of decision 109 needs both. Cost adjustments are left out (Inventory 60 §6.4). Items of the company without new lines map to [];
    ids of other companies are absent."""
    if not markers:
        return {}
    known = await repository.get_latest_markers(session, company_id=ctx.company_id, item_ids=list(markers))
    result: dict[uuid.UUID, list[LedgerLineInfo]] = {item_id: [] for item_id in known}
    rows = await repository.lines_after(
        session, company_id=ctx.company_id, markers={item_id: markers[item_id] for item_id in known}
    )
    for movement, is_reversed in rows:
        result[movement.item_id].append(
            LedgerLineInfo(
                movement_id=movement.id,
                item_id=movement.item_id,
                entry_number=movement.entry_number,
                movement_type=MovementType(movement.movement_type),
                origin=StockOrigin(movement.origin) if movement.origin else None,
                reference_id=movement.reference_id,
                reference_code=movement.reference_code,
                reversal_of_id=movement.reversal_of_id,
                reversed=is_reversed,
                quantity=movement.quantity,
                actor_name=movement.actor_name,
                reason=movement.reason,
                effective_at=movement.effective_at,
                created_at=movement.created_at,
            )
        )
    return result


# --- totals for the count report and the CMV (Stock-Count 18) --------------------------------


@dataclass(frozen=True, slots=True)
class EntryWindow:
    after: int  # exclusive entry number; 0 = since ever
    until: int  # inclusive


@dataclass(frozen=True, slots=True)
class LedgerTotal:
    """The lines of an item of one type, summed. A reversal comes apart, with the type of its
    original and its own sign (Stock-Count 18 §6.1)."""

    item_id: uuid.UUID
    movement_type: MovementType
    reversal: bool
    quantity: Decimal  # base unit, signed
    value: Decimal  # R$, signed


def _totals(rows) -> list[LedgerTotal]:
    return [
        LedgerTotal(item_id=item_id, movement_type=MovementType(kind), reversal=is_reversal, quantity=quantity, value=value)
        for item_id, kind, is_reversal, quantity, value in rows
    ]


async def get_item_ledger_totals(
    session: AsyncSession, ctx: TenantContext, windows: Mapping[uuid.UUID, EntryWindow]
) -> dict[uuid.UUID, list[LedgerTotal]]:
    """The lines of each item inside its entry window, by type. Items without lines in it, and
    ids of other companies, are absent. One query."""
    rows = await repository.ledger_totals(
        session, company_id=ctx.company_id, entries={item_id: (w.after, w.until) for item_id, w in windows.items()}
    )
    result: dict[uuid.UUID, list[LedgerTotal]] = {}
    for total in _totals(rows):
        result.setdefault(total.item_id, []).append(total)
    return result


# --- ledger by cycle, for the CMV by closings (Inventory 37 §6.2 and §6.3) ----------------------


@dataclass(frozen=True, slots=True)
class CycleLedgerTotal:
    """The lines of one item and type inside one segment between closings, summed in R$ (signed).
    A reversal carries the type of its original. Purchases and initial balances are here."""

    segment: int  # lines with the date of the fact in (breaks[segment - 1], breaks[segment]]
    item_id: uuid.UUID
    movement_type: MovementType
    value: Decimal


@dataclass(frozen=True, slots=True)
class DatedReversal:
    """A reversal dated after its original line (count decision 148)."""

    reversal_id: uuid.UUID
    item_id: uuid.UUID
    movement_type: MovementType  # the type of the original
    original_effective_at: datetime
    effective_at: datetime  # when the reversal was written
    value: Decimal  # R$ of the reversal, signed
    reason: str | None
    actor_name: str


def checked_breaks(breaks: Sequence[datetime]) -> list[datetime]:
    """Dates that cut the ledger into segments: at least one, with time zone, in increasing order."""
    if not breaks:
        raise InventoryContractError("the cycle reads need at least one closing")
    if any(moment.tzinfo is None for moment in breaks):
        raise InventoryContractError("the closings need a time zone")
    if any(later <= earlier for earlier, later in pairwise(breaks)):
        raise InventoryContractError("the closings must be in increasing order")
    return list(breaks)


async def get_cycle_ledger_totals(
    session: AsyncSession,
    ctx: TenantContext,
    *,
    breaks: Sequence[datetime],
    item_ids: Collection[uuid.UUID] | None = None,
    entries_until: Mapping[uuid.UUID, int] | None = None,
) -> list[CycleLedgerTotal]:
    """Every line of the company up to the last break, by segment, item and type. A line at a break
    belongs to the segment the break closes. entries_until: for each item given, only the lines with
    entry_number up to it (the ledger as a validation saw it, Q2A); other items as they are. One query."""
    checked = checked_breaks(breaks)
    rows = await repository.cycle_ledger_totals(
        session,
        company_id=ctx.company_id,
        breaks=checked,
        item_ids=list(item_ids) if item_ids is not None else None,
        entries_until=dict(entries_until or {}),
    )
    return [
        CycleLedgerTotal(segment=segment, item_id=item_id, movement_type=MovementType(kind), value=value)
        for segment, item_id, kind, value in rows
    ]


async def get_dated_reversals(
    session: AsyncSession, ctx: TenantContext, *, original_after: datetime, original_until: datetime
) -> list[DatedReversal]:
    """Reversals whose original has its date of the fact in (original_after, original_until] and
    that were dated later than it (count decision 148). One query, by original date."""
    rows = await repository.dated_reversals(
        session, company_id=ctx.company_id, original_after=original_after, original_until=original_until
    )
    return [
        DatedReversal(
            reversal_id=reversal.id,
            item_id=reversal.item_id,
            movement_type=MovementType(original.movement_type),
            original_effective_at=original.effective_at,
            effective_at=reversal.effective_at,
            value=reversal.total_value or Decimal(0),
            reason=reversal.reason,
            actor_name=reversal.actor_name,
        )
        for reversal, original in rows
    ]


# --- the last exit of a label (Inventory 38 §6.6) ------------------------------------------------


class LabelExitKind(StrEnum):
    READING = "reading"  # label_use or production_use of a reading: the admin reverses it (152)
    LOSS = "loss"  # a lot loss (Inventory 39): the admin reverses it (160)
    DISCARD = "discard"  # an expired lot discarded: not reversible
    COUNT = "count"  # written off by a validated count


@dataclass(frozen=True, slots=True)
class LabelExit:
    kind: LabelExitKind
    use_id: uuid.UUID | None  # READING only
    movement_id: uuid.UUID  # the line that took it out


async def get_label_exits(
    session: AsyncSession, ctx: TenantContext, portion_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, LabelExit]:
    """The line that took each used label out of the stock, by its last allocation. Labels in stock,
    and ids of other companies, are absent. One query."""
    exits: dict[uuid.UUID, LabelExit] = {}
    rows = await repository.label_exits(session, company_id=ctx.company_id, portion_ids=list(set(portion_ids)))
    for portion_id, movement_id, movement_type, origin, reason, use_id in rows:
        if origin == StockOrigin.STOCK_COUNT:
            kind = LabelExitKind.COUNT
        elif use_id is not None:
            kind = LabelExitKind.READING
        elif movement_type == MovementType.WASTE:
            kind = LabelExitKind.DISCARD if reason == EXPIRED_LOSS_REASON else LabelExitKind.LOSS
        else:
            continue
        exits[portion_id] = LabelExit(kind, use_id if kind is LabelExitKind.READING else None, movement_id)
    return exits
