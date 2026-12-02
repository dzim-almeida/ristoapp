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
