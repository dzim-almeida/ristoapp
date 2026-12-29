"""Reading a label and reversing a reading (Inventory 30 and 38). Reads: every role, by what the QR carries;
a typed code: admin only (decision 168, Inventory 42); the app reading: admin and stockist (159); the
reversal: admin. No balance and no R$ in any answer (count decision 122)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext, CompanyRole, CurrentContext
from src.modules.inventory import errors
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.label_uses import (
    LabelInfoOut,
    LabelQuery,
    LabelUseOut,
    LabelUseRequest,
    LabelUseReversalRequest,
)
from src.modules.inventory.services import label_uses

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/labels/by-code", response_model=SuccessResponse[LabelInfoOut])
async def get_label(
    ctx: CurrentContext, query: Annotated[LabelQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelInfoOut]:
    """Opening a label never writes anything off (decision 141). The typed code is the admin's (168): the
    guard is here, not in the service, because the device mirror route shares the service."""
    if query.code is not None and ctx.role != CompanyRole.ADMIN:
        raise errors.typed_code_admin_only()
    return SuccessResponse(data=await label_uses.get_label(session, ctx, query))


@router.post("/label-uses", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LabelUseOut])
async def register_label_use(
    payload: LabelUseRequest, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelUseOut]:
    return SuccessResponse(data=await label_uses.register_label_use(session, ctx, payload))


@router.post(
    "/label-uses/{use_id}/reversal", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[LabelUseOut]
)
async def reverse_label_use(
    use_id: uuid.UUID, payload: LabelUseReversalRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[LabelUseOut]:
    return SuccessResponse(data=await label_uses.reverse_label_use(session, ctx, use_id, payload))


@router.get("/lots/{lot_id}/label-uses", response_model=PaginatedResponse[LabelUseOut])
async def list_lot_uses(
    lot_id: uuid.UUID,
    ctx: CurrentContext,
    query: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[LabelUseOut]:
    uses, total = await label_uses.list_lot_uses(session, ctx, lot_id, query)
    return PaginatedResponse.build(uses, total, query)
