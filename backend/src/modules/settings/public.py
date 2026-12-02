"""Public contract of the settings module.

Other modules import from here and nowhere else in `settings`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- company_id always comes from the caller's SecurityContext or TenantContext, never from a client.
"""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.settings.constants import OperationalParameters
from src.modules.settings.database import repository
from src.modules.settings.notifications import notify
from src.modules.settings.service import to_parameters


async def get_parameters(session: AsyncSession, company_id: uuid.UUID) -> OperationalParameters:
    """Parameters in force now (or the defaults). No commit, one query."""
    return to_parameters(await repository.get_version_at(session, company_id))


async def get_parameters_at(
    session: AsyncSession, company_id: uuid.UUID, at: datetime
) -> OperationalParameters:
    """Parameters in force at a past moment (decision 27). Before the first version: the defaults."""
    return to_parameters(await repository.get_version_at(session, company_id, at))


__all__ = [
    # Operational parameters (Settings 01), for recipes and inventory
    "OperationalParameters",
    "get_parameters",
    "get_parameters_at",
    # Notifications (Settings 03): delivery in the caller's transaction, for inventory
    "notify",
]
