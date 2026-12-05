"""Reading, returning and labelling the leftover of a label (Inventory 30 §4). Every role; no balance
and no R$ in any answer (count decision 122)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import CurrentContext
from src.modules.inventory.schemas.label_uses import (
    LabelInfoOut,
    LabelLeftoverOut,
    LabelLeftoverRequest,
    LabelQuery,
    LabelReturnOut,
    LabelReturnRequest,
    LabelUseOut,
    LabelUseRequest,
)
from src.modules.inventory.services import label_uses

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/labels/by-code", response_model=SuccessResponse[LabelInfoOut])
async def get_label(
    ctx: CurrentContext, query: Annotated[LabelQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelInfoOut]:
    """Opening a label never writes anything off (decision 141)."""
    return SuccessResponse(data=await label_uses.get_label(session, ctx, query))


@router.post("/label-uses", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LabelUseOut])
async def register_label_use(
    payload: LabelUseRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelUseOut]:
    return SuccessResponse(data=await label_uses.register_label_use(session, ctx, payload))


@router.post(
    "/label-uses/{use_id}/return", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LabelReturnOut]
)
async def return_label(
    use_id: uuid.UUID, payload: LabelReturnRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelReturnOut]:
    return SuccessResponse(data=await label_uses.return_label(session, ctx, use_id, payload))


@router.post(
    "/label-uses/{use_id}/leftover",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[LabelLeftoverOut],
)
async def label_leftover(
    use_id: uuid.UUID, payload: LabelLeftoverRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelLeftoverOut]:
    return SuccessResponse(data=await label_uses.label_leftover(session, ctx, use_id, payload))


@router.get("/lots/{lot_id}/label-uses", response_model=PaginatedResponse[LabelUseOut])
async def list_lot_uses(
    lot_id: uuid.UUID,
    ctx: CurrentContext,
    query: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[LabelUseOut]:
    uses, total = await label_uses.list_lot_uses(session, ctx, lot_id, query)
    return PaginatedResponse.build(uses, total, query)
