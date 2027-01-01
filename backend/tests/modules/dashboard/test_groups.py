"""The account of each item and of each group (Dashboard 02 §10, cases 01 to 09). Pure."""

import uuid
from decimal import Decimal as D

import pytest

from src.modules.dashboard.services.groups import build_groups, groups_of, item_flows, newest_records
from src.modules.inventory.public import ItemGroupRef
from src.modules.stock_count.public import RecordedGroup
from tests.modules.dashboard.readings import cycle_of, group, item

MEAT, SALT, SAUCE = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def closes(flow) -> bool:
    """The first equality of FlowOut, over the numbers shown."""
    entered = flow.opening_value + flow.purchases_value + flow.initial_balance_value + flow.cost_adjustments_value
    return entered + flow.outside_change_value - flow.closing_value == flow.cmv


def test_two_consecutive_cycles():
    """Case 01: the opening of the first, the closing of the second."""
    flows = item_flows([
        cycle_of(item(MEAT, 100, 80, purchases=50)), cycle_of(item(MEAT, 80, 60, purchases=30, initial_balance=5, cost_adjustments=-1)),
    ])  # fmt: skip

    flow = flows[MEAT]
    assert (flow.opening, flow.purchases, flow.closing, flow.outside_change) == (100, 80, 60, 0)
    assert flow.cmv == 124 == (100 + 50 - 80) + (80 + 30 + 5 - 1 - 60)


def test_a_cycle_left_out_in_the_middle():
    """Case 02."""
    flow = item_flows([cycle_of(item(MEAT, 100, 80)), cycle_of(item(MEAT, 130, 60))])[MEAT]

    assert (flow.opening, flow.closing, flow.outside_change, flow.cmv) == (100, 60, 50, 20 + 70)


def test_an_item_that_is_in_only_one_of_the_cycles():
    """Case 03: the stock it came with, or went away with, is in no cycle."""
    flows = item_flows([cycle_of(item(MEAT, 100, 80)), cycle_of(item(SALT, 40, 10, purchases=5))])

    assert (flows[SALT].opening, flows[SALT].outside_change, flows[SALT].closing, flows[SALT].cmv) == (0, 40, 10, 35)
    assert (flows[MEAT].opening, flows[MEAT].outside_change, flows[MEAT].closing, flows[MEAT].cmv) == (100, -80, 0, 20)


def test_the_group_of_the_newest_count():
    """Case 04: one group in the whole period; an item only the older one required keeps its own."""
    old, new = RecordedGroup(uuid.uuid4(), "Secos"), RecordedGroup(uuid.uuid4(), "Carnes")
    first, second = uuid.uuid4(), uuid.uuid4()

    records = newest_records({first: {MEAT: old, SALT: old}, second: {MEAT: new}}, [first, second])

    assert records == {MEAT: new, SALT: old}


def ref(name: str, *, system: bool = False, position: int | None = 3) -> ItemGroupRef:
    return ItemGroupRef(uuid.uuid4(), name, None if system else position, True, system)


def test_the_name_of_now_and_a_deleted_group():
    """Cases 06 and 07, and a count from before the groups."""
    preparations, dry = ref("Preparos", system=True), ref("Secos")
    gone = RecordedGroup(uuid.uuid4(), "Importados")

    found = groups_of(
        {SAUCE: RecordedGroup(preparations.id, "Produção"), SALT: None, MEAT: gone}, {SALT: dry}, {preparations.id: preparations}
    )

    assert {(out.name, out.kind, out.color_position) for out in found.values()} == {
        ("Preparos", "preparations", None), ("Secos", "regular", 3), ("Importados", "removed", None),
    }  # fmt: skip


def test_the_preparations():
    """Case 05: with a loss and a surplus inside, the row still closes; and it is the last one."""
    meats, preparations = group("Carnes"), group("Preparos", "preparations")
    cycles = [cycle_of(item(MEAT, 10, 5), item(SAUCE, 1200, 1100, semi=True, produced=5800, losses=70, cost_adjustments=3))]

    out = build_groups(item_flows(cycles), {MEAT: meats, SAUCE: preparations}, [])

    first, last = out.rows
    assert (first.group.name, first.produced_value, first.left_value) == ("Carnes", None, None)
    assert (last.group.kind, last.produced_value, last.left_value, last.cmv) == ("preparations", 5800, 5903, 103)
    left = last.opening_value + last.initial_balance_value + last.produced_value + last.cost_adjustments_value + last.outside_change_value
    assert left - last.left_value == last.closing_value
    assert closes(last) and closes(first) and closes(out.total)


@pytest.mark.parametrize(("regular", "shown", "others"), [(5, 6, None), (6, 6, (1, 1)), (10, 6, (5, 15))])
def test_the_groups_of_the_block(regular, shown, others):
    """Case 08: with 6, 7 and 11 groups. Every one is answered."""
    cmv = {uuid.uuid4(): n for n in range(1, regular + 1)}
    group_of = {item_id: group(f"G{n}") for item_id, n in cmv.items()} | {SAUCE: group("Preparos", "preparations")}
    cycle = cycle_of(*(item(item_id, n, 0) for item_id, n in cmv.items()), item(SAUCE, 500, 0, semi=True))

    out = build_groups(item_flows([cycle]), group_of, [])

    assert [row.cmv for row in out.rows] == [*range(regular, 0, -1), 500]
    assert sum(row.in_block for row in out.rows) == shown and out.rows[-1].in_block
    assert ((out.others.groups, out.others.cmv) if out.others else None) == others
    assert sum(row.cmv for row in out.rows if row.in_block) + (out.others.cmv if out.others else 0) == out.total.cmv


@pytest.mark.parametrize("closing_value", [100, 130])
def test_no_percent_over_nothing(closing_value):
    """Case 09."""
    out = build_groups(item_flows([cycle_of(item(MEAT, 100, closing_value))]), {MEAT: group("Carnes")}, [])

    assert out.rows[0].cmv == 100 - closing_value
    assert (out.rows[0].cmv_percent, out.total.cmv_percent) == (None, None)


def test_the_share_of_each_group():
    out = build_groups(
        item_flows([cycle_of(item(MEAT, 2, 0), item(SALT, D("1"), 0))]), {MEAT: group("Carnes"), SALT: group("Secos")}, []
    )

    assert [str(row.cmv_percent) for row in out.rows] == ["66.7", "33.3"]
