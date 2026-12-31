"""The CMV by closed cycle (Stock-Count 30; count decisions 85, 116, 117, 130, 131, 142 to 148; ADR-003).
Admin only, computed on read from the ledger.

A cycle goes from one closing to the next, and only exists as a number when both closings are
complete (146): for each item, `opening + entries + cost adjustments - closing = CMV`, and the CMV is
the sum of the lines that are not a purchase, an initial balance nor a cost adjustment (Stock-Count
42). `build_cycles` is pure; the readers below it add the revisions (148) and the partial counts of each cycle.
"""

import uuid
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import (
    CycleLedgerTotal,
    DatedReversal,
    ItemKind,
    ItemLineage,
    MovementType,
    get_cycle_ledger_totals,
    get_dated_reversals,
    get_item_lineage,
    get_lines_since,
    get_stock_items,
)
from src.modules.production.public import NestedSemiUse, get_nested_semi_use
from src.modules.sales.public import SalesSummary, get_sales_summaries
from src.modules.stock_count import errors
from src.modules.stock_count.constants import (
    CMV_PERIOD_MAX_DAYS,
    DEFAULT_TIMEZONE,
    OPERATIONAL_DAY_START_HOUR,
    SALES_COMPARISON_ENABLED,
    format_code,
)
from src.modules.stock_count.database import repository
from src.modules.stock_count.schemas.cmv import (
    CmvCyclesOut,
    CmvQuery,
    CycleCompositionOut,
    CycleDetailOut,
    CycleEndOut,
    CycleItemOut,
    CycleOut,
    CyclePartsOut,
    CycleRevisionOut,
    IncompleteCycleOut,
)
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut
from src.modules.stock_count.services.cycle_sales import CycleSales, cycle_sales, cycle_window, period_sales
from src.modules.stock_count.services.divergence import CENTS, HUNDRED
from src.modules.stock_count.services.lineage import merge_cycle_totals, merge_scope
from src.modules.stock_count.services.sales_day import operational_day

TENTH = Decimal("0.1")
_ZERO = Decimal(0)
_ZONE = ZoneInfo(DEFAULT_TIMEZONE)  # decision 9
# What enters the stock without being a consumption: never part of the CMV (planning §3)
_ENTRIES = frozenset({MovementType.PURCHASE, MovementType.INITIAL_BALANCE})
# What changes the stock value without anything leaving: a part of its own (Stock-Count 42; ADR-004)
_COST_ADJUSTMENTS = frozenset({MovementType.COST_ADJUSTMENT})
# The stock an item passes to the one that takes its place is no part either (Stock-Count 44); the lines
# leave in merge_cycle_totals, and this is the second defence
_NOT_PARTS = _ENTRIES | _COST_ADJUSTMENTS | {MovementType.UNIT_CHANGE}


def stock_cmv_percent(total: Decimal, stock_value: Decimal) -> Decimal | None:
    """The CMV over the stock of the cycle (opening + purchases), never over the opening alone."""
    if stock_value <= 0:
        return None
    return (total / stock_value * HUNDRED).quantize(TENTH, rounding=ROUND_HALF_UP)


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time(OPERATIONAL_DAY_START_HOUR), tzinfo=_ZONE).astimezone(UTC)


# --- the pure core -------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ClosingInfo:
    execution_id: uuid.UUID
    code: str
    cut_at: datetime
    complete: bool
    reversed_at: datetime | None
    reversal_reason: str | None
    last_sales_day: date | None = None  # of the closing, confirmed by the admin (sales decision 205)


@dataclass(frozen=True, slots=True)
class Parts:
    """What left the stock in R$, by part, with the signs of count decision 85."""

    raw_counted: Decimal = _ZERO
    semi_produced: Decimal = _ZERO
    semi_out: Decimal = _ZERO
    losses: Decimal = _ZERO
    surpluses: Decimal = _ZERO
    adjustments: Decimal = _ZERO
    others: Decimal = _ZERO

    @property
    def total(self) -> Decimal:
        return (
            self.raw_counted - self.semi_produced + self.semi_out + self.losses - self.surpluses
            + self.adjustments + self.others
        )  # fmt: skip

    @property
    def unexplained(self) -> Decimal:
        """Raw that left the stock and did not become semi (decision 85). Without the sales of the cycle it holds the
        direct use in dishes as well (COMO-FUNCIONA): never called theft (decision 117)."""
        return self.raw_counted - self.semi_produced

    def __add__(self, other: "Parts") -> "Parts":
        return Parts(
            self.raw_counted + other.raw_counted, self.semi_produced + other.semi_produced,
            self.semi_out + other.semi_out, self.losses + other.losses, self.surpluses + other.surpluses,
            self.adjustments + other.adjustments, self.others + other.others,
        )  # fmt: skip


