"""Routes of the routines, the schedule, the overview (Stock-Count 03 §4) and the CMV by closed cycle (Stock-Count 30)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.stock_count.dependencies import StockCountMemberContext, member_dependency
from src.modules.stock_count.schemas.routines import (
    CreateRoutineRequest,
    ListRoutinesQuery,
    ResponsibleOut,
    RoutineListOut,
    RoutineOut,
    RoutinePreviewOut,
    RoutinePreviewRequest,
    RoutineStatusRequest,
    UpdateRoutineRequest,
)
from src.modules.stock_count.schemas.schedule import OverviewOut, ScheduleItemOut, ScheduleQuery
from src.modules.stock_count.schemas.cmv import CmvCyclesOut, CmvQuery, CycleDetailOut
from src.modules.stock_count.services import cmv, routines, schedule

router = APIRouter(prefix="/api/v1/stock-count", tags=["stock-count"], dependencies=[member_dependency])


# Static paths first: none of them may be read as a routine id
@router.get("/schedule", response_model=SuccessResponse[list[ScheduleItemOut]])
async def get_schedule(
    ctx: StockCountMemberContext,
    query: Annotated[ScheduleQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[list[ScheduleItemOut]]:
    return SuccessResponse(data=await schedule.build_schedule(session, ctx, query))


@router.get("/overview", response_model=SuccessResponse[OverviewOut])
async def get_overview(ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[OverviewOut]:
    return SuccessResponse(data=await schedule.build_overview(session, ctx))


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
    return SuccessResponse(data=await routines.list_responsibles(session, ctx))


@router.post("/routines/preview", response_model=SuccessResponse[RoutinePreviewOut])
async def preview_routine(
    body: RoutinePreviewRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RoutinePreviewOut]:
    return SuccessResponse(data=await routines.preview_routine(session, ctx, body))


@router.get("/routines", response_model=PaginatedResponse[RoutineListOut])
async def list_routines(
    ctx: StockCountMemberContext,
    query: Annotated[ListRoutinesQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[RoutineListOut]:
    items, total = await routines.list_routines(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/routines/{routine_id}", response_model=SuccessResponse[RoutineOut])
async def get_routine(
    routine_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RoutineOut]:
    return SuccessResponse(data=await routines.get_routine(session, ctx, routine_id))


@router.post("/routines", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[RoutineOut])
async def create_routine(
    body: CreateRoutineRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RoutineOut]:
    return SuccessResponse(data=await routines.create_routine(session, ctx, body))


@router.patch("/routines/{routine_id}", response_model=SuccessResponse[RoutineOut])
async def update_routine(
    routine_id: uuid.UUID, body: UpdateRoutineRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RoutineOut]:
    return SuccessResponse(data=await routines.update_routine(session, ctx, routine_id, body))


@router.patch("/routines/{routine_id}/status", response_model=SuccessResponse[RoutineOut])
async def set_routine_status(
    routine_id: uuid.UUID, body: RoutineStatusRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RoutineOut]:
    return SuccessResponse(data=await routines.set_status(session, ctx, routine_id, body))
