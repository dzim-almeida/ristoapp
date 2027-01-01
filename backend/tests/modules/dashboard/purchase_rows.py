"""Purchases built by hand, for the pure tests of the prices and of the suppliers."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal as D

from src.modules.inventory.public import BaseUnit, ItemKind, PurchaseTotal, StockItemInfo, StockLevel, SupplierLastPurchase, Unit


def stock_item(name: str) -> StockItemInfo:
    """Shown by the kilo."""
    return StockItemInfo(
        id=uuid.uuid4(), name=name, kind=ItemKind.RAW, unit=Unit.KG, base_unit=BaseUnit.G, is_active=True, is_resale=False,
        category="Secos", correction_factor=D(1), balance=D(10), stock_level=StockLevel.IDEAL, min_stock=None, max_stock=None,
        average_cost=None, sku=None,
    )  # fmt: skip


def bought(item: StockItemInfo, kilos, price, *, supplier: uuid.UUID | None = None, segment: int = 1, received=None) -> PurchaseTotal:
    """`kilos` at R$ `price` a kilo."""
    value = D(kilos) * D(price)
    return PurchaseTotal(
        segment=segment, item_id=item.id, supplier_id=supplier, received_value=value if received is None else D(received),
        priced_value=value, priced_quantity=D(kilos) * 1000, purchases=1,
    )  # fmt: skip


def last(item: StockItemInfo, price, day: date, *, supplier: uuid.UUID | None = None) -> SupplierLastPurchase:
    return SupplierLastPurchase(
        item_id=item.id, supplier_id=supplier, unit_cost=D(price) / 1000, quantity_base=D(1000),
        received_at=datetime(day.year, day.month, day.day, 15, tzinfo=UTC), entry_number=1,
    )  # fmt: skip
