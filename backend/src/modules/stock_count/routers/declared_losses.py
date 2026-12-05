"""Routes of the losses tab of Movements (Stock-Count 27 §4): admin and stockist."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.stock_count.dependencies import StockCountMemberContext, member_dependency
from src.modules.stock_count.schemas.declared_losses import (
    DeclaredLossViewAdminOut,
    DeclaredLossViewOut,
    ListDeclaredLossesQuery,
    LossesSummaryAdminOut,
    LossesSummaryOut,
)
from src.modules.stock_count.services import declared_losses

router = APIRouter(prefix="/api/v1/stock-count", tags=["stock-count"], dependencies=[member_dependency])


@router.get(
    "/declared-losses", response_model=PaginatedResponse[DeclaredLossViewAdminOut | DeclaredLossViewOut]
)
async def list_declared_losses(
    ctx: StockCountMemberContext,
    query: Annotated[ListDeclaredLossesQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[DeclaredLossViewAdminOut | DeclaredLossViewOut]:
    items, total = await declared_losses.list_losses(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/declared-losses/summary", response_model=SuccessResponse[LossesSummaryAdminOut | LossesSummaryOut])
async def get_declared_losses_summary(
    ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LossesSummaryAdminOut | LossesSummaryOut]:
    return SuccessResponse(data=await declared_losses.get_summary(session, ctx))
