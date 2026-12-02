import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.inventory.public import LabelUseOut, LabelUseRequest
from src.modules.production.schemas.orders import (
    AnyClosedOrderOut,
    AnyOrderOut,
    CancellationRequest,
    CompletionRequest,
    CreatedOrderOut,
    ExpiryAlertOut,
    OrderListOut,
    OrderPreviewOut,
    OrderSelectionRequest,
    OrdersQuery,
    OrdersSummaryOut,
    OrdersSummaryQuery,
)
from src.modules.production.services import closing, expiry_alerts, label_reading, opening, reading

# Every role opens, completes and cancels orders (production decision 17)
router = APIRouter(prefix="/api/v1/production", tags=["production"])

_cancellation = TypeAdapter(CancellationRequest)
_CANCELLATION_TAGS = frozenset({"unused", "loss"})


def cancellation_body(body: Annotated[dict[str, Any], Body()]) -> CancellationRequest:
    """The body discriminated by kind. Pydantic puts the tag in the error path
    ("loss.justification"); the contract names the field alone, the one the screen maps
    (as create_movement_body in the inventory)."""
    try:
        return _cancellation.validate_python(body)
    except ValidationError as exc:
        errors = []
        for error in exc.errors():
            loc = tuple(error["loc"])
            if loc and loc[0] in _CANCELLATION_TAGS:
                loc = loc[1:]
            errors.append({**error, "loc": ("body", *loc)})
        raise RequestValidationError(errors) from None


# Fixed paths before any path with {order_id}


@router.get("/orders", response_model=PaginatedResponse[OrderListOut])
async def list_orders(
    ctx: CurrentContext, query: Annotated[OrdersQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[OrderListOut]:
    orders, total = await reading.list_orders(session, ctx, query)
    return PaginatedResponse.build(orders, total, query)


@router.get("/orders/summary", response_model=SuccessResponse[OrdersSummaryOut])
async def get_summary(
    ctx: CurrentContext, query: Annotated[OrdersSummaryQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[OrdersSummaryOut]:
    return SuccessResponse(data=await reading.get_summary(session, ctx, query))


@router.post("/orders/preview", response_model=SuccessResponse[OrderPreviewOut])
async def preview_orders(
    payload: OrderSelectionRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[OrderPreviewOut]:
    return SuccessResponse(data=await opening.preview_orders(session, ctx, payload))


@router.post("/orders", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[list[CreatedOrderOut]])
async def open_orders(
    payload: OrderSelectionRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[CreatedOrderOut]]:
    return SuccessResponse(data=await opening.open_orders(session, ctx, payload))


@router.get("/orders/{order_id}", response_model=SuccessResponse[AnyOrderOut])
async def get_order(
    order_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AnyOrderOut]:
    return SuccessResponse(data=await reading.get_order_out(session, ctx, order_id))


@router.post("/orders/{order_id}/completion", response_model=SuccessResponse[AnyClosedOrderOut])
async def complete_order(
    order_id: uuid.UUID, payload: CompletionRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AnyClosedOrderOut]:
    return SuccessResponse(data=await closing.complete_order(session, ctx, order_id, payload))


@router.post("/orders/{order_id}/cancellation", response_model=SuccessResponse[AnyClosedOrderOut])
async def cancel_order(
    order_id: uuid.UUID,
    payload: Annotated[CancellationRequest, Depends(cancellation_body)],
    ctx: CurrentContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AnyClosedOrderOut]:
    return SuccessResponse(data=await closing.cancel_order(session, ctx, order_id, payload))


# --- labels read in an order, and the alerts of validity (Production 20) -----------------------


@router.post(
    "/orders/{order_id}/label-uses", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LabelUseOut]
)
async def read_label(
    order_id: uuid.UUID, payload: LabelUseRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelUseOut]:
    return SuccessResponse(data=await label_reading.read_label(session, ctx, order_id, payload))


@router.get("/expiry-alerts", response_model=SuccessResponse[list[ExpiryAlertOut]])
async def list_expiry_alerts(
    ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[ExpiryAlertOut]]:
    return SuccessResponse(data=await expiry_alerts.list_alerts(session, ctx))


@router.post("/expiry-alerts/{use_id}/seen", status_code=status.HTTP_204_NO_CONTENT)
async def mark_expiry_alert_seen(use_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> None:
    await expiry_alerts.mark_seen(session, ctx, use_id)
