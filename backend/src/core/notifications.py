"""Notification sources (Settings 03; settings decision 23).

The settings module keeps and delivers the in-app notifications, but it does not know the
stock. A module that has time-driven events (the inventory lots, Inventory 28) implements
NotificationSource, and the composition (main.py) registers it here: the core imports no
module, and the dependency between modules stays one way.
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Literal, Protocol

from sqlalchemy.ext.asyncio import AsyncSession


class NotificationKind(StrEnum):
    STOCK_LOW = "stock_low"  # below the minimum (optional)
    STOCK_CRITICAL = "stock_critical"  # critical or out of stock (mandatory)
    LOT_EXPIRING = "lot_expiring"  # within "vence em breve" (optional, decision 39)
    LOT_EXPIRED = "lot_expired"  # expired with balance (mandatory)


MANDATORY_KINDS = frozenset({NotificationKind.STOCK_CRITICAL, NotificationKind.LOT_EXPIRED})


@dataclass(frozen=True, slots=True)
class NotificationEvent:
    kind: NotificationKind
    entity_type: Literal["item", "lot"]
    entity_id: uuid.UUID
    title: str  # end-user text (PT-BR), no money values
    detail: str  # end-user text (PT-BR), no money values
    due_at: datetime | None = None  # lot expiry, formatted by the screen in the browser's timezone


class NotificationSource(Protocol):
    async def sweep(
        self, session: AsyncSession, company_id: uuid.UUID, now: datetime
    ) -> list[NotificationEvent]:
        """Time-driven events of the company (e.g. lots expiring). Read only, no commit."""
        ...


_sources: list[NotificationSource] = []


def register_notification_source(source: NotificationSource) -> None:
    _sources.append(source)


def notification_sources() -> tuple[NotificationSource, ...]:
    return tuple(_sources)
