"""Routes of the stock movements (Transactions 02 to 04): admins and stockists only
(decisions 18 and 32); reversals by admins only (decision 8)."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.inventory import errors
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.movements import (
    ListMovementsQuery,
    MovementOut,
    MovementsSummaryOut,
    MovementsSummaryQuery,
    PurchaseRequest,
    ReversalRequest,
)
from src.modules.inventory.services import movements

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])

def purchase_body(body: Annotated[dict[str, Any], Body()]) -> PurchaseRequest:
    """Only the Entrada is made by hand (count decision 102): another known type is refused whatever
    else the body has, and everything else is the ordinary validation."""
    if body.get("movement_type") in {"production_use", "waste", "stock_adjustment"}:
        raise errors.manual_movement_not_allowed()
    try:
        return PurchaseRequest.model_validate(body)
    except ValidationError as exc:
        raise RequestValidationError([{**error, "loc": ("body", *error["loc"])} for error in exc.errors()]) from None


# Fixed paths before any path with {movement_id}
@router.get("/movements/summary", response_model=SuccessResponse[MovementsSummaryOut])
async def get_summary(
    ctx: InventoryWriterContext,
    query: Annotated[MovementsSummaryQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[MovementsSummaryOut]:
    return SuccessResponse(data=await movements.get_summary(session, ctx, query))


@router.get("/movements", response_model=PaginatedResponse[MovementOut])
async def list_movements(
    ctx: InventoryWriterContext,
    query: Annotated[ListMovementsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[MovementOut]:
    page, total = await movements.list_movements(session, ctx, query)
    return PaginatedResponse.build(page, total, query)


@router.post("/movements", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[MovementOut])
async def create_movement(
    ctx: InventoryWriterContext,  # before the body: the role is refused first
    payload: Annotated[PurchaseRequest, Depends(purchase_body)],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[MovementOut]:
    return SuccessResponse(data=await movements.create_purchase(session, ctx, payload))


# Only admins reverse, with their own password (decisions 8 and 9)
@router.post(
    "/movements/{movement_id}/reversal",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[MovementOut],
)
async def reverse_movement(
    movement_id: uuid.UUID,
    payload: ReversalRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[MovementOut]:
    return SuccessResponse(data=await movements.reverse_movement(session, ctx, movement_id, payload))
