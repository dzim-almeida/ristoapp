""""Minhas movimentações" (Inventory 33 §4; count decision 126): every role, only its own actions."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams
from src.modules.auth.public import CurrentContext
from src.modules.inventory.schemas.kitchen_movements import KitchenMovementOut
from src.modules.inventory.services import kitchen_movements

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/my-movements", response_model=PaginatedResponse[KitchenMovementOut])
async def my_movements(
    ctx: CurrentContext, query: Annotated[PaginationParams, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[KitchenMovementOut]:
    page, total = await kitchen_movements.list_my_movements(session, ctx, query)
    return PaginatedResponse.build(page, total, query)
