"""What validating a count writes, and what stops it (Stock-Count 16 §6.3 to §6.6). Never writes.

Each counted item is compared with the reference of now: the raw item with its marker plus the
purchases received before it (count decision 109); the semi-prepared one by its "Sem lote", its
pots and its labels, read again as they are now (decisions 100, 111, 112 and 120). A caller that
writes locks the stock items first, so what is read here does not change until its commit.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import ROUND_FLOOR, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    BaseUnit,
    CountLine,
    CountLotLine,
    ItemKind,
    LabelExitKind,
    MovementType,
    PortioningKind,
    PortionStatus,
    Unit,
    get_count_labels,
    get_item_lineage,
    get_label_exits,
    get_lines_since,
    get_unlotted_balances,
    list_countable_item_ids,
    resolve_label,
    to_display,
)
from src.modules.production.public import EstimateWindow, get_count_orders, get_item_estimates
from src.modules.stock_count.constants import (
    CONSUMPTION_WARNING_PERCENT,
    EXECUTION_ITEMS_MAX,
    POT_TOLERANCE_PERCENT,
    SURPLUS_TOLERANCE_FLOOR,
    SURPLUS_TOLERANCE_PERCENT,
)
from src.modules.stock_count.database import repository
from src.modules.stock_count.database.model import (
    Completeness,
    ExecutionKind,
    ItemStatus,
    LabelOutcome,
    StockCountExecution,
    StockCountItem,
    StockCountLabel,
    StockCountRound,
)
from src.modules.stock_count.schemas.common import RefOut
from src.modules.stock_count.schemas.results import OrderRefOut, PendingLabelOut, PendingOut, UnreadLabelOut, WarningOut
from src.modules.stock_count.services.lineage import latest, spread, sum_quantities

_ZERO = Decimal(0)


@dataclass(slots=True)
class LabelPlan:
    row: StockCountLabel
    outcome: LabelOutcome
    quantity: Decimal  # base unit, signed: what leaves or comes back
    returned_by_name: str | None = None
    lot_expired: bool = False  # the lot is past its expiry now: only a hint for the classification
    irregular: bool = False  # a pot weighed above the tolerance of its balance (decision 153)
    tolerance: Decimal = _ZERO  # the tolerance of that pot, in the base unit


@dataclass(slots=True)
class FoundLabel:
    """A used label read in the count and still used now: the admin returns or explains it (112)."""

    row: StockCountLabel
    quantity: Decimal  # what the label is worth (base unit)
    exit: LabelExitKind | None = None  # how it left the stock (decision 155)
    use_id: uuid.UUID | None = None  # the reading to reverse, when it left by one


@dataclass(slots=True)
class ItemPlan:
    item: StockCountItem
    round: StockCountRound
    recount: str | None = None  # why it must be counted again (§6.4); nothing else counts then
    quantity: Decimal = _ZERO  # raw item, or the "Sem lote" of a semi-prepared one
    lots: dict[uuid.UUID, Decimal] = field(default_factory=dict)
    labels: list[LabelPlan] = field(default_factory=list)
    found: list[FoundLabel] = field(default_factory=list)
    tolerance: Decimal = _ZERO
    discarded: set[uuid.UUID] = field(default_factory=set)  # labels and pots not found that the admin discards (D4)

    def not_found(self) -> list[LabelPlan]:
        """The labels not found that leave without a reading, the discarded ones apart (they are WASTE)."""
        return [
            label
            for label in self.labels
            if label.outcome is LabelOutcome.MISSING and label.row.portion_id not in self.discarded
        ]

    def unread(self) -> list[LabelPlan]:
        """Labels and pots not found that still hold something, discarded ones apart: each needs a
        classification before the validation (Q4C)."""
        return [
            label
            for label in self.labels
            if label.row.read_at is None and label.quantity != 0 and label.row.portion_id not in self.discarded
        ]

    def discardable(self) -> list[LabelPlan]:
        """What the admin may discard: the labels not found and the pots not found that still hold
        something (Stock-Count 63)."""
        return self.not_found() + [label for label in self.unread() if label.outcome is LabelOutcome.POT]

    def discarded_labels(self) -> list[LabelPlan]:
        """The labels and pots not found that the admin discards (D4), as `not_found` and `unread` leave them out."""
        return [label for label in self.labels if label.row.portion_id in self.discarded]

    def written_lots(self) -> dict[uuid.UUID, Decimal]:
        """What the count writes for each whole lot: a discarded pot leaves by its own WASTE line."""
        lots = dict(self.lots)
        for label in self.discarded_labels():
            if label.outcome is LabelOutcome.POT:
                lots[label.row.lot_id] -= label.quantity
        return lots

    def irregular_pots(self) -> list[LabelPlan]:
        return [label for label in self.labels if label.irregular]

    @property
    def difference(self) -> Decimal:
        """What the count writes for the item, the found labels apart (they have their own pendency)."""
        return self.quantity + sum(self.written_lots().values(), _ZERO) + sum(
            (label.quantity for label in self.not_found()), _ZERO
        )

    @property
    def surplus_above_tolerance(self) -> bool:
        """Only the "Sem lote" (or the raw item) counts: the pots follow decision 153 and the labels never
        come back as a surplus (write-off decisions 49 and 50; Stock-Count 31 §6.3)."""
        return self.recount is None and self.quantity > self.tolerance

    def line(self, returned: set[uuid.UUID], *, keep: bool = False, reissued: frozenset[uuid.UUID] = frozenset()) -> CountLine:
        """The ledger line of the item; `returned`: the found labels the admin puts back; `keep`: the
        admin keeps the current stock, so the "Sem lote" and the pots are not written (Revision 8 D3);
        `reissued`: the lots of the pots accepted above their balance that get a new label (decision 153)."""
        assert self.round.marked_at is not None  # an item to recount never gets here
        return CountLine(
            item_id=self.item.item_id,
            measured_at=self.round.marked_at,
            quantity=_ZERO if keep else self.quantity,
            lots=()
            if keep
            else tuple(
                CountLotLine(lot_id=lot_id, quantity=q, reissue_label=lot_id in reissued)
                for lot_id, q in self.written_lots().items()
                if q != 0
            ),
            missing_portions=tuple(label.row.portion_id for label in self.not_found()),
            found_portions=tuple(found.row.portion_id for found in self.found if found.row.portion_id in returned),
        )


@dataclass(slots=True)
class WriteOffPlan:
    items: list[ItemPlan]
    warnings: list[WarningOut]
    completeness: Completeness
    missing_items: int
    missing_at_closing: list[RefOut] = field(default_factory=list)  # closing only (Stock-Count 29 §6.4)
    required: frozenset[uuid.UUID] = frozenset()  # the CMV items read for this plan (Stock-Count 36 §6.2)

    def pendings(self) -> list[PendingOut]:
        """The required pendencies, in the order of the count; the surplus ones before any acceptance."""
        result = []
        for plan in self.items:
            ref = RefOut(id=plan.item.id, name=plan.item.item_name)
            unit = Unit(plan.item.unit)
            if plan.recount is not None:
                result.append(
                    PendingOut(kind="recount", item=ref, label=None, quantity=None, tolerance=None, reason=plan.recount)
                )
                continue
            if plan.surplus_above_tolerance:
                result.append(
                    PendingOut(
                        kind="surplus_above_tolerance", item=ref, label=None, quantity=to_display(plan.quantity, unit),
                        tolerance=to_display(plan.tolerance, unit), reason=None,
                    )  # fmt: skip
                )
            for pot in plan.irregular_pots():
                result.append(
                    PendingOut(
                        kind="pot_irregular", item=ref, label=_pending_label(pot.row), quantity=to_display(pot.quantity, unit),
                        tolerance=to_display(pot.tolerance, unit), reason=None,
                    )  # fmt: skip
                )
            for found in plan.found:
                result.append(
                    PendingOut(
                        kind="used_label_found", item=ref, label=_pending_label(found.row),
                        quantity=to_display(found.quantity, unit), tolerance=None, reason=None,
                        exit=found.exit.value if found.exit is not None else None, use_id=found.use_id,
                    )  # fmt: skip
                )
        return result

    def unread_labels(self) -> list[UnreadLabelOut]:
        """The labels and pots not found, to be classified before the validation (Q4C), in the order of the count."""
        return self._unread_out(lambda plan: plan.unread())

    def discarded_labels(self) -> list[UnreadLabelOut]:
        """The labels and pots not found that the admin discards, in the order of the count (the preview of the pendencies)."""
        return self._unread_out(lambda plan: plan.discarded_labels())

    def _unread_out(self, labels_of) -> list[UnreadLabelOut]:
        result = []
        for plan in self.items:
            ref, unit = RefOut(id=plan.item.id, name=plan.item.item_name), Unit(plan.item.unit)
            for label in labels_of(plan):
                result.append(
                    UnreadLabelOut(
                        item=ref, label=_pending_label(label.row), portioning=label.row.portioning,
                        quantity=to_display(-label.quantity, unit), lot_expired=label.lot_expired,
                        suggested="discarded" if label.lot_expired else "left_without_reading",
                    )  # fmt: skip
                )
        return result


def _pending_label(row: StockCountLabel) -> PendingLabelOut:
    return PendingLabelOut(portion_id=row.portion_id, lot_code=row.lot_code, label=row.label, label_code=row.label_code)


def tolerance(item: StockCountItem, marker_balance: Decimal) -> Decimal:
    """1% of the balance at the marker, at least 5 g or ml; zero for units (write-off decision 50)."""
    if BaseUnit(item.base_unit) is BaseUnit.UN:
        return _ZERO
    share = (marker_balance * SURPLUS_TOLERANCE_PERCENT / 100).to_integral_value(rounding=ROUND_FLOOR)
    return max(share, Decimal(SURPLUS_TOLERANCE_FLOOR))


def _recount_reason(item: StockCountItem, lines) -> str | None:
    """Lines written after the marker that the count cannot explain (decision 109, D1)."""
    for line in lines:
        if line.movement_type in (MovementType.COUNT_CONSUMPTION, MovementType.COUNT_SURPLUS):
            return "other_count"
        if line.movement_type is MovementType.REVERSAL:
            return "reversal"
        if item.kind == ItemKind.RAW.value and line.movement_type is not MovementType.PURCHASE:
            return "unexplained_line"
    return None


def _raw(plan: ItemPlan, parts: Decimal, lines) -> None:
    """Physical − (marker + purchases received before it): a purchase entered late still counts (C10)."""
    round_ = plan.round
    late = sum(
        (line.quantity for line in lines if line.movement_type is MovementType.PURCHASE and line.effective_at <= round_.marked_at),
        _ZERO,
    )  # fmt: skip
    plan.quantity = parts - (round_.marker_balance + late)


def _semi(plan: ItemPlan, parts: Decimal, rows: list[StockCountLabel], now: dict, found_status: dict, exits: dict) -> None:
    """The "Sem lote", the pots and the labels (decisions 100, 111, 112, 120 and 153)."""
    plan.quantity = parts - plan.round.marker_unlotted
    today = datetime.now(UTC)
    for row in rows:
        current = now.get(row.portion_id)  # in stock now, or None
        expired = current is not None and current.expires_at <= today
        if row.portioning == PortioningKind.WHOLE.value:
            irregular, limit = False, _ZERO
            if row.read_at is not None:
                delta = row.weight - row.pot_reference
                limit = row.pot_reference * POT_TOLERANCE_PERCENT / 100
                irregular = delta > limit  # weighed above its balance: the admin accepts it (decision 153)
            elif row.expected:
                delta = -(current.lot_balance if current is not None else _ZERO)  # what is left of an unread pot
            else:
                continue
            plan.lots[row.lot_id] = plan.lots.get(row.lot_id, _ZERO) + delta
            plan.labels.append(
                LabelPlan(row=row, outcome=LabelOutcome.POT, quantity=delta, lot_expired=expired, irregular=irregular, tolerance=limit)
            )
        elif row.read_at is None:
            if row.expected and current is not None:  # still in stock: it left without a reading
                plan.labels.append(
                    LabelPlan(
                        row=row, outcome=LabelOutcome.MISSING, quantity=-row.quantity,
                        returned_by_name=current.returned_by_name, lot_expired=expired,
                    )  # fmt: skip
                )
        elif row.was_used and found_status.get(row.portion_id) is PortionStatus.USED:
            label_exit = exits.get(row.portion_id)
            plan.found.append(
                FoundLabel(
                    row=row, quantity=row.quantity, exit=label_exit.kind if label_exit is not None else None,
                    use_id=label_exit.use_id if label_exit is not None else None,
                )  # fmt: skip
            )


async def _found_status(session: AsyncSession, ctx: SecurityContext, rows: list[StockCountLabel]) -> dict:
    result = {}
    for row in rows:
        label = await resolve_label(session, ctx, lot_id=row.lot_id, portion_number=row.number)
        result[row.portion_id] = label.status
    return result


async def _warnings(
    session: AsyncSession, ctx: SecurityContext, execution: StockCountExecution, plans: list[ItemPlan], lines_of: dict
) -> list[WarningOut]:
    warnings: list[WarningOut] = []
    marked = [plan.round.marked_at for plan in plans if plan.round.marked_at is not None]
    if marked:
        orders = await get_count_orders(session, ctx, measuring_from=min(marked), cut_at=execution.cut)
        for kind, refs in (("order_open_at_cut", orders.open_at_cut), ("order_completed_while_measuring", orders.completed_while_measuring)):
            warnings.extend(
                WarningOut(
                    kind=kind, item=None, order=OrderRefOut(id=ref.id, code=ref.code, recipe_name=ref.recipe_name),
                    real=None, estimated=None, received_at=None,
                )  # fmt: skip
                for ref in refs
            )
    raw = [plan for plan in plans if plan.recount is None and plan.item.kind == ItemKind.RAW.value]
    # An item whose unit changed goes on from the one it came from (Stock-Count 44 §6.7)
    lineage, raw_ids = await get_item_lineage(session, ctx), [plan.item.item_id for plan in raw]
    marked_at = await repository.previous_marked_at(
        session, company_id=ctx.company_id, stock_item_ids=spread(dict.fromkeys(raw_ids), lineage), execution_id=execution.id
    )
    starts = latest(marked_at, lineage, raw_ids, key=lambda moment: moment)
    windows = {plan.item.item_id: EstimateWindow(start=starts.get(plan.item.item_id), end=plan.round.marked_at) for plan in raw}
    estimates = sum_quantities(await get_item_estimates(session, ctx, spread(windows, lineage)), lineage, raw_ids)
    for plan in plans:
        ref, unit = RefOut(id=plan.item.id, name=plan.item.item_name), Unit(plan.item.unit)
        if plan not in raw:
            continue
        estimated, real = estimates.get(plan.item.item_id, _ZERO), -plan.quantity
        if estimated > 0 and real * 100 < estimated * CONSUMPTION_WARNING_PERCENT:
            warnings.append(
                WarningOut(
                    kind="consumption_below_estimate", item=ref, order=None, real=to_display(real, unit),
                    estimated=to_display(estimated, unit), received_at=None,
                )  # fmt: skip
            )
        for line in lines_of.get(plan.item.item_id, []):
            if line.movement_type is MovementType.PURCHASE and line.effective_at > plan.round.marked_at and not line.reversed:
                warnings.append(
                    WarningOut(
                        kind="purchase_after_marker", item=ref, order=None, real=to_display(line.quantity, unit),
                        estimated=None, received_at=line.effective_at,
                    )  # fmt: skip
                )
    return warnings


def _completeness(counted: list[StockCountItem], required: set[uuid.UUID]) -> tuple[Completeness, int]:
    """Complete: every CMV item counted, none of them excluded (decision 115, revised by 181)."""
    missing = len(required - {item.item_id for item in counted})  # an excluded CMV item is missing too
    return (Completeness.COMPLETE if missing == 0 else Completeness.PARTIAL), missing


async def plan(
    session: AsyncSession,
    ctx: SecurityContext,
    execution: StockCountExecution,
    items: list[StockCountItem],
    counted: list[StockCountItem],
    rounds: dict[uuid.UUID, StockCountRound],
    required: set[uuid.UUID],
) -> WriteOffPlan:
    """`items`: every item of the count; `counted`: the ones not excluded, each with its live round;
    `required`: the CMV items now (decision 181), read once by the caller."""
    plans = [ItemPlan(item=item, round=rounds[item.id]) for item in counted]
    marked = [plan for plan in plans if plan.round.marked_at is not None]
    lines_of = await get_lines_since(session, ctx, {plan.item.item_id: plan.round.marker_entry for plan in marked})
    semi_ids = [plan.item.item_id for plan in marked if plan.item.kind == ItemKind.SEMI_PREPARED.value]
    unlotted = await get_unlotted_balances(session, ctx, semi_ids)
    in_stock = await get_count_labels(session, ctx, semi_ids)
    now = {label.portion_id: label for labels in in_stock.values() for label in labels}  # in stock now
    round_ids = [plan.round.id for plan in marked]
    parts = await repository.parts_of_rounds(session, company_id=ctx.company_id, round_ids=round_ids)
    rows_of = await repository.labels_of_rounds(session, company_id=ctx.company_id, round_ids=round_ids)
    candidates = [row for rows in rows_of.values() for row in rows if row.read_at is not None and row.was_used and row.portioning == PortioningKind.PORTIONS.value]
    found_status = await _found_status(session, ctx, candidates)
    used_found = [row.portion_id for row in candidates if found_status.get(row.portion_id) is PortionStatus.USED]
    exits = await get_label_exits(session, ctx, used_found) if used_found else {}  # decision 155
    for plan in plans:
        round_, item = plan.round, plan.item
        if round_.marked_at is None:
            plan.recount = "no_marker"
            continue
        lines = lines_of.get(item.item_id, [])
        plan.recount = _recount_reason(item, lines)
        semi = item.kind == ItemKind.SEMI_PREPARED.value
        if plan.recount is None and semi and unlotted.get(item.item_id, _ZERO) != round_.marker_unlotted:
            plan.recount = "unlotted_changed"
        if plan.recount is not None:
            continue
        plan.tolerance = tolerance(item, round_.marker_balance)
        if semi:
            _semi(plan, parts.get(round_.id, _ZERO), rows_of.get(round_.id, []), now, found_status, exits)
        else:
            _raw(plan, parts.get(round_.id, _ZERO), lines)
    completeness, missing = _completeness(counted, required)
    warnings = await _warnings(session, ctx, execution, plans, lines_of)
    excluded = (
        [
            RefOut(id=item.id, name=item.item_name)
            for item in items
            if item.status == ItemStatus.EXCLUDED.value and item.item_id in required
        ]
        if execution.kind == ExecutionKind.CLOSING.value
        else []
    )
    return WriteOffPlan(
        items=plans, warnings=warnings, completeness=completeness, missing_items=missing,
        missing_at_closing=excluded, required=frozenset(required),
    )


def by_label(plans: list[ItemPlan]) -> dict[uuid.UUID, FoundLabel]:
    return {found.row.portion_id: found for plan in plans for found in plan.found}


def written_by_item(lines) -> dict[uuid.UUID, tuple[Decimal, Decimal]]:
    """Quantity and value written for each stock item (base unit; R$)."""
    totals: dict[uuid.UUID, list[Decimal]] = defaultdict(lambda: [_ZERO, Decimal("0.00")])
    for line in lines:
        totals[line.item_id][0] += line.quantity
        totals[line.item_id][1] += line.total_value
    return {item_id: (q, v) for item_id, (q, v) in totals.items()}

