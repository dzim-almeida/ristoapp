"""Separation routes (Inventory 18 §4). Every role reads and writes (decision 64)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import CurrentContext
from src.modules.inventory.schemas.lots import LotOut
from src.modules.inventory.schemas.separations import (
    ExpiredLossRequest,
    ListSeparationsQuery,
    ReturnRequest,
    ReturnResultOut,
    SeparateRequest,
    SeparationGroupOut,
    SeparationResultOut,
    SeparationsSummaryOut,
)
from src.modules.inventory.services import separations

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/separations", response_model=PaginatedResponse[SeparationGroupOut])
async def list_separations(
    ctx: CurrentContext, query: Annotated[ListSeparationsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[SeparationGroupOut]:
    items, total = await separations.list_separations(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/separations/summary", response_model=SuccessResponse[SeparationsSummaryOut])
async def separations_summary(
    ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SeparationsSummaryOut]:
    return SuccessResponse(data=await separations.get_summary(session, ctx))


@router.post("/separations", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[SeparationResultOut])
async def separate(
    payload: SeparateRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SeparationResultOut]:
    return SuccessResponse(data=await separations.separate(session, ctx, payload))


@router.post("/separations/returns", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ReturnResultOut])
async def return_separated(
    payload: ReturnRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ReturnResultOut]:
    return SuccessResponse(data=await separations.return_separated(session, ctx, payload))


@router.post("/separations/expired-losses", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LotOut])
async def register_expired_loss(
    payload: ExpiredLossRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LotOut]:
    return SuccessResponse(data=await separations.register_expired_loss(session, ctx, payload))
