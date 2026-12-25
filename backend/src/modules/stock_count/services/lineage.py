"""The older item and the newer one read as a single item (Stock-Count 44; unit agreement, decisions 34, 35
and 38). Pure functions: the readers fetch the rows, and join them here.

A company that never changed a unit has an empty lineage, and every function gives back what it got.
"""

import uuid
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import replace
from decimal import Decimal
from fractions import Fraction

from src.modules.inventory.public import CycleLedgerTotal, ItemLineage, LedgerTotal, MovementType

_PLACES = Decimal("0.00000001")  # enough for the ratio not to show; the screens round to 3


def _converted(quantity: Decimal, from_id: uuid.UUID, to_id: uuid.UUID, lineage: ItemLineage) -> Decimal:
    conversion = lineage.conversion(from_id, to_id)
    if conversion is None:
        return quantity
    exact: Fraction = conversion.exact(quantity)
    return (Decimal(exact.numerator) / Decimal(exact.denominator)).quantize(_PLACES)


# --- values (R$): nothing to convert -------------------------------------------------------------


def merge_cycle_totals(rows: Sequence[CycleLedgerTotal], lineage: ItemLineage) -> list[CycleLedgerTotal]:
    """Every row under the newest item of its family, without the unit_change lines (they sum zero).
    Two items of a family can bring a row of the same segment and type: build_cycles sums them."""
    if not lineage:
        return list(rows)
    return [
        replace(row, item_id=lineage.newest(row.item_id))
        for row in rows
        if row.movement_type is not MovementType.UNIT_CHANGE
    ]


def merge_scope(scope: Mapping[uuid.UUID, set[uuid.UUID]], lineage: ItemLineage) -> dict[uuid.UUID, set[uuid.UUID]]:
    """{closing: items}, each item as the newest of its family."""
    return {closing_id: {lineage.newest(item_id) for item_id in item_ids} for closing_id, item_ids in scope.items()}


# --- by item: what is asked of an item is asked of the ones it came from too --------------------------


def spread[T](asked: Mapping[uuid.UUID, T], lineage: ItemLineage) -> dict[uuid.UUID, T]:
    """What is asked for each item, asked for every older item of its chain as well. The entry numbers
    are one sequence for the whole ledger, so a window of an item is the same window for the others."""
    return {source: value for item_id, value in asked.items() for source in (item_id, *lineage.older(item_id))}


def merge_quantities(
    totals: Mapping[uuid.UUID, Iterable[LedgerTotal]], lineage: ItemLineage, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[LedgerTotal]]:
    """The totals of each item asked and of the older ones, in the base unit of the item asked, by the
    exact ratio, without the unit_change lines. An item asked that was itself replaced later stays in
    its own unit: the report of an older count does not change."""
    if not lineage:
        return {item_id: list(totals[item_id]) for item_id in item_ids if item_id in totals}
    return {
        item_id: [
            replace(row, item_id=item_id, quantity=_converted(row.quantity, source, item_id, lineage))
            for source in (item_id, *lineage.older(item_id))
            for row in totals.get(source, ())
            if row.movement_type is not MovementType.UNIT_CHANGE
        ]
        for item_id in item_ids
    }


def sum_quantities(
    quantities: Mapping[uuid.UUID, Decimal], lineage: ItemLineage, item_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, Decimal]:
    """One quantity per item (base unit), summed over its chain in the unit of the item asked."""
    return {
        item_id: sum(
            (
                _converted(quantities[source], source, item_id, lineage)
                for source in (item_id, *lineage.older(item_id))
                if source in quantities
            ),
            Decimal(0),
        )
        for item_id in item_ids
    }


def latest[T](
    found: Mapping[uuid.UUID, T], lineage: ItemLineage, item_ids: Collection[uuid.UUID], key: Callable[[T], object]
) -> dict[uuid.UUID, T]:
    """The latest value of the chain of each item; an item with none is absent."""
    result = {}
    for item_id in item_ids:
        values = [found[source] for source in (item_id, *lineage.older(item_id)) if source in found]
        if values:
            result[item_id] = max(values, key=key)
    return result
