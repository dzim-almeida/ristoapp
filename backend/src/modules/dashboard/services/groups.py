"""The items and the groups of a period (Dashboard 02 §6.2 and §6.3). Pure: `cmv.py` reads the cycles.

`Flow` is the account of an item, of a group or of the period. Between two chosen cycles that are not
consecutive, or before an item starts to count in the CMV, the stock changes in no cycle: it is `outside_change`,
and without it the opening stock plus the purchases less the closing stock would not be the CMV shown.
"""

import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, fields
from decimal import Decimal
from itertools import pairwise

from src.modules.dashboard.schemas.cmv import FlowOut, GroupRefOut, GroupRowOut, GroupsOut, OtherGroupsOut, OutsideGroupOut
from src.modules.dashboard.services.numbers import ZERO, money, percent, total
from src.modules.inventory.public import ItemGroupRef
from src.modules.stock_count.public import CycleReading, RecordedGroup

BLOCK_GROUPS = 6  # up to it the Painel shows every group; above, the largest ones and the preparations
_LARGEST_GROUPS = 5


@dataclass(frozen=True, slots=True)
class Flow:
    opening: Decimal = ZERO
    purchases: Decimal = ZERO
    initial_balance: Decimal = ZERO
    cost_adjustments: Decimal = ZERO
    outside_change: Decimal = ZERO
    produced: Decimal = ZERO  # out of `cmv`: the preparations entered the stock by it
    closing: Decimal = ZERO

    @property
    def cmv(self) -> Decimal:
        entered = self.opening + self.purchases + self.initial_balance + self.cost_adjustments
        return entered + self.outside_change - self.closing

    @property
    def left(self) -> Decimal:
        """Of a preparation: everything that left, the losses too."""
        return self.cmv + self.produced

    def __add__(self, other: "Flow") -> "Flow":
        return Flow(*(getattr(self, part.name) + getattr(other, part.name) for part in fields(Flow)))


def item_flows(cycles: Sequence[CycleReading]) -> dict[uuid.UUID, Flow]:
    """The account of each item over the chosen cycles, oldest first. An item with nothing in it is absent."""
    flows: dict[uuid.UUID, Flow] = {}

    def add(item_id: uuid.UUID, flow: Flow) -> None:
        flows[item_id] = flows.get(item_id, Flow()) + flow

    for cycle in cycles:
        for item in cycle.items:
            add(
                item.item_id,
                Flow(
                    opening=item.opening if cycle is cycles[0] else ZERO, purchases=item.purchases,
                    initial_balance=item.initial_balance, cost_adjustments=item.cost_adjustments, produced=item.produced,
                    closing=item.closing if cycle is cycles[-1] else ZERO,
                ),
            )  # fmt: skip
    for before, after in pairwise(cycles):
        for item in before.items:
            add(item.item_id, Flow(outside_change=-item.closing))
        for item in after.items:
            add(item.item_id, Flow(outside_change=item.opening))
    return {item_id: flow for item_id, flow in flows.items() if flow != Flow()}


# --- the group of each item -----------------------------------------------------------------------


def group_out(ref: ItemGroupRef) -> GroupRefOut:
    if ref.is_system:
        return GroupRefOut(id=ref.id, name=ref.name, kind="preparations", color_position=None)
    return GroupRefOut(id=ref.id, name=ref.name, kind="regular", color_position=ref.color_position)


def newest_records(
    recorded: Mapping[uuid.UUID, Mapping[uuid.UUID, RecordedGroup | None]], counts: Iterable[uuid.UUID]
) -> dict[uuid.UUID, RecordedGroup | None]:
    """The group each item had in the newest count that required it; `counts` oldest first."""
    found: dict[uuid.UUID, RecordedGroup | None] = {}
    for count in counts:
        found |= recorded.get(count, {})
    return found


