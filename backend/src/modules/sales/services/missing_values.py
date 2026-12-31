"""The products of a file without value (Sales 31 §6.1; decisions 234 to 236): pure functions.

A sum of part of the products is only the revenue of the period after the admin says so."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

from src.modules.sales.constants import MISSING_PRODUCTS_SHOWN

if TYPE_CHECKING:  # planning imports this module
    from src.modules.sales.services.planning import PlanProduct


@dataclass(frozen=True, slots=True)
class Unlinked:
    """A row of a file without a link, in a partial review (Sales 35): sold, but in no line yet."""

    code: str
    key: str
    name: str
    quantity: Decimal
    revenue: Decimal | None
    value_unread: bool


@dataclass(frozen=True, slots=True)
class Missing:
    count: int = 0  # without value and not accepted before; 0 = nothing to confirm
    accepted: int = 0  # without value, accepted in an earlier posting
    products: tuple[PlanProduct | Unlinked, ...] = ()  # the first ones asked: unread first, then the larger quantity
    keys: tuple[str, ...] = ()  # to remember when confirmed: without value, and not for being unreadable


def missing_products(products: Sequence[PlanProduct | Unlinked], accepted: Collection[str]) -> Missing:
    """`accepted` = keys the admin already said are sold without value; it never covers a value that is
    in the file and was not read. A posting where nothing adds up is already "without value" (219)."""
    if not sum((p.revenue for p in products if p.revenue is not None), Decimal("0.00")):
        return Missing()
    without = [p for p in products if p.revenue is None]  # zero is a value (decision 235)
    known = [p for p in without if p.key in accepted and not p.value_unread]
    asked = [p for p in without if p not in known]
    asked.sort(key=lambda p: (not p.value_unread, -p.quantity))
    return Missing(
        count=len(asked),
        accepted=len(known),
        products=tuple(asked[:MISSING_PRODUCTS_SHOWN]),
        keys=tuple(p.key for p in without if p.key is not None and not p.value_unread),
    )
