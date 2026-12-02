"""Stock limits of the company (Inventory 27; settings decisions 26 and 39).

Pure functions and queries receive the limits; each use case loads them once with the
company of its context and passes them on (D1, D2).
"""

import uuid
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.settings import public as settings_public

_HUNDRED = Decimal(100)


@dataclass(frozen=True, slots=True)
class InventoryThresholds:
    critical_ratio: Decimal  # critical_stock_percent / 100: "critical" at or below it (decision 11)
    expiring_soon: timedelta  # "vence em breve" before the expiry, the only level (decision 39)


async def load_thresholds(session: AsyncSession, company_id: uuid.UUID) -> InventoryThresholds:
    """The limits in force, or the defaults before the admin confirms them. One query."""
    params = await settings_public.get_parameters(session, company_id)
    return InventoryThresholds(
        critical_ratio=Decimal(params.critical_stock_percent) / _HUNDRED,
        expiring_soon=timedelta(hours=params.expiring_soon_hours),
    )


_CACHE_KEY = "inventory_thresholds"


async def load_thresholds_cached(session: AsyncSession, company_id: uuid.UUID) -> InventoryThresholds:
    """load_thresholds once per transaction (Inventory 28 §6.3): the lines of one write (a sale
    with 30 items) read the parameters once. The cache is tied to the current transaction of
    the session, so a later transaction (or request) never sees an old value."""
    transaction = session.sync_session.get_transaction()
    cached = session.info.get(_CACHE_KEY)
    if cached is None or cached[0] is not transaction:
        cached = (transaction, {})
        session.info[_CACHE_KEY] = cached
    by_company: dict[uuid.UUID, InventoryThresholds] = cached[1]
    if company_id not in by_company:
        by_company[company_id] = await load_thresholds(session, company_id)
    return by_company[company_id]
