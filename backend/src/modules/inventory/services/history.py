"""History of changes of an item (Inventory 04 §6.7): the audit entries of the item and of its
packages, deleted ones included. Every role reads it: no entry of a living item has values in R$."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.database import repository
from src.modules.inventory.schemas.history import HistoryEntryOut


async def list_history(
    session: AsyncSession, ctx: SecurityContext, item_id: uuid.UUID, params: PaginationParams
) -> tuple[list[HistoryEntryOut], int]:
    if await repository.get_item(session, company_id=ctx.company_id, item_id=item_id) is None:
        raise errors.item_not_found()  # a deleted item too: its snapshot stays in the log only
    rows, total = await repository.list_item_history(
        session, company_id=ctx.company_id, item_id=item_id, params=params
    )
    return [HistoryEntryOut.model_validate(row) for row in rows], total
