"""GET /dashboard/purchases-pending (Dashboard 06 §4)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.dashboard.dependencies import AdminContext
from src.modules.dashboard.schemas.cycle import CycleQuery
from src.modules.dashboard.schemas.purchases_pending import PurchasesPendingOut
from src.modules.dashboard.services import purchases_pending

router = APIRouter()


@router.get("/purchases-pending", response_model=SuccessResponse[PurchasesPendingOut])
async def read_purchases_pending(
    ctx: AdminContext, query: Annotated[CycleQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PurchasesPendingOut]:
    return SuccessResponse(data=await purchases_pending.get_purchases_pending(session, ctx, query))
