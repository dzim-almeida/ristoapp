"""The CMV by cycle as properties of `build_cycles`, the pure core (Stock-Count 30 §10, cases 01 to 08).

Each property runs under `hypothesis` (`PROPERTY`: 200 examples, derandomized, so the suite stays
deterministic). The generation is the one of the spec: 1 to 4 items, 2 to 6 closings, every type of
line, values with two places, a sign that fits the type.
"""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src.modules.inventory.public import CycleLedgerTotal, ItemKind, MovementType
from src.modules.stock_count.services.cmv import ClosingInfo, Cycle, build_cycles

PROPERTY = settings(max_examples=200, derandomize=True, deadline=None)
_ENTRY_TYPES = [MovementType.PURCHASE, MovementType.INITIAL_BALANCE]
_OUT_TYPES = [
    MovementType.COUNT_CONSUMPTION, MovementType.WASTE, MovementType.LABEL_USE, MovementType.PRODUCTION_USE,
    MovementType.SALE_CONSUMPTION, MovementType.STOCK_ADJUSTMENT,
]  # fmt: skip
_IN_TYPES = [MovementType.COUNT_SURPLUS, MovementType.PRODUCTION_OUTPUT, MovementType.LABEL_RETURN]
START = datetime(2026, 1, 1, tzinfo=UTC)

money = st.integers(1, 100_000).map(lambda cents: Decimal(cents) / 100)


def _closings(count: int, complete: list[bool] | None = None) -> list[ClosingInfo]:
    return [
        ClosingInfo(uuid.uuid4(), f"CT-{k:04d}", START + timedelta(days=7 * k), complete[k] if complete else True, None, None)
        for k in range(count)
    ]


@st.composite
def scenes(draw, min_items: int = 1, min_closings: int = 2):
    """(closings, items, kinds, totals): one line per (item, segment, type) at most."""
    items = draw(st.lists(st.uuids(), min_size=min_items, max_size=4, unique=True))
    closings = _closings(draw(st.integers(min_closings, 6)))
    kinds = {item: draw(st.sampled_from([ItemKind.RAW, ItemKind.SEMI_PREPARED])) for item in items}
    totals = []
    for item in items:
        for segment in range(len(closings)):
            types = draw(st.lists(st.sampled_from([*_ENTRY_TYPES, *_OUT_TYPES, *_IN_TYPES]), unique=True, max_size=5))
            for kind in types:
                value = draw(money)
                totals.append(CycleLedgerTotal(segment=segment, item_id=item, movement_type=kind, value=value if kind not in _OUT_TYPES else -value))
    return closings, items, kinds, totals


def _of(cycle: Cycle, item: uuid.UUID, field: str) -> Decimal:
    found = cycle.items.get(item)
    return getattr(found, field) if found else Decimal(0)


@PROPERTY
@given(scene=scenes())
def test_identity_in_every_cycle_and_item(scene):
    """Case 01 (T1)."""
    closings, _, kinds, totals = scene
    for cycle in build_cycles(closings, totals, kinds):
        for item in cycle.items.values():
            assert item.opening + item.entries - item.closing == item.cmv == item.parts.total
        assert cycle.total == cycle.parts.total == sum((item.cmv for item in cycle.items.values()), Decimal(0))


@PROPERTY
@given(scene=scenes(min_closings=3), data=st.data())
def test_additivity_without_the_middle_closing(scene, data):
    """Case 02 (T2): the single cycle is the sum of the two."""
    closings, items, kinds, totals = scene
    middle = data.draw(st.integers(1, len(closings) - 2))
    remap = lambda segment: segment if segment <= middle else segment - 1 if segment > middle + 1 else middle  # noqa: E731
    merged = [CycleLedgerTotal(remap(row.segment), row.item_id, row.movement_type, row.value) for row in totals]
    whole = build_cycles(closings, totals, kinds)
    without = build_cycles([c for k, c in enumerate(closings) if k != middle], merged, kinds)
    before, after, single = whole[middle - 1], whole[middle], without[middle - 1]
    for item in items:
        assert _of(single, item, "cmv") == _of(before, item, "cmv") + _of(after, item, "cmv")
        assert _of(single, item, "opening") == _of(before, item, "opening")
        assert _of(single, item, "closing") == _of(after, item, "closing")


@PROPERTY
@given(scene=scenes(), data=st.data())
def test_a_period_is_the_sum_of_its_cycles(scene, data):
    """Case 03 (T3): S0 + C - S1 over the span equals the sum of the cycles inside it."""
    closings, items, kinds, totals = scene
    cycles = build_cycles(closings, totals, kinds)
    first = data.draw(st.integers(0, len(cycles) - 1))
    last = data.draw(st.integers(first, len(cycles) - 1))
    inside = cycles[first : last + 1]
    for item in items:
        span = _of(inside[0], item, "opening") + sum((_of(c, item, "entries") for c in inside), Decimal(0)) - _of(inside[-1], item, "closing")
        assert span == sum((_of(c, item, "cmv") for c in inside), Decimal(0))


