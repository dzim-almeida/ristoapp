"""Which purchases and losses belong to the CMV of the period (Dashboard 02 §6.1). Pure."""

import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass

from src.modules.dashboard.services.timeline import Selection
from src.modules.inventory.public import ItemGroupRef, LossTotal, PurchaseTotal


@dataclass(frozen=True, slots=True)
class Scope:
    """By segment, the items the final count of the cycle required; None: the ones of the groups that count in
    the CMV now, while no count closes the cycle."""

    items: Mapping[int, Collection[uuid.UUID] | None]
    current: Mapping[uuid.UUID, ItemGroupRef]

    def has(self, row: PurchaseTotal | LossTotal) -> bool:
        items = self.items[row.segment]
        return self.current[row.item_id].counts_in_cmv if items is None else row.item_id in items


def scope_of(
    selection: Selection, required: Mapping[uuid.UUID, Collection[uuid.UUID]], current: Mapping[uuid.UUID, ItemGroupRef]
) -> Scope:
    """`required`: {count: items it required}, of the counts that end the cycles of the period."""
    if not selection.cycles:
        return Scope(dict.fromkeys(selection.segments), current)
    return Scope({cycle.segment: required.get(cycle.end.execution_id, ()) for cycle in selection.cycles}, current)
