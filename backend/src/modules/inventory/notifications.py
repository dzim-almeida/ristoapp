"""Stock and lot notifications of the inventory (Inventory 28; settings decisions 23 and 39).

Texts are end-user PT-BR, built here because only the inventory knows items and lots (Settings
03 D2), with quantities in the display unit and never a money value (RN-CFG-21-28).
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.notifications import NotificationEvent, NotificationKind
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, StockLot
from src.modules.inventory.schemas.items import StockLevel, Unit
from src.modules.inventory.thresholds import load_thresholds
from src.modules.inventory.units import format_quantity, to_display
from src.modules.inventory.valuation import stock_level

TITLE_MAX = 200  # settings_notifications.title
LOTS_PER_SWEEP = 500  # D4: the rest comes in the next sweeps
_CRITICAL_GROUP = {StockLevel.CRITICAL, StockLevel.OUT_OF_STOCK}
_NORMAL_GROUP = {StockLevel.IDEAL, StockLevel.EXCESS}


def _quantity(value: Decimal, item: InventoryItem) -> str:
    unit = Unit(item.unit)
    return format_quantity(to_display(value, unit), unit)


def _title(prefix: str, name: str, suffix: str = "") -> str:
    room = TITLE_MAX - len(prefix) - len(suffix)
    if len(name) > room:
        name = name[: room - 1] + "…"
    return f"{prefix}{name}{suffix}"


def stock_event(
    item: InventoryItem, balance: Decimal, balance_after: Decimal, critical_ratio: Decimal
) -> NotificationEvent | None:
    """A notice only when the balance crosses down into a worse group (D1); out of stock counts
    as critical (D2). None otherwise."""
    before = stock_level(balance, item.min_stock, item.max_stock, critical_ratio)
    after = stock_level(balance_after, item.min_stock, item.max_stock, critical_ratio)
    minimum = f"Mínimo de {_quantity(item.min_stock, item)}"
    if after in _CRITICAL_GROUP and before not in _CRITICAL_GROUP:
        if after is StockLevel.OUT_OF_STOCK:
            title, detail = _title("Sem estoque: ", item.name), minimum
        else:
            title = _title("Estoque crítico: ", item.name)
            detail = f"Saldo de {_quantity(balance_after, item)} · {minimum}"
        kind = NotificationKind.STOCK_CRITICAL
    elif after is StockLevel.LOW and before in _NORMAL_GROUP:
        kind = NotificationKind.STOCK_LOW
        title = _title("Estoque abaixo do mínimo: ", item.name)
        detail = f"Saldo de {_quantity(balance_after, item)} · {minimum}"
    else:
        return None
    return NotificationEvent(kind=kind, entity_type="item", entity_id=item.id, title=title, detail=detail)


def lot_event(lot: StockLot, item: InventoryItem, now: datetime) -> NotificationEvent:
    expired = lot.expires_at <= now
    kind = NotificationKind.LOT_EXPIRED if expired else NotificationKind.LOT_EXPIRING
    suffix = " vencido" if expired else " vence em breve"
    return NotificationEvent(
        kind=kind,
        entity_type="lot",
        entity_id=lot.id,
        title=_title("Lote de ", item.name, suffix),
        detail=f"Lote {lot.code} · {_quantity(lot.balance, item)}",
        due_at=lot.expires_at,
    )


class InventoryLotsNotificationSource:
    """The time-driven source of the inventory (Settings 03 NotificationSource), registered by
    main.py. Read only, no commit; the settings module skips lots already notified."""

    async def sweep(self, session: AsyncSession, company_id: uuid.UUID, now: datetime) -> list[NotificationEvent]:
        thresholds = await load_thresholds(session, company_id)
        rows = await repository.lots_to_notify(
            session, company_id=company_id, now=now, expiring_soon=thresholds.expiring_soon, limit=LOTS_PER_SWEEP
        )
        return [lot_event(lot, item, now) for lot, item in rows]


lots_notification_source = InventoryLotsNotificationSource()
