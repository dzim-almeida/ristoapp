import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.purchasing.dependencies import PurchasingContext
from src.modules.purchasing.schemas.purchase_lists import (
    CreatePurchaseListRequest,
    ListPurchaseListsQuery,
    PurchaseListDetailOut,
    PurchaseListRowOut,
    UpdatePurchaseListRequest,
)
from src.modules.purchasing.services import purchase_list_reads, purchase_lists

# Admin and stockist (decision 3); the cook gets 403 FORBIDDEN_ROLE on every route
router = APIRouter(prefix="/api/v1/purchasing", tags=["purchasing"])


@router.get("/purchase-lists", response_model=PaginatedResponse[PurchaseListRowOut])
async def list_purchase_lists(
    ctx: PurchasingContext, query: Annotated[ListPurchaseListsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[PurchaseListRowOut]:
    items, total = await purchase_list_reads.list_purchase_lists(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.post("/purchase-lists", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[PurchaseListDetailOut])
async def create_purchase_list(
    payload: CreatePurchaseListRequest, ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PurchaseListDetailOut]:
    return SuccessResponse(data=await purchase_lists.create_purchase_list(session, ctx, payload))


@router.get("/purchase-lists/{list_id}", response_model=SuccessResponse[PurchaseListDetailOut])
async def get_purchase_list(
    list_id: uuid.UUID, ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PurchaseListDetailOut]:
    return SuccessResponse(data=await purchase_list_reads.get_purchase_list_out(session, ctx, list_id))


@router.patch("/purchase-lists/{list_id}", response_model=SuccessResponse[PurchaseListDetailOut])
async def update_purchase_list(
    list_id: uuid.UUID,
    payload: UpdatePurchaseListRequest,
    ctx: PurchasingContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseListDetailOut]:
    return SuccessResponse(data=await purchase_lists.update_purchase_list(session, ctx, list_id, payload))


@router.delete("/purchase-lists/{list_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_purchase_list(
    list_id: uuid.UUID, ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await purchase_lists.delete_purchase_list(session, ctx, list_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
