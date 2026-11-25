"""Routes of the executions and of the routine occurrences (Stock-Count 04 §4)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.stock_count.dependencies import StockCountMemberContext, member_dependency
from src.modules.stock_count.schemas.executions import (
    AssignRequest,
    CancelRequest,
    CreateExecutionRequest,
    ExecutionListOut,
    ExecutionOut,
    ListExecutionsQuery,
    OccurrenceCancelRequest,
    OccurrenceRequest,
    PreviewOut,
    SelectionBody,
)
from src.modules.stock_count.services import executions

router = APIRouter(prefix="/api/v1/stock-count", tags=["stock-count"], dependencies=[member_dependency])


@router.get("/executions", response_model=PaginatedResponse[ExecutionListOut])
async def list_executions(
    ctx: StockCountMemberContext,
    query: Annotated[ListExecutionsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ExecutionListOut]:
    items, total = await executions.list_executions(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static path before /executions/{execution_id}
@router.post("/executions/preview", response_model=SuccessResponse[PreviewOut])
async def preview_execution(
    body: SelectionBody, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PreviewOut]:
    return SuccessResponse(data=await executions.preview(session, ctx, body))


@router.post("/executions", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ExecutionOut])
async def create_execution(
    body: CreateExecutionRequest, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await executions.create_ad_hoc(session, ctx, body))


@router.get("/executions/{execution_id}", response_model=SuccessResponse[ExecutionOut])
async def get_execution(
    execution_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await executions.get_execution(session, ctx, execution_id))


@router.post("/executions/{execution_id}/start", response_model=SuccessResponse[ExecutionOut])
async def start_execution(
    execution_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await executions.start(session, ctx, execution_id))


@router.post("/executions/{execution_id}/assign", response_model=SuccessResponse[ExecutionOut])
async def assign_execution(
    execution_id: uuid.UUID, body: AssignRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await executions.assign(session, ctx, execution_id, body))


@router.post("/executions/{execution_id}/cancel", response_model=SuccessResponse[ExecutionOut])
async def cancel_execution(
    execution_id: uuid.UUID, body: CancelRequest, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await executions.cancel(session, ctx, execution_id, body))


# 201 when the occurrence is created, 200 when it already existed (resend)
@router.post("/routines/{routine_id}/occurrences", response_model=SuccessResponse[ExecutionOut])
async def start_occurrence(
    routine_id: uuid.UUID,
    body: OccurrenceRequest,
    ctx: StockCountMemberContext,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ExecutionOut]:
    execution, created = await executions.start_occurrence(session, ctx, routine_id, body)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return SuccessResponse(data=execution)


@router.post("/routines/{routine_id}/occurrences/cancel", response_model=SuccessResponse[ExecutionOut])
async def cancel_occurrence(
    routine_id: uuid.UUID,
    body: OccurrenceCancelRequest,
    ctx: AdminContext,
    response: Response,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ExecutionOut]:
    execution, created = await executions.cancel_occurrence(session, ctx, routine_id, body)
    response.status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
    return SuccessResponse(data=execution)
