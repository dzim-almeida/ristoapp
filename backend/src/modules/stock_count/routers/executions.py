"""Routes of the executions and of the routine occurrences (Stock-Count 04 §4)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.stock_count.dependencies import (
    StockCountCardContext,
    StockCountMemberContext,
    card_dependency,
)
from src.modules.stock_count.schemas.executions import (
    AssignRequest,
    CancelRequest,
    CookExecutionListOut,
    CookExecutionOut,
    CreateExecutionRequest,
    ExecutionListOut,
    ExecutionOut,
    ListExecutionsQuery,
    OccurrenceCancelRequest,
    OccurrenceRequest,
    PreviewOut,
    SelectionBody,
)
from src.modules.stock_count.schemas.results import (
    CorrectionRequest,
    LateCountRequest,
    ReversalRequest,
    EventOut,
    ResultItemOut,
    ResultItemReadOut,
    ResultQuery,
    ResultSummaryOut,
    ResultSummaryReadOut,
    PendingsOut,
    PendingsPreviewOut,
    PendingsPreviewRequest,
    ValidateRequest,
)
from src.modules.stock_count.schemas.report import CountReportOut
from src.modules.stock_count.services import closings, executions, report, reversal, review, validation

router = APIRouter(prefix="/api/v1/stock-count", tags=["stock-count"], dependencies=[card_dependency])


@router.get("/executions", response_model=PaginatedResponse[ExecutionListOut | CookExecutionListOut])
async def list_executions(
    ctx: StockCountCardContext,
    query: Annotated[ListExecutionsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ExecutionListOut | CookExecutionListOut]:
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


@router.get("/executions/{execution_id}", response_model=SuccessResponse[ExecutionOut | CookExecutionOut])
async def get_execution(
    execution_id: uuid.UUID, ctx: StockCountCardContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut | CookExecutionOut]:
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


# --- review, validation and correction (Stock-Count 06) ---------------------------------------
# The admin and the stockist read the result in different schemas (D9): no money for the stockist


@router.get(
    "/executions/{execution_id}/result/summary",
    response_model=SuccessResponse[ResultSummaryOut | ResultSummaryReadOut],
)
async def get_result_summary(
    execution_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ResultSummaryOut | ResultSummaryReadOut]:
    return SuccessResponse(data=await review.get_summary(session, ctx, execution_id))


@router.get("/executions/{execution_id}/result", response_model=PaginatedResponse[ResultItemOut | ResultItemReadOut])
async def get_result(
    execution_id: uuid.UUID,
    ctx: StockCountMemberContext,
    query: Annotated[ResultQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ResultItemOut | ResultItemReadOut]:
    items, total = await review.get_result(session, ctx, execution_id, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/executions/{execution_id}/events", response_model=PaginatedResponse[EventOut])
async def list_events(
    execution_id: uuid.UUID,
    ctx: StockCountMemberContext,
    params: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[EventOut]:
    items, total = await review.list_events(session, ctx, execution_id, params)
    return PaginatedResponse.build(items, total, params)


@router.get("/executions/{execution_id}/pendings", response_model=SuccessResponse[PendingsOut])
async def get_pendings(
    execution_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PendingsOut]:
    """What stops the validation and what to read before it (Stock-Count 16)."""
    return SuccessResponse(data=await validation.get_pendings(session, ctx, execution_id))


@router.post("/executions/{execution_id}/preview-pendings", response_model=SuccessResponse[PendingsPreviewOut])
async def preview_pendings(
    execution_id: uuid.UUID, body: PendingsPreviewRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PendingsPreviewOut]:
    """The pendencies with the discards chosen so far, written nowhere (Stock-Count 16, Revision 12)."""
    return SuccessResponse(data=await validation.preview_pendings(session, ctx, execution_id, body))


@router.post("/executions/{execution_id}/validate", response_model=SuccessResponse[ExecutionOut])
async def validate_execution(
    execution_id: uuid.UUID, body: ValidateRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await validation.validate(session, ctx, execution_id, body))


@router.get("/executions/{execution_id}/report", response_model=SuccessResponse[CountReportOut])
async def get_report(
    execution_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CountReportOut]:
    """What each item consumed and what explains it, and the week CMV (Stock-Count 18)."""
    return SuccessResponse(data=await report.get_report(session, ctx, execution_id))


@router.post("/executions/{execution_id}/reversal", response_model=SuccessResponse[ExecutionOut])
async def reverse_execution(
    execution_id: uuid.UUID, body: ReversalRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    """Reverse a validated count, as a whole (Stock-Count 17)."""
    return SuccessResponse(data=await reversal.reverse(session, ctx, execution_id, body))


@router.post(
    "/executions/{execution_id}/corrections",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[ExecutionOut],
)
async def create_correction(
    execution_id: uuid.UUID, body: CorrectionRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await validation.create_correction(session, ctx, execution_id, body))


@router.post(
    "/executions/{execution_id}/late-counts",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[ExecutionOut],
)
async def create_late_count(
    execution_id: uuid.UUID, body: LateCountRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await closings.create_late_count(session, ctx, execution_id, body))
