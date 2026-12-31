"""Routes of the sales module, admin only (sales decision 2; Sales 01 D6).

The admin dependency sits on the router, so every route added here is the admin's. The sales
status read, open to the stockist too, gets its own router (Sales 09)."""

import uuid
from collections.abc import AsyncGenerator
from datetime import date

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext, CompanyRole, CurrentContext, require_roles
from src.modules.sales import errors
from src.modules.sales.constants import IMPORT_MAX_BYTES, IMPORT_MULTIPART_OVERHEAD
from src.modules.sales.schemas.closed_days import ClosedDayOut, ClosedDaysQuery, ClosedDaysRequest
from src.modules.sales.schemas.imports import ImportOut
from src.modules.sales.schemas.links import AcceptedOut, LinkCodesIn, LinkIn, LinkOut, ProductRowsIn, ResolveOut
from src.modules.sales.schemas.options import ItemOptionOut, ProductOptionsOut, ProductOptionsQuery
from src.modules.sales.schemas.postings import PeriodCheckOut, PostingOut, PostingPeriodIn, PostingRequest, PreviewOut
from src.modules.sales.schemas.status import MissingDaysOut, SalesStatusOut, SettingsIn, SettingsOut
from src.modules.sales.schemas.history import (
    OverlapConfirmationRequest,
    PostingDetailOut,
    PostingListOut,
    PostingsQuery,
    PostingsSummaryOut,
    PostingsSummaryQuery,
    ReversalIn,
)
from src.modules.sales.services import (
    closed_days,
    coverage_days,
    confirming,
    history,
    importing,
    links,
    options,
    overlaps,
    pairing,
    periods,
    reversing,
    review,
    value_confirmation,
)
from src.modules.sales.services import status as sales_status

router = APIRouter(
    prefix="/api/v1/sales", tags=["sales"], dependencies=[Depends(require_roles(CompanyRole.ADMIN))]
)
# The only read open to the stockist too: the sales status next to the balance (decision 31; Sales 09 D1)
status_router = APIRouter(
    prefix="/api/v1/sales",
    tags=["sales"],
    dependencies=[Depends(require_roles(CompanyRole.ADMIN, CompanyRole.STOCKIST))],
)

# The route reads the body itself (Sales 02 D1), so the OpenAPI is described by hand
MULTIPART_OPENAPI = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {
                        "file": {"type": "string", "format": "binary"},
                        **{
                            field: {"type": "string"}
                            for field in ("code_column", "name_column", "quantity_column", "price_column", "total_column")
                        },
                        # "true" = the admin decided what the value columns are (Sales 30)
                        "value_confirmed": {"type": "string"},
                    },
                }
            }
        },
    }
}


async def _bounded(stream: AsyncGenerator[bytes, None], limit: int) -> AsyncGenerator[bytes, None]:
    """The body chunk by chunk, refused once their sum passes `limit` (with or without
    Content-Length): the rest is never read (decision 21; ADR-002)."""
    total = 0
    async for chunk in stream:
        total += len(chunk)
        if total > limit:
            raise errors.import_file_too_large()
        yield chunk


async def _read_upload(request: Request) -> tuple[str, bytes, importing.ColumnMapping, bool]:
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise errors.import_file_unsupported()
    stream = _bounded(request.stream(), IMPORT_MAX_BYTES + IMPORT_MULTIPART_OVERHEAD)
    try:
        form = await MultiPartParser(request.headers, stream, max_files=1, max_fields=8).parse()
    except MultiPartException:
        raise errors.import_file_unsupported() from None
    try:
        upload = form.get("file")
        if not isinstance(upload, UploadFile):
            raise errors.import_file_unsupported()
        data = await upload.read()
        if len(data) > IMPORT_MAX_BYTES:
            raise errors.import_file_too_large()
        texts = {key: value for key, value in form.items() if isinstance(value, str)}
        mapping = importing.ColumnMapping(
            code=texts.get("code_column"),
            name=texts.get("name_column"),
            quantity=texts.get("quantity_column"),
            price=texts.get("price_column"),
            total=texts.get("total_column"),
        )
        return upload.filename or "", data, mapping, texts.get("value_confirmed") == "true"
    finally:
        await form.close()  # the parser's temporary spool goes away with the request