@dataclass(frozen=True, slots=True)
class ItemCycle:
    item_id: uuid.UUID
    opening: Decimal  # S0
    entries: Decimal  # C
    closing: Decimal  # S1
    parts: Parts
    cost_adjustments: Decimal = _ZERO  # A: the cost adjustment lines of the cycle, signed (Stock-Count 42)
    initial_balance: Decimal = _ZERO  # the part of the entries that is not a purchase (Stock-Count 71)

    @property
    def cmv(self) -> Decimal:
        return self.opening + self.entries + self.cost_adjustments - self.closing

    @property
    def negative(self) -> bool:
        return self.cmv < 0  # a surplus: an alert, never blocking (T8)


@dataclass(frozen=True, slots=True)
class Cycle:
    start: ClosingInfo
    end: ClosingInfo
    items: Mapping[uuid.UUID, ItemCycle] = field(default_factory=dict)

    @property
    def closed(self) -> bool:
        return self.start.complete and self.end.complete  # T7

    @property
    def total(self) -> Decimal:
        return sum((item.cmv for item in self.items.values()), _ZERO)

    @property
    def parts(self) -> Parts:
        return sum((item.parts for item in self.items.values()), Parts())

    def _sum(self, name: str) -> Decimal:
        return sum((getattr(item, name) for item in self.items.values()), _ZERO)

    @property
    def opening_value(self) -> Decimal:
        return self._sum("opening")

    @property
    def entries_value(self) -> Decimal:
        return self._sum("entries")

    @property
    def closing_value(self) -> Decimal:
        return self._sum("closing")

    @property
    def cost_adjustments_value(self) -> Decimal:
        return self._sum("cost_adjustments")


def _parts_of(movement_type: MovementType, value: Decimal, *, semi: bool) -> Parts:
    """One non-entry total as a part: `value` is the ledger value (signed), the part the R$ that left."""
    match movement_type:
        case MovementType.PRODUCTION_OUTPUT:
            return Parts(semi_produced=value)
        case MovementType.COUNT_SURPLUS:
            return Parts(surpluses=value)
        case MovementType.WASTE:
            return Parts(losses=-value)
        case MovementType.STOCK_ADJUSTMENT:
            return Parts(adjustments=-value)
        case MovementType.COUNT_CONSUMPTION if not semi:
            return Parts(raw_counted=-value)
        case MovementType.COUNT_CONSUMPTION | MovementType.LABEL_USE | MovementType.LABEL_RETURN:
            return Parts(semi_out=-value)
        case _:
            return Parts(others=-value)


def build_cycles(
    closings: Sequence[ClosingInfo],
    totals: Sequence[CycleLedgerTotal],
    kinds: Mapping[uuid.UUID, ItemKind],
    scope: Mapping[uuid.UUID, set[uuid.UUID]] | None = None,
) -> list[Cycle]:
    """Pure (no I/O): the cycles between consecutive closings. For each item, S at closing k is the
    sum of segments 0..k; entries are the purchase and initial balance lines of the segment; cost
    adjustments are a sum of their own (Stock-Count 42); the parts are the other lines, with the signs
    of count decision 85. A cycle is closed when both closings are complete. `totals` come from `get_cycle_ledger_totals(breaks=[closing.cut_at ...])`.
    With `scope` ({closing: items}), the cycle k holds only the items its end closing required
    (decision 181, L5); the opening of those items still comes from the ledger. Without it, every
    item (the old behavior, kept for the property tests)."""
    by_item: dict[uuid.UUID, dict[int, list[CycleLedgerTotal]]] = defaultdict(lambda: defaultdict(list))
    for row in totals:
        if 0 <= row.segment < len(closings):
            by_item[row.item_id][row.segment].append(row)
    cycles = []
    for k in range(1, len(closings)):
        items: dict[uuid.UUID, ItemCycle] = {}
        required = None if scope is None else scope.get(closings[k].execution_id, set())
        for item_id, segments in by_item.items():
            if required is not None and item_id not in required:
                continue
            opening = sum((row.value for s, rows in segments.items() if s < k for row in rows), _ZERO)
            lines = segments.get(k, [])
            entries = sum((row.value for row in lines if row.movement_type in _ENTRIES), _ZERO)
            adjusted = sum((row.value for row in lines if row.movement_type in _COST_ADJUSTMENTS), _ZERO)
            initial = sum((row.value for row in lines if row.movement_type is MovementType.INITIAL_BALANCE), _ZERO)
            movement = sum((row.value for row in lines), _ZERO)
            if not lines and opening == 0:
                continue
            semi = kinds.get(item_id) == ItemKind.SEMI_PREPARED
            parts = sum(
                (
                    _parts_of(row.movement_type, row.value, semi=semi)
                    for row in lines
                    if row.movement_type not in _NOT_PARTS
                ),
                Parts(),
            )
            items[item_id] = ItemCycle(item_id, opening, entries, opening + movement, parts, adjusted, initial)
        cycles.append(Cycle(closings[k - 1], closings[k], items))
    return cycles


