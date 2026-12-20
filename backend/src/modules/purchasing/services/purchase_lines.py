"""Validation and copy of the lines of a purchase (Purchasing 02 §6.2).

One pass over the lines with batch reads of the inventory (a fixed number of queries for 1 or 100
lines). Nothing is locked: the draft and the purchase are intention; the Entrada of the receipt checks
everything again with locks (Inventory 54). The foreign keys keep item and supplier in the company."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, fields
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.public import (
    BaseUnit,
    ItemKind,
    Unit,
    factor_to_base,
    get_item_packages,
    get_item_supplier_links,
    get_last_purchases,
    get_stock_items,
    is_compatible,
    to_base,
)
from src.modules.purchasing import errors
from src.modules.purchasing.database.model import PurchaseItem, ReferenceSource
from src.modules.purchasing.schemas.purchases import PurchaseItemRequest
from src.modules.purchasing.services import pricing

PACKAGE_FACTOR_PLACES = Decimal("0.0001")


@dataclass(frozen=True, slots=True)
class BuiltLine:
    """A line validated and copied, not yet written: the columns of `PurchaseItem` but the keys."""

    item_id: uuid.UUID
    item_name: str
    item_sku: str | None
    unit: str
    base_unit: str
    quantity: Decimal
    input_unit: str | None
    package_id: uuid.UUID | None
    package_name: str | None
    package_factor: Decimal | None
    quantity_base: Decimal
    supplier_id: uuid.UUID | None
    supplier_name: str | None
    reference_price: Decimal | None  # per base unit
    reference_source: ReferenceSource | None
    estimated_total: Decimal | None

    def to_row(self, *, company_id: uuid.UUID, purchase_id: uuid.UUID, position: int) -> PurchaseItem:
        columns = {field.name: getattr(self, field.name) for field in fields(self)}
        return PurchaseItem(company_id=company_id, purchase_id=purchase_id, position=position, **columns)


async def build_lines(
    session: AsyncSession, ctx: TenantContext, requests: Sequence[PurchaseItemRequest]
) -> list[BuiltLine]:
    """Checks each line in the order of the table of §4.8, stopping at the first error, and copies what
    the purchase freezes: item, package, supplier and the reference price (decision 11)."""
    if not requests:
        return []
    item_ids = list({request.item_id for request in requests})
    stock = await get_stock_items(session, ctx, item_ids)
    packages = await get_item_packages(session, ctx, item_ids)
    links = await get_item_supplier_links(session, ctx, item_ids)
    last_purchases = await get_last_purchases(session, ctx, item_ids)

    built: list[BuiltLine] = []
    for index, request in enumerate(requests):
        item = stock.get(request.item_id)
        if item is None:
            raise errors.item_not_found(index)
        if item.kind != ItemKind.RAW:
            raise errors.semi_prepared_purchase_not_allowed(index)
        if not item.is_active:
            raise errors.item_inactive(index)
        if request.unit is not None and not is_compatible(request.unit, BaseUnit(item.base_unit)):
            raise errors.unit_not_allowed(index)
        package = None
        if request.package_id is not None:
            package = next((each for each in packages.get(item.id, []) if each.id == request.package_id), None)
            if package is None:
                raise errors.package_not_found(index)
            if not package.is_active:
                raise errors.package_inactive(index)
        link = None
        if request.supplier_id is not None:
            link = next((each for each in links.get(item.id, []) if each.supplier_id == request.supplier_id), None)
            if link is None:
                raise errors.supplier_not_linked(index)
            if not link.supplier_is_active:
                raise errors.supplier_inactive(index)

        factor = package.factor if package is not None else factor_to_base(request.unit)
        quantity_base = to_base(request.quantity, factor)
        reference = pricing.reference_price(link, last_purchases.get(item.id))
        price, source = reference if reference is not None else (None, None)
        built.append(
            BuiltLine(
                item_id=item.id,
                item_name=item.name,
                item_sku=item.sku,
                unit=Unit(item.unit).value,
                base_unit=BaseUnit(item.base_unit).value,
                quantity=request.quantity,
                input_unit=request.unit.value if request.unit is not None else None,
                package_id=package.id if package is not None else None,
                package_name=package.name if package is not None else None,
                package_factor=package.factor.quantize(PACKAGE_FACTOR_PLACES) if package is not None else None,
                quantity_base=quantity_base,
                supplier_id=link.supplier_id if link is not None else None,
                supplier_name=link.supplier_name if link is not None else None,
                reference_price=price,
                reference_source=source,
                estimated_total=pricing.line_total(quantity_base, price),
            )
        )
    return built


def line_key(line: BuiltLine | PurchaseItem) -> tuple:
    """What counts as an edit of a line: item, quantity, unit or package and supplier. A new reference
    price alone (the supplier changed the price) is not an edit (§6.4)."""
    return (
        line.item_id,
        Decimal(line.quantity),
        line.input_unit,
        line.package_id,
        line.supplier_id,
    )