@router.post("/imports", response_model=SuccessResponse[ImportOut], openapi_extra=MULTIPART_OPENAPI)
async def import_sales_file(
    request: Request, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ImportOut]:
    """Reads the cash register report without storing it (Sales 02; ADR-002)."""
    name, data, mapping, value_confirmed = await _read_upload(request)
    result = await importing.import_file(
        session, ctx, name=name, data=data, mapping=mapping, value_confirmed=value_confirmed
    )
    await session.commit()  # the column profile (D2)
    return SuccessResponse(data=result)


# --- pairing (Sales 03) -----------------------------------------------------------------------


@router.post("/links/resolve", response_model=SuccessResponse[ResolveOut])
async def resolve_links(
    payload: ProductRowsIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ResolveOut]:
    return SuccessResponse(data=await pairing.resolve_products(session, ctx, payload.rows))


@router.post("/links/accept-suggestions", response_model=SuccessResponse[AcceptedOut])
async def accept_link_suggestions(
    payload: ProductRowsIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AcceptedOut]:
    return SuccessResponse(data=await links.accept_suggestions(session, ctx, payload.rows))


@router.post("/links/ignore", response_model=SuccessResponse[AcceptedOut])
async def ignore_link_products(
    payload: LinkCodesIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AcceptedOut]:
    return SuccessResponse(data=await links.ignore_products(session, ctx, payload.rows, payload.codes))


@router.post("/links/undo", response_model=SuccessResponse[AcceptedOut])
async def undo_link_products(
    payload: LinkCodesIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AcceptedOut]:
    return SuccessResponse(data=await links.undo_links(session, ctx, payload.rows, payload.codes))