def stock_at(
    totals: Iterable[CycleLedgerTotal], index: int, items: Collection[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    """Pure: the R$ in stock of each item at closing `index`, summed as the end of a cycle is."""
    stock = dict.fromkeys(items, _ZERO)
    for row in totals:
        if row.item_id in stock and 0 <= row.segment <= index:
            stock[row.item_id] += row.value
    return stock


# --- readers ---------------------------------------------------------------------------------


def _validate(query: CmvQuery) -> None:
    today = operational_day(datetime.now(UTC))
    if query.start > query.end or (query.end - query.start).days + 1 > CMV_PERIOD_MAX_DAYS or query.end > today:
        raise errors.cmv_period_invalid()


def _end(closing: ClosingInfo) -> CycleEndOut:
    return CycleEndOut(
        execution=CodeRefOut(id=closing.execution_id, code=closing.code),
        cut_at=closing.cut_at, day=operational_day(closing.cut_at),
    )  # fmt: skip


def _parts_out(parts: Parts) -> CyclePartsOut:
    return CyclePartsOut(
        raw_counted=parts.raw_counted, semi_produced=parts.semi_produced, semi_out=parts.semi_out,
        losses=parts.losses, surpluses=parts.surpluses, adjustments=parts.adjustments, others=parts.others,
    )  # fmt: skip


def _composition_out(parts: Parts, sales: Decimal | None, nested: Decimal) -> CycleCompositionOut:
    """What the sales expected leaves the unexplained part (decision 224), which may go below zero. `nested`:
    the semi used in another one goes from the production back to it (Stock-Count 72); the total is the same."""
    return CycleCompositionOut(
        unexplained=parts.unexplained + nested - (sales or _ZERO), sales=sales, production=parts.semi_out - nested,
        adjustments=parts.adjustments,
        losses=parts.losses, others=parts.others, surpluses=parts.surpluses,
    )  # fmt: skip


@dataclass(slots=True)
class CycleBook:
    closings: list[ClosingInfo]
    cycles: list[Cycle]
    kinds: dict[uuid.UUID, ItemKind]
    names: dict[uuid.UUID, tuple[str, str, str]]  # item: (name, unit, kind)
    scope: dict[uuid.UUID, set[uuid.UUID]] = field(default_factory=dict)  # closing: items it required
    # An item whose unit changed and the older ones are one item, under the newest id (Stock-Count 44)
    lineage: ItemLineage = field(default_factory=ItemLineage)
    totals: Sequence[CycleLedgerTotal] = ()  # the ledger by segment, a changed unit joined


async def read_book(session: AsyncSession, ctx: SecurityContext, *, minimum: int = 2) -> CycleBook:
    """The closings of the company and, from `minimum` of them on, the ledger up to the last one."""
    rows = await repository.completed_closings(session, company_id=ctx.company_id)
    closings = [
        ClosingInfo(
            row.execution_id, format_code(row.code_number), row.cut, row.complete, row.reversed_at, row.reversal_reason,
            row.last_sales_day,
        )
        for row in rows
    ]  # fmt: skip
    if len(closings) < minimum:
        return CycleBook(closings, [], {}, {})
    lineage = await get_item_lineage(session, ctx)
    required = await repository.closing_item_ids(
        session, company_id=ctx.company_id, closing_ids=[closing.execution_id for closing in closings]
    )
    scope = merge_scope(required, lineage)
    lines = await get_cycle_ledger_totals(session, ctx, breaks=[closing.cut_at for closing in closings])
    totals = merge_cycle_totals(lines, lineage)
    in_scope = set().union(*scope.values())  # an item no closing requires is in no cycle: not even read
    info = await get_stock_items(session, ctx, in_scope)
    kinds = {item_id: item.kind for item_id, item in info.items()}
    names = {item_id: (item.name, item.unit.value, item.kind.value) for item_id, item in info.items()}
    return CycleBook(closings, build_cycles(closings, totals, kinds, scope), kinds, names, scope, lineage, totals)


def _raw_family(built: CycleBook) -> set[uuid.UUID]:
    """The raw items some closing required, and the older items of their chains (Stock-Count 44)."""
    required = set().union(*built.scope.values())
    return {
        member
        for item_id in required
        if built.kinds.get(item_id) == ItemKind.RAW
        for member in (item_id, *built.lineage.older(item_id))
    }


def sales_value(built: CycleBook, cycle: Cycle, summary: SalesSummary) -> Decimal | None:
    """Sales decision 224: what the sales expected, in R$, of the raw items the final closing required. None
    with a gap. A semi sold directly already leaves as "Produção", so it stays out."""
    if summary.items is None:
        return None
    required = built.scope.get(cycle.end.execution_id, set())
    total = _ZERO.quantize(CENTS)
    for item_id, sold in summary.items.items():
        newest = built.lineage.newest(item_id)
        if newest in required and built.kinds.get(newest) == ItemKind.RAW:
            total += sold.value
    return total


def nested_of(book: CycleBook, cycle: Cycle, uses: Iterable[NestedSemiUse]) -> Decimal:
    """R$ of the semi-prepared items of the cycle used in other ones: they leave the stock twice, as
    themselves and inside the other one (Production 27 §6.4). `uses` by the cuts of the book."""
    segment = book.closings.index(cycle.end)
    return sum((use.value for use in uses if use.segment == segment and use.item_id in cycle.items), _ZERO)


def _reversal_revisions(
    cycle: Cycle, reversals: Iterable[DatedReversal], names: Mapping[uuid.UUID, tuple[str, str, str]], lineage: ItemLineage
) -> list[CycleRevisionOut]:
    """Count decision 148: a reversal of a line of the cycle that was dated after its closing."""
    return [
        CycleRevisionOut(
            kind="reversal", at=reversal.effective_at, reason=reversal.reason,
            item=RefOut(id=item_id, name=names[item_id][0]) if item_id in names else None,
            movement_type=reversal.movement_type.value, value=reversal.value,
        )  # fmt: skip
        for reversal in reversals
        for item_id in (lineage.newest(reversal.item_id),)
        if cycle.start.cut_at < reversal.original_effective_at <= cycle.end.cut_at
        and reversal.effective_at > cycle.end.cut_at
    ]


def _closing_revisions(cycle: Cycle) -> list[CycleRevisionOut]:
    """A closing that was reversed and came back whole by the late counts (Stock-Count 29 D5)."""
    return [
        CycleRevisionOut(
            kind="closing_reversed", at=closing.reversed_at, reason=closing.reversal_reason,
            item=None, movement_type=None, value=None,
        )  # fmt: skip
        for closing in (cycle.start, cycle.end)
        if closing.reversed_at is not None
    ]


async def _changed_revisions(
    session: AsyncSession,
    ctx: SecurityContext,
    built: CycleBook,
    cycle: Cycle,
    markers: Mapping[uuid.UUID, int],
) -> list[CycleRevisionOut]:
    """Q2A: per item, the CMV of the cycle with the ledger as the validation that measured the item at
    the closing saw it (the ledger marker of its round), against the CMV now. The movement of another
    item never marks the cycle. The date and the reason are those of the latest line the item got
    after the marker, inside the cycle. `markers` is by the newest id: the entry numbers are one sequence,
    so the marker of the item measured is the limit of its whole family (Stock-Count 44 §6.5)."""
    if not markers:
        return []
    until = {member: marker for item_id, marker in markers.items() for member in built.lineage.family(item_id)}
    lines_then = await get_cycle_ledger_totals(
        session, ctx, breaks=[closing.cut_at for closing in built.closings], item_ids=list(until), entries_until=until
    )
    then = merge_cycle_totals(lines_then, built.lineage)
    index = built.closings.index(cycle.end)
    before = build_cycles(built.closings, then, built.kinds, built.scope)[index - 1]
    changed = [
        item_id for item_id in markers
        if (cycle.items[item_id].cmv if item_id in cycle.items else _ZERO)
        != (before.items[item_id].cmv if item_id in before.items else _ZERO)
    ]  # fmt: skip
    if not changed:
        return []
    lines = await get_lines_since(
        session, ctx, {member: markers[item_id] for item_id in changed for member in built.lineage.family(item_id)}
    )
    revisions = []
    for item_id in changed:
        now = cycle.items[item_id].cmv if item_id in cycle.items else _ZERO
        old = before.items[item_id].cmv if item_id in before.items else _ZERO
        inside = [
            line for member in built.lineage.family(item_id) for line in lines.get(member, [])
            if cycle.start.cut_at < line.effective_at <= cycle.end.cut_at
            and line.movement_type is not MovementType.UNIT_CHANGE
        ]  # fmt: skip
        latest = max(inside, key=lambda line: line.entry_number, default=None)
        revisions.append(
            CycleRevisionOut(
                kind="changed_since_validation", at=latest.created_at if latest else cycle.end.cut_at,
                reason=latest.reason if latest else None,
                item=RefOut(id=item_id, name=built.names[item_id][0]) if item_id in built.names else None,
                movement_type=latest.movement_type.value if latest else None, value=now - old,
            )  # fmt: skip
        )
    return revisions


async def _cycle_outs(
    session: AsyncSession, ctx: SecurityContext, built: CycleBook, cycles: Sequence[Cycle]
) -> tuple[list[CycleOut], list[CycleSales]]:
    """The closed cycles as the screens and the count report show them, oldest first, and the sales of each
    one (none while the comparison is off)."""
    if not cycles:
        return [], []
    first, last = min(c.start.cut_at for c in cycles), max(c.end.cut_at for c in cycles)
    reversals = await get_dated_reversals(session, ctx, original_after=first, original_until=last)
    measured = await repository.closing_markers(
        session, company_id=ctx.company_id, closing_ids={c.end.execution_id for c in cycles}
    )
    closing_markers = {
        closing_id: {built.lineage.newest(item_id): marker for item_id, marker in markers.items()}
        for closing_id, markers in measured.items()
    }
    partials = await repository.partial_counts_between(session, company_id=ctx.company_id, after=first, until=last)
    uses = await get_nested_semi_use(session, ctx, breaks=[closing.cut_at for closing in built.closings])
    summaries: dict[uuid.UUID, SalesSummary] = {}
    if SALES_COMPARISON_ENABLED:  # one reading of the sales for every cycle (decision 226)
        windows = {cycle.end.execution_id: window for cycle in cycles if (window := cycle_window(cycle)) is not None}
        summaries = await get_sales_summaries(session, ctx, windows, item_ids=_raw_family(built))
    outs, results = [], []
    for cycle in cycles:
        revisions = [
            *_reversal_revisions(cycle, reversals, built.names, built.lineage),
            *_closing_revisions(cycle),
            *await _changed_revisions(session, ctx, built, cycle, closing_markers.get(cycle.end.execution_id, {})),
        ]
        revisions.sort(key=lambda revision: revision.at)
        summary = summaries.get(cycle.end.execution_id)
        sales = cycle_sales(cycle, summary) if SALES_COMPARISON_ENABLED else None
        if sales is not None:
            results.append(sales)
        # The adjustments enter the stock of the cycle: percent and rings close with the closing (Stock-Count 42 D2)
        stock_value = cycle.opening_value + cycle.entries_value + cycle.cost_adjustments_value
        outs.append(
            CycleOut(
                start=_end(cycle.start), end=_end(cycle.end), total=cycle.total, parts=_parts_out(cycle.parts),
                opening_value=cycle.opening_value, entries_value=cycle.entries_value, closing_value=cycle.closing_value,
                cost_adjustments_value=cycle.cost_adjustments_value, stock_value=stock_value,
                stock_cmv_percent=stock_cmv_percent(cycle.total, stock_value),
                composition=_composition_out(
                    cycle.parts, sales_value(built, cycle, summary) if summary else None, nested_of(built, cycle, uses)
                ),
                partial_counts=sum(1 for cut in partials if cycle.start.cut_at < cut <= cycle.end.cut_at),
                revisions=revisions,
                revenue=sales.revenue if sales else None,
                cmv_percent=sales.cmv_percent if sales else None,
                sales=sales.out if sales else None,
            )  # fmt: skip
        )
    return outs, results


async def get_cmv(session: AsyncSession, ctx: SecurityContext, query: CmvQuery) -> CmvCyclesOut:
    """The closed cycles whole inside the period (D2), and the incomplete ones as a count of what
    is missing (D4)."""
    _validate(query)
    built = await read_book(session, ctx)
    inside = [
        cycle for cycle in built.cycles
        if operational_day(cycle.start.cut_at) >= query.start and operational_day(cycle.end.cut_at) <= query.end
    ]  # fmt: skip
    closed = [cycle for cycle in inside if cycle.closed]
    cycles, sales = await _cycle_outs(session, ctx, built, closed)
    open_ones = [cycle for cycle in inside if not cycle.closed]
    unmeasured = await repository.unmeasured_items(
        session, company_id=ctx.company_id,
        closing_ids={closing.execution_id for cycle in open_ones for closing in (cycle.start, cycle.end)},
    )  # fmt: skip
    missing = merge_scope(unmeasured, built.lineage)
    incomplete = [
        IncompleteCycleOut(
            start=_end(cycle.start), end=_end(cycle.end),
            missing_items=len(missing.get(cycle.start.execution_id, set()) | missing.get(cycle.end.execution_id, set())),
        )
        for cycle in open_ones
    ]
    return CmvCyclesOut(
        start=query.start, end=query.end, total=sum((cycle.total for cycle in closed), _ZERO) if closed else None,
        cycles=cycles, incomplete=incomplete, sales=period_sales(sales),
    )  # fmt: skip


def _find(built: CycleBook, execution_id: uuid.UUID) -> Cycle | None:
    return next((cycle for cycle in built.cycles if cycle.end.execution_id == execution_id), None)


async def get_cycle(session: AsyncSession, ctx: SecurityContext, execution_id: uuid.UUID) -> CycleDetailOut:
    """The cycle that ends at the closing asked, item by item (§6.5)."""
    built = await read_book(session, ctx)
    cycle = _find(built, execution_id)
    if cycle is None:
        raise errors.cycle_not_found()
    if not cycle.closed:
        raise errors.cycle_not_closed()
    [out], _ = await _cycle_outs(session, ctx, built, [cycle])
    items = sorted(
        (
            CycleItemOut(
                item_id=item.item_id, name=built.names[item.item_id][0], unit=built.names[item.item_id][1],
                kind=built.names[item.item_id][2], opening_value=item.opening, entries_value=item.entries,
                cost_adjustments_value=item.cost_adjustments, closing_value=item.closing, cmv=item.cmv,
                parts=_parts_out(item.parts), negative=item.negative,
            )  # fmt: skip
            for item in cycle.items.values()
            if item.item_id in built.names
            and any((item.opening, item.closing, item.entries, item.cost_adjustments, item.parts != Parts()))
        ),
        key=lambda item: item.name.lower(),
    )
    return CycleDetailOut(**out.model_dump(), items=items)


@dataclass(frozen=True, slots=True)
class ReportCycle:
    """The cycle a count report shows (§6.7): `cycle` only when `status` is "closed"."""

    status: str
    cycle: CycleOut | None


async def cycle_for_report(
    session: AsyncSession, ctx: SecurityContext, *, kind: str, execution_id: uuid.UUID, closing_id: uuid.UUID | None
) -> ReportCycle:
    """A closing: the cycle that ends in it; a late count: the cycle that ends in its closing; a
    regular count: none."""
    target = execution_id if kind == "closing" else closing_id if kind == "late" else None
    if target is None:
        return ReportCycle("not_a_closing", None)
    built = await read_book(session, ctx)
    cycle = _find(built, target)
    if cycle is None:
        return ReportCycle("first_closing", None)
    if not cycle.closed:
        return ReportCycle("incomplete", None)
    [out], _ = await _cycle_outs(session, ctx, built, [cycle])
    return ReportCycle("closed", out)
