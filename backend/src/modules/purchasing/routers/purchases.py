import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.purchasing.dependencies import PurchasingContext
from src.modules.purchasing.schemas.recommendations import RecommendationsOut
from src.modules.purchasing.schemas.purchases import (
    CancelPurchaseRequest,
    ConfirmPurchaseRequest,
    CreatePurchaseRequest,
    ListPurchasesQuery,
    PurchaseItemOptionOut,
    PurchaseItemOptionsQuery,
    PurchaseListOut,
    PurchaseOut,
    PurchasesSummaryOut,
    UpdatePurchaseRequest,
)
from src.modules.purchasing.schemas.price_analysis import PriceAnalysisOut
from src.modules.purchasing.services import price_analysis, purchase_reads, purchases, recommendations

# Admin and stockist (decision 3); the cook gets 403 FORBIDDEN_ROLE on every route
router = APIRouter(prefix="/api/v1/purchasing", tags=["purchasing"])


# Fixed paths before any path with {purchase_id}


@router.get("/purchases", response_model=PaginatedResponse[PurchaseListOut])
async def list_purchases(
    ctx: PurchasingContext, query: Annotated[ListPurchasesQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[PurchaseListOut]:
    items, total = await purchase_reads.list_purchases(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/purchases/summary", response_model=SuccessResponse[PurchasesSummaryOut])
async def get_summary(ctx: PurchasingContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[PurchasesSummaryOut]:
    return SuccessResponse(data=await purchase_reads.get_summary(session, ctx))


@router.get("/purchases/item-options", response_model=SuccessResponse[list[PurchaseItemOptionOut]])
async def list_item_options(
    ctx: PurchasingContext, query: Annotated[PurchaseItemOptionsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[PurchaseItemOptionOut]]:
    return SuccessResponse(data=await purchase_reads.list_item_options(session, ctx, query))


@router.get("/purchases/recommendations", response_model=SuccessResponse[RecommendationsOut])
async def list_recommendations(
    ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecommendationsOut]:
    return SuccessResponse(data=await recommendations.list_recommendations(session, ctx))


@router.post("/purchases", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[PurchaseOut])
async def create_purchase(
    payload: CreatePurchaseRequest, ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await purchases.create_purchase(session, ctx, payload))


@router.get("/purchases/{purchase_id}", response_model=SuccessResponse[PurchaseOut])
async def get_purchase(
    purchase_id: uuid.UUID, ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await purchase_reads.get_purchase_out(session, ctx, purchase_id))


@router.get("/purchases/{purchase_id}/price-analysis", response_model=SuccessResponse[PriceAnalysisOut])
async def get_price_analysis(
    purchase_id: uuid.UUID, ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[PriceAnalysisOut]:
    return SuccessResponse(data=await price_analysis.get_price_analysis(session, ctx, purchase_id))


@router.patch("/purchases/{purchase_id}", response_model=SuccessResponse[PurchaseOut])
async def update_purchase(
    purchase_id: uuid.UUID,
    payload: UpdatePurchaseRequest,
    ctx: PurchasingContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await purchases.update_purchase(session, ctx, purchase_id, payload))


@router.post("/purchases/{purchase_id}/confirm", response_model=SuccessResponse[PurchaseOut])
async def confirm_purchase(
    purchase_id: uuid.UUID,
    payload: ConfirmPurchaseRequest,
    ctx: PurchasingContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await purchases.confirm_purchase(session, ctx, purchase_id, payload))


@router.post("/purchases/{purchase_id}/cancel", response_model=SuccessResponse[PurchaseOut])
async def cancel_purchase(
    purchase_id: uuid.UUID,
    payload: CancelPurchaseRequest,
    ctx: PurchasingContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await purchases.cancel_purchase(session, ctx, purchase_id, payload))


@router.delete("/purchases/{purchase_id}", status_code=status.HTTP_204_NO_CONTENT)
async def discard_purchase(
    purchase_id: uuid.UUID, ctx: PurchasingContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await purchases.discard_purchase(session, ctx, purchase_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
