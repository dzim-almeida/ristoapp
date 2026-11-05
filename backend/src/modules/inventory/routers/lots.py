"""Lot routes (Inventory 17 §4). Every role reads and discards (decision 69); no values in R$."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import CurrentContext
from src.modules.inventory.schemas.lots import ListLotsQuery, LotByCodeQuery, LotListOut, LotOut, LotsSummaryOut
from src.modules.inventory.services import lots

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/lots", response_model=PaginatedResponse[LotListOut])
async def list_lots(
    ctx: CurrentContext, query: Annotated[ListLotsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[LotListOut]:
    items, total = await lots.list_lots(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before /lots/{lot_id}
@router.get("/lots/summary", response_model=SuccessResponse[LotsSummaryOut])
async def lots_summary(ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[LotsSummaryOut]:
    return SuccessResponse(data=await lots.get_summary(session, ctx))


@router.get("/lots/by-code", response_model=SuccessResponse[LotOut])
async def lot_by_code(
    ctx: CurrentContext, query: Annotated[LotByCodeQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LotOut]:
    return SuccessResponse(data=await lots.get_lot_by_code_out(session, ctx, query.code))


@router.get("/lots/{lot_id}", response_model=SuccessResponse[LotOut])
async def get_lot(lot_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[LotOut]:
    return SuccessResponse(data=await lots.get_lot_out(session, ctx, lot_id))


@router.post("/lots/{lot_id}/discard", response_model=SuccessResponse[LotOut])
async def discard_lot(
    lot_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LotOut]:
    return SuccessResponse(data=await lots.discard_lot(session, ctx, lot_id))