@PROPERTY
@given(scene=scenes(), data=st.data())
def test_purchases_and_initial_balances_never_change_the_cmv(scene, data):
    """Case 04 (T4)."""
    closings, items, kinds, totals = scene
    base = build_cycles(closings, totals, kinds)
    item = data.draw(st.sampled_from(items))
    segment = data.draw(st.integers(1, len(closings) - 1))
    extra = CycleLedgerTotal(segment, item, data.draw(st.sampled_from(_ENTRY_TYPES)), data.draw(money))
    more = build_cycles(closings, [*totals, extra], kinds)
    for k, (old, new) in enumerate(zip(base, more, strict=True), start=1):
        for other in items:
            assert _of(new, other, "cmv") == _of(old, other, "cmv")
        assert _of(new, item, "entries") == _of(old, item, "entries") + (extra.value if k == segment else 0)
        assert _of(new, item, "closing") == _of(old, item, "closing") + (extra.value if k >= segment else 0)


@PROPERTY
@given(scene=scenes(min_items=2), bump=money)
def test_the_lines_of_an_item_never_move_another(scene, bump):
    """Case 05 (T6)."""
    closings, items, kinds, totals = scene
    a, b = items[0], items[1]
    changed = [
        CycleLedgerTotal(row.segment, row.item_id, row.movement_type, row.value + bump) if row.item_id == a else row
        for row in totals
    ]
    old, new = build_cycles(closings, totals, kinds), build_cycles(closings, changed, kinds)
    for before, after in zip(old, new, strict=True):
        assert before.items.get(b) == after.items.get(b)


@PROPERTY
@given(scene=scenes(), data=st.data())
def test_an_incomplete_closing_keeps_its_neighbours_open(scene, data):
    """Case 06 (T7)."""
    closings, _, kinds, totals = scene
    flags = [True] * len(closings)
    broken = data.draw(st.integers(0, len(closings) - 1))
    flags[broken] = False
    cycles = build_cycles(_closings_with(closings, flags), totals, kinds)
    for k, cycle in enumerate(cycles, start=1):
        assert cycle.closed is (broken not in (k - 1, k))


def _closings_with(closings: list[ClosingInfo], flags: list[bool]) -> list[ClosingInfo]:
    return [
        ClosingInfo(c.execution_id, c.code, c.cut_at, flag, c.reversed_at, c.reversal_reason)
        for c, flag in zip(closings, flags, strict=True)
    ]


@PROPERTY
@given(scene=scenes(), data=st.data())
def test_a_negative_cmv_is_accepted_and_flagged(scene, data):
    """Case 07 (T8): a surplus bigger than what left."""
    closings, items, kinds, totals = scene
    item = data.draw(st.sampled_from(items))
    segment = data.draw(st.integers(1, len(closings) - 1))
    surplus = CycleLedgerTotal(segment, item, MovementType.COUNT_SURPLUS, Decimal("2000000.00"))
    cycle = build_cycles(closings, [*totals, surplus], kinds)[segment - 1]
    assert cycle.items[item].cmv < 0 and cycle.items[item].negative is True


@PROPERTY
@given(scene=scenes(), data=st.data())
def test_the_order_of_the_totals_changes_nothing(scene, data):
    """Case 08."""
    closings, _, kinds, totals = scene
    shuffled = data.draw(st.permutations(totals))
    assert build_cycles(closings, shuffled, kinds) == build_cycles(closings, totals, kinds)


@PROPERTY
@given(scene=scenes())
def test_the_composition_adds_up_to_the_cmv(scene):
    """Spec 33 · case 07: the parts the report card shows close on the total."""
    closings, _, kinds, totals = scene
    for cycle in build_cycles(closings, totals, kinds):
        parts = cycle.parts
        shown = parts.unexplained + parts.semi_out + parts.adjustments + parts.losses + parts.others - parts.surpluses
        assert shown == cycle.total


@pytest.mark.parametrize("count", [0, 1])
def test_fewer_than_two_closings_make_no_cycle(count):
    assert build_cycles(_closings(count), [], {}) == []


@PROPERTY
@given(scene=scenes(), data=st.data())
def test_a_scope_keeps_only_the_items_its_closing_required(scene, data):
    """Stock-Count 36 · case 25 (decision 181, L5)."""
    closings, items, kinds, totals = scene
    everything = {closing.execution_id: set(items) for closing in closings}
    plain = build_cycles(closings, totals, kinds)
    assert build_cycles(closings, totals, kinds, everything) == plain  # a full scope is no scope

    smaller = {
        closing.execution_id: set(data.draw(st.lists(st.sampled_from(items), unique=True, max_size=len(items))))
        for closing in closings
    }
    scoped = build_cycles(closings, totals, kinds, smaller)
    for cycle, whole in zip(scoped, plain, strict=True):
        wanted = smaller[cycle.end.execution_id]
        assert set(cycle.items) <= wanted
        assert cycle.total == sum((item.cmv for item_id, item in whole.items.items() if item_id in wanted), Decimal(0))
        for item_id, item in cycle.items.items():
            assert item == whole.items[item_id]  # the opening still comes from the ledger