def groups_of(
    records: Mapping[uuid.UUID, RecordedGroup | None],
    current: Mapping[uuid.UUID, ItemGroupRef],
    refs: Mapping[uuid.UUID, ItemGroupRef],
) -> dict[uuid.UUID, GroupRefOut]:
    """One group per item: the recorded one, with the name and the color of now (`refs`); the recorded name when
    it was deleted; the current one of the item for a count from before the groups."""
    found = {}
    for item_id, record in records.items():
        if record is None:
            found[item_id] = group_out(current[item_id])
        elif record.id in refs:
            found[item_id] = group_out(refs[record.id])
        else:
            found[item_id] = GroupRefOut(id=record.id, name=record.name, kind="removed", color_position=None)
    return found


# --- the rows -------------------------------------------------------------------------------------


def flow_out(flow: Flow, whole: Decimal, *, preparations: bool = False) -> FlowOut:
    """`whole`: the CMV of the period."""
    return FlowOut(
        opening_value=money(flow.opening), purchases_value=money(flow.purchases),
        initial_balance_value=money(flow.initial_balance), cost_adjustments_value=money(flow.cost_adjustments),
        outside_change_value=money(flow.outside_change), produced_value=money(flow.produced) if preparations else None,
        left_value=money(flow.left) if preparations else None, closing_value=money(flow.closing), cmv=money(flow.cmv),
        cmv_percent=percent(flow.cmv, whole),
    )  # fmt: skip


def build_groups(
    flows: Mapping[uuid.UUID, Flow], group_of: Mapping[uuid.UUID, GroupRefOut], outside: Sequence[OutsideGroupOut]
) -> GroupsOut:
    """Every group, the largest CMV first and the preparations last."""
    refs = {group.id: group for group in group_of.values()}
    sums: dict[uuid.UUID, Flow] = {}
    items: dict[uuid.UUID, int] = {}
    for item_id, flow in flows.items():
        group_id = group_of[item_id].id
        sums[group_id] = sums.get(group_id, Flow()) + flow
        items[group_id] = items.get(group_id, 0) + 1
    period = sum(sums.values(), Flow())

    def is_preparations(group_id: uuid.UUID) -> bool:
        return refs[group_id].kind == "preparations"

    order = sorted(sums, key=lambda group_id: (is_preparations(group_id), -sums[group_id].cmv, group_id))
    shown = order if len(order) <= BLOCK_GROUPS else [*order[:_LARGEST_GROUPS], *filter(is_preparations, order)]
    rest = [group_id for group_id in order if group_id not in shown]
    rest_cmv = total(sums[group_id].cmv for group_id in rest)
    return GroupsOut(
        rows=[
            GroupRowOut(
                **flow_out(sums[group_id], period.cmv, preparations=is_preparations(group_id)).model_dump(),
                group=refs[group_id], items=items[group_id], in_block=group_id in shown,
            )
            for group_id in order
        ],
        others=OtherGroupsOut(groups=len(rest), cmv=money(rest_cmv), cmv_percent=percent(rest_cmv, period.cmv)) if rest else None,
        total=flow_out(period, period.cmv),
        outside=list(outside),
        outside_purchases_value=money(total(group.purchases_value for group in outside)),
    )  # fmt: skip


def outside_groups(
    purchases: Iterable[tuple[uuid.UUID, Decimal]], current: Mapping[uuid.UUID, ItemGroupRef]
) -> list[OutsideGroupOut]:
    """The purchases out of the CMV by the current group of the item, the largest first."""
    sums: dict[uuid.UUID, Decimal] = {}
    refs = {ref.id: ref for ref in current.values()}
    for item_id, value in purchases:
        group_id = current[item_id].id
        sums[group_id] = sums.get(group_id, ZERO) + value
    return [
        OutsideGroupOut(
            group=group_out(refs[group_id]), counts_in_cmv=refs[group_id].counts_in_cmv, purchases_value=money(sums[group_id])
        )
        for group_id in sorted(sums, key=lambda group_id: (-sums[group_id], group_id))
        if sums[group_id] != 0
    ]
