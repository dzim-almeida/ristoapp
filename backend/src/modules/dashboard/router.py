"""Routes of the dashboard: read only, the admin only, and every one of them with the same period (Dashboard 01 §4)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.dashboard.schemas.cmv import CmvOut
from src.modules.dashboard.schemas.common import PeriodQuery
from src.modules.dashboard.schemas.dishes import DishChartOut, DishesQuery, DishRowOut
from src.modules.dashboard.schemas.items import ItemRowOut, ItemsQuery
from src.modules.dashboard.schemas.periods import PeriodsOut
from src.modules.dashboard.services import cmv, dishes, items, periods

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/periods", response_model=SuccessResponse[PeriodsOut])
async def list_periods(
    ctx: AdminContext, query: Annotated[PeriodQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PeriodsOut]:
    """The options of the period field and the period chosen, with its dates and what was left out of it."""
    return SuccessResponse(data=await periods.list_periods(session, ctx, query))


@router.get("/cmv", response_model=SuccessResponse[CmvOut])
async def get_cmv(
    ctx: AdminContext, query: Annotated[PeriodQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CmvOut]:
    """The CMV of the period: totals, counted stock, path, losses, groups and the result of each cycle."""
    return SuccessResponse(data=await cmv.get_cmv(session, ctx, query))


@router.get("/items", response_model=PaginatedResponse[ItemRowOut])
async def list_items(
    ctx: AdminContext, query: Annotated[ItemsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[ItemRowOut]:
    """The items of the period, or of one group, with the account of each one."""
    rows, found = await items.list_items(session, ctx, query)
    return PaginatedResponse.build(rows, found, query)


@router.get("/dishes/chart", response_model=SuccessResponse[DishChartOut])
async def get_dish_chart(
    ctx: AdminContext, query: Annotated[PeriodQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[DishChartOut]:
    """The dishes with a cost and a price, for the chart, and how many were left out of it."""
    return SuccessResponse(data=await dishes.get_chart(session, ctx, query))


@router.get("/dishes", response_model=PaginatedResponse[DishRowOut])
async def list_dishes(
    ctx: AdminContext, query: Annotated[DishesQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[DishRowOut]:
    """Every active dish and resale item sold, with why some have no CMV %."""
    rows, found = await dishes.list_dishes(session, ctx, query)
    return PaginatedResponse.build(rows, found, query)
