"""Suggested supplier and reference price of a line (Purchasing 02 §6.3, purchasing decision 11).

Pure functions over the contract of the inventory (`ItemSupplierLink`, `LastPurchase`); prices per
base unit. The suggestion only fills the screen: a line keeps the supplier that came in the body."""

from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.public import ItemSupplierLink, LastPurchase, Unit, factor_to_base
from src.modules.purchasing.database.model import ReferenceSource
from src.modules.purchasing.schemas.purchases import SuggestionSource

DISPLAY_PRICE_PLACES = Decimal("0.0001")
MONEY_PLACES = Decimal("0.01")


def suggest_supplier(
    links: list[ItemSupplierLink], last: LastPurchase | None
) -> tuple[ItemSupplierLink, SuggestionSource] | None:
    """The supplier of the last purchase, if still linked and active; else the active link with the
    lowest price (tie: name, then id); else the only active link, without a price; else none."""
    active = [link for link in links if link.supplier_is_active]
    if last is not None and last.supplier_id is not None:
        for link in active:
            if link.supplier_id == last.supplier_id:
                return link, SuggestionSource.LAST_PURCHASE
    priced = [link for link in active if link.price is not None]
    if priced:
        best = min(priced, key=lambda link: (link.price, link.supplier_name.casefold(), link.supplier_id))
        return best, SuggestionSource.LOWEST_PRICE
    if len(active) == 1:
        return active[0], SuggestionSource.ONLY_LINK
    return None


def reference_price(link: ItemSupplierLink | None, last: LastPurchase | None) -> tuple[Decimal, ReferenceSource] | None:
    """The price of the line's supplier; a supplier without a price, or no supplier, falls to the cost
    of the last purchase; with neither, None (the line stays out of the total). Per base unit."""
    if link is not None and link.price is not None:
        return link.price, ReferenceSource.SUPPLIER
    if last is not None:
        return last.unit_cost, ReferenceSource.LAST_PURCHASE
    return None


def display_price(price: Decimal | None, unit: Unit) -> Decimal | None:
    """R$ per base unit -> R$ per display unit of the item, 4 places (as the display_cost of the inventory)."""
    if price is None:
        return None
    return (price * factor_to_base(unit)).quantize(DISPLAY_PRICE_PLACES, rounding=ROUND_HALF_UP)


def line_total(quantity_base: Decimal, price: Decimal | None) -> Decimal | None:
    """quantity_base × reference_price, 2 places half up."""
    if price is None:
        return None
    return (quantity_base * price).quantize(MONEY_PLACES, rounding=ROUND_HALF_UP)
