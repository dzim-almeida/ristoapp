"""The CMV by cycle as properties of `build_cycles`, the pure core (Stock-Count 30 §10, cases 01 to 08).

`hypothesis` was not installed when this was written (the `uv add --dev hypothesis` of the spec was
refused by the session), so each property runs over `EXAMPLES` examples drawn from a seeded
`random.Random`: same generation as the spec (1 to 4 items, 2 to 6 closings, every type of line,
values with two places, a sign that fits the type). Swapping the loop for `@given` is mechanical.
"""

import random
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.inventory.public import CycleLedgerTotal, ItemKind, MovementType
from src.modules.stock_count.services.cmv import ClosingInfo, Cycle, build_cycles

EXAMPLES = 200
_ENTRY_TYPES = [MovementType.PURCHASE, MovementType.INITIAL_BALANCE]
_OUT_TYPES = [
    MovementType.COUNT_CONSUMPTION, MovementType.WASTE, MovementType.LABEL_USE, MovementType.PRODUCTION_USE,
    MovementType.SALE_CONSUMPTION, MovementType.STOCK_ADJUSTMENT,
]  # fmt: skip
_IN_TYPES = [MovementType.COUNT_SURPLUS, MovementType.PRODUCTION_OUTPUT, MovementType.LABEL_RETURN]
START = datetime(2026, 1, 1, tzinfo=UTC)


def _money(rng: random.Random, low: int = 1, high: int = 100_000) -> Decimal:
    return Decimal(rng.randint(low, high)) / 100


def _value(rng: random.Random, movement_type: MovementType) -> Decimal:
    if movement_type in _ENTRY_TYPES or movement_type in _IN_TYPES:
        return _money(rng)
    return -_money(rng)


def _closings(rng: random.Random, count: int, complete: list[bool] | None = None) -> list[ClosingInfo]:
    return [
        ClosingInfo(uuid.uuid4(), f"CT-{k:04d}", START + timedelta(days=7 * k), complete[k] if complete else True, None, None)
        for k in range(count)
    ]


def _scene(rng: random.Random) -> tuple[list[ClosingInfo], list[uuid.UUID], dict[uuid.UUID, ItemKind], list[CycleLedgerTotal]]:
    items = [uuid.uuid4() for _ in range(rng.randint(1, 4))]
    closings = _closings(rng, rng.randint(2, 6))
    kinds = {item: rng.choice([ItemKind.RAW, ItemKind.SEMI_PREPARED]) for item in items}
    totals = [
        CycleLedgerTotal(segment=segment, item_id=item, movement_type=kind, value=_value(rng, kind))
        for item in items
        for segment in range(len(closings))
        for kind in rng.sample([*_ENTRY_TYPES, *_OUT_TYPES, *_IN_TYPES], rng.randint(0, 5))
    ]
    return closings, items, kinds, totals


def _of(cycle: Cycle, item: uuid.UUID, field: str) -> Decimal:
    found = cycle.items.get(item)
    return getattr(found, field) if found else Decimal(0)


def _each(seed: int):
    for n in range(EXAMPLES):
        yield random.Random(seed * 1000 + n)


def test_identity_in_every_cycle_and_item():
    """Case 01 (T1)."""
    for rng in _each(1):
        closings, _, kinds, totals = _scene(rng)
        for cycle in build_cycles(closings, totals, kinds):
            for item in cycle.items.values():
                assert item.opening + item.entries - item.closing == item.cmv == item.parts.total
            assert cycle.total == cycle.parts.total == sum((item.cmv for item in cycle.items.values()), Decimal(0))


def test_additivity_without_the_middle_closing():
    """Case 02 (T2): the single cycle is the sum of the two."""
    for rng in _each(2):
        closings, items, kinds, totals = _scene(rng)
        if len(closings) < 3:
            continue
        middle = rng.randint(1, len(closings) - 2)
        remap = lambda segment: segment if segment <= middle else segment - 1 if segment > middle + 1 else middle  # noqa: E731
        merged = [CycleLedgerTotal(remap(row.segment), row.item_id, row.movement_type, row.value) for row in totals]
        whole = build_cycles(closings, totals, kinds)
        without = build_cycles([c for k, c in enumerate(closings) if k != middle], merged, kinds)
        before, after, single = whole[middle - 1], whole[middle], without[middle - 1]
        for item in items:
            assert _of(single, item, "cmv") == _of(before, item, "cmv") + _of(after, item, "cmv")
            assert _of(single, item, "opening") == _of(before, item, "opening")
            assert _of(single, item, "closing") == _of(after, item, "closing")


