"""Lot routes (Inventory 17 §4). Every role reads; only admin and stockist write (Inventory 39, count
decision 159); a typed lot code (`/lots/by-code`) is the admin's (decision 168, Inventory 42); no values in R$."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.lots import (
    AnyLotListOut,
    AnyLotOut,
    DiscardRequest,
    ListLotsQuery,
    LotByCodeQuery,
    LotLossRequest,
    LotsSummaryOut,
)
from src.modules.inventory.schemas.labels import LabelPrintRequest, LotInputOut, LotLabelsOut, LotMovementOut
from src.modules.inventory.services import labels, lots

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/lots", response_model=PaginatedResponse[AnyLotListOut])
async def list_lots(
    ctx: CurrentContext, query: Annotated[ListLotsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[AnyLotListOut]:
    items, total = await lots.list_lots(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before /lots/{lot_id}
@router.get("/lots/summary", response_model=SuccessResponse[LotsSummaryOut])
async def lots_summary(ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[LotsSummaryOut]:
    return SuccessResponse(data=await lots.get_summary(session, ctx))


@router.get("/lots/by-code", response_model=SuccessResponse[AnyLotOut])
async def lot_by_code(
    ctx: AdminContext, query: Annotated[LotByCodeQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AnyLotOut]:
    return SuccessResponse(data=await lots.get_lot_by_code_out(session, ctx, query.code))


@router.get("/lots/{lot_id}", response_model=SuccessResponse[AnyLotOut])
async def get_lot(lot_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[AnyLotOut]:
    return SuccessResponse(data=await lots.get_lot_out(session, ctx, lot_id))


@router.post("/lots/{lot_id}/discard", response_model=SuccessResponse[AnyLotOut])
async def discard_lot(
    lot_id: uuid.UUID, payload: DiscardRequest, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AnyLotOut]:
    return SuccessResponse(data=await lots.discard_lot(session, ctx, lot_id, payload))


@router.post("/lots/{lot_id}/losses", response_model=SuccessResponse[AnyLotOut])
async def register_lot_loss(
    lot_id: uuid.UUID, payload: LotLossRequest, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AnyLotOut]:
    return SuccessResponse(data=await lots.register_lot_loss(session, ctx, lot_id, payload))


# --- labels, prints, history and origin (Inventory 19) ------------------------------------------


@router.get("/lots/{lot_id}/labels", response_model=SuccessResponse[LotLabelsOut])
async def lot_labels(lot_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[LotLabelsOut]:
    return SuccessResponse(data=await labels.get_lot_labels(session, ctx, lot_id))


@router.post("/lots/{lot_id}/label-prints", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LotLabelsOut])
async def register_label_prints(
    lot_id: uuid.UUID, payload: LabelPrintRequest, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LotLabelsOut]:
    return SuccessResponse(data=await labels.register_label_prints(session, ctx, lot_id, payload))


@router.get("/lots/{lot_id}/movements", response_model=PaginatedResponse[LotMovementOut])
async def lot_movements(
    lot_id: uuid.UUID,
    ctx: InventoryWriterContext,  # the balance after each line (Inventory 33 D1)
    query: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[LotMovementOut]:
    items, total = await labels.list_lot_movements(session, ctx, lot_id, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/lots/{lot_id}/inputs", response_model=SuccessResponse[list[LotInputOut]])
async def lot_inputs(lot_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[list[LotInputOut]]:
    return SuccessResponse(data=await labels.list_lot_inputs(session, ctx, lot_id))
