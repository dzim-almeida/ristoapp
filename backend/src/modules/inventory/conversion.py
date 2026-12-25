"""The exact ratio between two base units of the same item (Inventory 62 §6.1; unit agreement, decision
27). Pure functions, no database.

units.py converts inside one kind of quantity (kg to g), by a fixed factor. Here the person says how much
the stock is worth in another one (10 kg = 50 un), so the ratio is kept as the two quantities typed: a
single number would lose the rest of 10 kg = 30 un."""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction

from src.modules.inventory.schemas.items import BaseUnit

_STEP_PLACES = {BaseUnit.G: 0, BaseUnit.ML: 0, BaseUnit.UN: 3}  # as units.round_to_base
_COST_PLACES = 8  # Numeric(20, 8), as unit_cost


def _half_up(value: Fraction, places: int) -> Decimal:
    """Half away from zero, as ROUND_HALF_UP, without passing through a rounded Decimal."""
    scaled = abs(value) * 10**places
    digits = (2 * scaled.numerator + scaled.denominator) // (2 * scaled.denominator)
    return Decimal(-digits if value < 0 else digits).scaleb(-places)


def smallest_step(base: BaseUnit) -> Decimal:
    """1 g, 1 ml or 0.001 un: what a document line keeps when its quantity would round to zero."""
    return Decimal(1).scaleb(-_STEP_PLACES[base])


@dataclass(frozen=True, slots=True)
class UnitConversion:
    """`old_quantity` base units of the old item are worth `new_quantity` base units of the new one."""

    old_base: BaseUnit
    new_base: BaseUnit
    old_quantity: Decimal
    new_quantity: Decimal

    def __post_init__(self) -> None:
        if self.old_quantity <= 0 or self.new_quantity <= 0:
            raise ValueError("a conversion needs two quantities above zero")

    @property
    def ratio(self) -> Fraction:
        """New base units per old base unit."""
        return Fraction(self.new_quantity) / Fraction(self.old_quantity)

    @property
    def step(self) -> Decimal:
        """The smallest quantity of the new base."""
        return smallest_step(self.new_base)

    def exact(self, old: Decimal) -> Fraction:
        return Fraction(old) * self.ratio

    def quantity(self, old: Decimal) -> Decimal:
        """In the new base, rounded once to what the stock accepts: a whole g or ml, 3 places in un."""
        return _half_up(self.exact(old), _STEP_PLACES[self.new_base])

    def quantity_above_zero(self, old: Decimal) -> Decimal:
        """`quantity`, or the smallest step when it would be zero: the line of a document never vanishes."""
        return self.quantity(old) or smallest_step(self.new_base)

    def unit_cost(self, old: Decimal) -> Decimal:
        """R$ per new base unit, 8 places, of a cost per old base unit."""
        return _half_up(Fraction(old) / self.ratio, _COST_PLACES)

    def one_new(self, factor: Decimal) -> tuple[Decimal, bool]:
        """How much one new display unit (`factor` base units) is worth in the old base, and whether that is
        exact. It takes more places than the step of the unit while the rounding hides more than 1%: 1 g
        of an item in units would read as zero."""
        exact = Fraction(factor) / self.ratio
        places = _STEP_PLACES[self.old_base]
        while abs(Fraction(shown := _half_up(exact, places)) - exact) * 100 > exact and places < _COST_PLACES:
            places += 1
        return shown, Fraction(shown) == exact

    def then(self, following: UnitConversion) -> UnitConversion:
        """Two changes in a row (kg to un, then un to L), still exact."""
        if following.old_base != self.new_base:
            raise ValueError("the conversions do not follow each other")
        with localcontext(prec=200):
            return UnitConversion(
                self.old_base,
                following.new_base,
                self.old_quantity * following.old_quantity,
                self.new_quantity * following.new_quantity,
            )


@dataclass(frozen=True, slots=True)
class ReplacementLink:
    """One change of unit: the old item gave way to the new one."""

    old_item_id: uuid.UUID
    new_item_id: uuid.UUID
    conversion: UnitConversion


class ItemLineage:
    """The items a company replaced, read as chains: each item gives way to one, and comes from one."""

    def __init__(self, links: Iterable[ReplacementLink] = ()) -> None:
        self._next = {link.old_item_id: link for link in links}
        self._previous = {link.new_item_id: link for link in self._next.values()}

    def __bool__(self) -> bool:
        return bool(self._next)

    def newest(self, item_id: uuid.UUID) -> uuid.UUID:
        while item_id in self._next:
            item_id = self._next[item_id].new_item_id
        return item_id

    def replaced(self) -> dict[uuid.UUID, uuid.UUID]:
        """{every item that gave way: the newest item of its chain}."""
        return {item_id: self.newest(item_id) for item_id in self._next}

    def older(self, item_id: uuid.UUID) -> list[uuid.UUID]:
        """The items it came from, the closest first."""
        found = []
        while item_id in self._previous:
            item_id = self._previous[item_id].old_item_id
            found.append(item_id)
        return found

    def family(self, item_id: uuid.UUID) -> list[uuid.UUID]:
        """The newest item of the chain and every older one, whatever the item asked."""
        newest = self.newest(item_id)
        return [newest, *self.older(newest)]

    def conversion(self, from_id: uuid.UUID, to_id: uuid.UUID) -> UnitConversion | None:
        """From an older item to a newer one of its chain, exact. None when they are the same item."""
        found: UnitConversion | None = None
        while from_id != to_id:
            link = self._next[from_id]  # KeyError: `to_id` does not come from `from_id`
            found = link.conversion if found is None else found.then(link.conversion)
            from_id = link.new_item_id
        return found