def test_a_period_is_the_sum_of_its_cycles():
    """Case 03 (T3): S0 + C - S1 over the span equals the sum of the cycles inside it."""
    for rng in _each(3):
        closings, items, kinds, totals = _scene(rng)
        cycles = build_cycles(closings, totals, kinds)
        first = rng.randint(0, len(cycles) - 1)
        last = rng.randint(first, len(cycles) - 1)
        inside = cycles[first : last + 1]
        for item in items:
            span = _of(inside[0], item, "opening") + sum((_of(c, item, "entries") for c in inside), Decimal(0)) - _of(inside[-1], item, "closing")
            assert span == sum((_of(c, item, "cmv") for c in inside), Decimal(0))


def test_purchases_and_initial_balances_never_change_the_cmv():
    """Case 04 (T4)."""
    for rng in _each(4):
        closings, items, kinds, totals = _scene(rng)
        base = build_cycles(closings, totals, kinds)
        item, segment = rng.choice(items), rng.randint(1, len(closings) - 1)
        extra = CycleLedgerTotal(segment, item, rng.choice(_ENTRY_TYPES), _money(rng))
        more = build_cycles(closings, [*totals, extra], kinds)
        for k, (old, new) in enumerate(zip(base, more, strict=True), start=1):
            for other in items:
                assert _of(new, other, "cmv") == _of(old, other, "cmv")
            assert _of(new, item, "entries") == _of(old, item, "entries") + (extra.value if k == segment else 0)
            assert _of(new, item, "closing") == _of(old, item, "closing") + (extra.value if k >= segment else 0)


def test_the_lines_of_an_item_never_move_another():
    """Case 05 (T6)."""
    for rng in _each(5):
        closings, items, kinds, totals = _scene(rng)
        if len(items) < 2:
            continue
        a, b = items[0], items[1]
        changed = [
            CycleLedgerTotal(row.segment, row.item_id, row.movement_type, row.value + _money(rng)) if row.item_id == a else row
            for row in totals
        ]
        old, new = build_cycles(closings, totals, kinds), build_cycles(closings, changed, kinds)
        for before, after in zip(old, new, strict=True):
            assert before.items.get(b) == after.items.get(b)


def test_an_incomplete_closing_keeps_its_neighbours_open():
    """Case 06 (T7)."""
    for rng in _each(6):
        closings, _, kinds, totals = _scene(rng)
        flags = [True] * len(closings)
        broken = rng.randint(0, len(closings) - 1)
        flags[broken] = False
        cycles = build_cycles(_closings_with(closings, flags), totals, kinds)
        for k, cycle in enumerate(cycles, start=1):
            assert cycle.closed is (broken not in (k - 1, k))


def _closings_with(closings: list[ClosingInfo], flags: list[bool]) -> list[ClosingInfo]:
    return [
        ClosingInfo(c.execution_id, c.code, c.cut_at, flag, c.reversed_at, c.reversal_reason)
        for c, flag in zip(closings, flags, strict=True)
    ]


def test_a_negative_cmv_is_accepted_and_flagged():
    """Case 07 (T8): a surplus bigger than what left."""
    for rng in _each(7):
        closings, items, kinds, totals = _scene(rng)
        item, segment = rng.choice(items), rng.randint(1, len(closings) - 1)
        surplus = CycleLedgerTotal(segment, item, MovementType.COUNT_SURPLUS, Decimal("2000000.00"))
        cycle = build_cycles(closings, [*totals, surplus], kinds)[segment - 1]
        assert cycle.items[item].cmv < 0 and cycle.items[item].negative is True


def test_the_order_of_the_totals_changes_nothing():
    """Case 08."""
    for rng in _each(8):
        closings, _, kinds, totals = _scene(rng)
        shuffled = list(totals)
        rng.shuffle(shuffled)
        assert build_cycles(closings, shuffled, kinds) == build_cycles(closings, totals, kinds)


@pytest.mark.parametrize("count", [0, 1])
def test_fewer_than_two_closings_make_no_cycle(count):
    assert build_cycles(_closings(random.Random(0), count), [], {}) == []
