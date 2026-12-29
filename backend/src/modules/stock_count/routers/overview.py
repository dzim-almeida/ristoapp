"""Routes of the overview, the CMV by closed cycle and the responsibles list (Stock-Count 03 §4, 30 and 53)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.stock_count.dependencies import StockCountMemberContext, member_dependency
from src.modules.stock_count.schemas.cmv import CmvCyclesOut, CmvQuery, CycleDetailOut
from src.modules.stock_count.schemas.overview import OverviewOut, ResponsibleOut
from src.modules.stock_count.services import cmv, overview

router = APIRouter(prefix="/api/v1/stock-count", tags=["stock-count"], dependencies=[member_dependency])


@router.get("/overview", response_model=SuccessResponse[OverviewOut])
async def get_overview(ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[OverviewOut]:
    return SuccessResponse(data=await overview.build_overview(session, ctx))


@router.get("/cmv", response_model=SuccessResponse[CmvCyclesOut])
async def get_cmv(
    ctx: AdminContext, query: Annotated[CmvQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CmvCyclesOut]:
    """Stock-Count 30: the closed cycles whole inside the period, and the incomplete ones without a value."""
    return SuccessResponse(data=await cmv.get_cmv(session, ctx, query))


@router.get("/cmv/cycles/{execution_id}", response_model=SuccessResponse[CycleDetailOut])
async def get_cycle(
    execution_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CycleDetailOut]:
    """The cycle that ends at the closing, item by item."""
    return SuccessResponse(data=await cmv.get_cycle(session, ctx, execution_id))


@router.get("/responsibles", response_model=SuccessResponse[list[ResponsibleOut]])
async def list_responsibles(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[list[ResponsibleOut]]:
    return SuccessResponse(data=await overview.list_responsibles(session, ctx))
