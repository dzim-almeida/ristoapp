"""Whole catalogs of the company for the modules that match a spreadsheet by name (Inventory 68).
Exposed by public.py. Nothing here writes."""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory.constants import CORRECTION_FACTOR_PLACES
from src.modules.inventory.database import repository
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, Unit
from src.modules.inventory.services.conservation_modes import ConservationModeInfo, _info


@dataclass(frozen=True, slots=True)
class ItemCatalogEntry:
    """What a spreadsheet needs to match an item by name. No balance and no cost."""

    id: uuid.UUID
    name: str
    normalized_name: str
    kind: ItemKind
    unit: Unit
    base_unit: BaseUnit
    correction_factor: Decimal  # default FC, 2 places
    is_active: bool


async def get_item_catalog(session: AsyncSession, ctx: TenantContext) -> list[ItemCatalogEntry]:
    """Every item of the company, any kind and status, by normalized name then id. One query."""
    return [
        ItemCatalogEntry(
            id=row.id,
            name=row.name,
            normalized_name=row.normalized_name,
            kind=ItemKind(row.kind),
            unit=Unit(row.unit),
            base_unit=BaseUnit(row.base_unit),
            correction_factor=row.correction_factor.quantize(CORRECTION_FACTOR_PLACES),
            is_active=row.is_active,
        )
        for row in await repository.list_item_catalog(session, company_id=ctx.company_id)
    ]


async def get_conservation_mode_catalog(session: AsyncSession, ctx: TenantContext) -> list[ConservationModeInfo]:
    """Every conservation mode of the company, active or not, by normalized name then id. One query."""
    return [_info(mode) for mode in await repository.list_all_conservation_modes(session, company_id=ctx.company_id)]