@router.post("/links", response_model=SuccessResponse[LinkOut])
async def save_link(payload: LinkIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[LinkOut]:
    return SuccessResponse(data=await links.save_link(session, ctx, payload))


@router.delete("/links/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_link(link_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> Response:
    await links.delete_link(session, ctx, link_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- manual entry and period (Sales 04) ---------------------------------------------------------


@router.get("/options/products", response_model=SuccessResponse[ProductOptionsOut])
async def search_product_options(
    query: Annotated[ProductOptionsQuery, Query()], ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ProductOptionsOut]:
    return SuccessResponse(data=await options.search_products(session, ctx, query.search))


@router.post("/options/items/{item_id}/resale", response_model=SuccessResponse[ItemOptionOut])
async def mark_item_as_resale(
    item_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ItemOptionOut]:
    return SuccessResponse(data=await options.mark_item_as_resale(session, ctx, item_id))


@router.get("/periods/check", response_model=SuccessResponse[PeriodCheckOut])
async def check_period(
    query: Annotated[PostingPeriodIn, Query()], ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PeriodCheckOut]:
    return SuccessResponse(data=await periods.check_period(session, ctx, query))


# --- days without sales (Sales 26) ----------------------------------------------------------------


@router.get("/missing-days", response_model=SuccessResponse[MissingDaysOut])
async def list_missing_days(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[MissingDaysOut]:
    """The days without sales nor mark inside what was posted (Sales 40; decision 265)."""
    return SuccessResponse(data=await coverage_days.missing_days(session, ctx))


@router.get("/closed-days", response_model=SuccessResponse[list[ClosedDayOut]])
async def list_closed_days(
    query: Annotated[ClosedDaysQuery, Query()], ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[ClosedDayOut]]:
    return SuccessResponse(data=await closed_days.list_days(session, ctx, query))


@router.post("/closed-days", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[list[ClosedDayOut]])
async def mark_closed_days(
    payload: ClosedDaysRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[ClosedDayOut]]:
    return SuccessResponse(data=await closed_days.mark_days(session, ctx, payload))


@router.delete("/closed-days/{day}", status_code=status.HTTP_204_NO_CONTENT)
async def unmark_closed_day(day: date, ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> Response:
    await closed_days.unmark_day(session, ctx, day)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- review and confirmation (Sales 05 and 06) --------------------------------------------------


@router.post("/postings/preview", response_model=SuccessResponse[PreviewOut])
async def preview_posting(
    payload: PostingRequest,
    ctx: AdminContext,
    partial: Annotated[bool, Query()] = False,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PreviewOut]:
    """What the posting would expect of the stock; nothing is written (Sales 05). With partial=true,
    products without a link are counted apart instead of refused (Sales 35)."""
    return SuccessResponse(data=await review.preview_posting(session, ctx, payload, partial=partial))


@router.post("/postings", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[PostingOut])
async def confirm_posting(
    payload: PostingRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PostingOut]:
    """Confirms the posting, all or nothing; the stock is not touched (Sales 06 and 20)."""
    return SuccessResponse(data=await confirming.confirm_posting(session, ctx, payload))


# --- history and reversal (Sales 08) ------------------------------------------------------------


@router.get("/postings", response_model=PaginatedResponse[PostingListOut])
async def list_postings(
    query: Annotated[PostingsQuery, Query()], ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[PostingListOut]:
    items, total = await history.list_postings(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/postings/summary", response_model=SuccessResponse[PostingsSummaryOut])
async def postings_summary(
    query: Annotated[PostingsSummaryQuery, Query()], ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PostingsSummaryOut]:
    return SuccessResponse(data=await history.get_summary(session, ctx, query))


@router.get("/postings/{posting_id}", response_model=SuccessResponse[PostingDetailOut])
async def get_posting(
    posting_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PostingDetailOut]:
    return SuccessResponse(data=await history.get_posting(session, ctx, posting_id))


@router.post("/postings/{posting_id}/reversal", response_model=SuccessResponse[PostingDetailOut])
async def reverse_posting(
    posting_id: uuid.UUID, payload: ReversalIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PostingDetailOut]:
    """Cancels the whole posting with a justification (write-off decision 59)."""
    return SuccessResponse(data=await reversing.reverse_posting(session, ctx, posting_id, payload))


@router.post("/postings/{posting_id}/overlap-confirmation", response_model=SuccessResponse[PostingDetailOut])
async def confirm_overlap(
    posting_id: uuid.UUID, payload: OverlapConfirmationRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PostingDetailOut]:
    """Declares that postings with days in common are different sales (decisions 216 and 217)."""
    return SuccessResponse(data=await overlaps.confirm_overlap(session, ctx, posting_id, payload))


@router.post("/postings/{posting_id}/value-confirmation", response_model=SuccessResponse[PostingDetailOut])
async def confirm_posting_value(
    posting_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PostingDetailOut]:
    """Says the revenue is right without the products that have no value (Sales 31; decision 237)."""
    return SuccessResponse(data=await value_confirmation.confirm_value(session, ctx, posting_id))


# --- status and rhythm (Sales 09) ---------------------------------------------------------------


@status_router.get("/status", response_model=SuccessResponse[SalesStatusOut])
async def get_sales_status(ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[SalesStatusOut]:
    return SuccessResponse(data=await sales_status.get_status(session, ctx))


@router.get("/settings", response_model=SuccessResponse[SettingsOut])
async def get_settings(ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[SettingsOut]:
    return SuccessResponse(data=await sales_status.get_settings(session, ctx))


@router.patch("/settings", response_model=SuccessResponse[SettingsOut])
async def update_settings(
    payload: SettingsIn, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SettingsOut]:
    return SuccessResponse(data=await sales_status.update_settings(session, ctx, payload))
