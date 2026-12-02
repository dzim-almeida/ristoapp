"""Routes of the declared losses (Inventory 29 §4): everyone declares; admins and stockists list."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import CurrentContext
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.declared_losses import (
    DeclaredLossAdminOut,
    DeclaredLossOut,
    DeclareLossRequest,
    ListLossesQuery,
    UpdateLossRequest,
)
from src.modules.inventory.services import declared_losses

router = APIRouter(prefix="/api/v1/inventory/declared-losses", tags=["inventory"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[DeclaredLossOut])
async def declare_loss(
    payload: DeclareLossRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[DeclaredLossOut]:
    return SuccessResponse(data=await declared_losses.register_declared_loss(session, ctx, payload))


@router.get("", response_model=PaginatedResponse[DeclaredLossAdminOut | DeclaredLossOut])
async def list_losses(
    ctx: InventoryWriterContext, query: Annotated[ListLossesQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[DeclaredLossAdminOut | DeclaredLossOut]:
    page, total = await declared_losses.list_losses(session, ctx, query)
    return PaginatedResponse.build(page, total, query)


@router.patch("/{loss_id}", response_model=SuccessResponse[DeclaredLossOut])
async def update_loss(
    loss_id: uuid.UUID, payload: UpdateLossRequest, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[DeclaredLossOut]:
    return SuccessResponse(data=await declared_losses.update_declared_loss(session, ctx, loss_id, payload))


@router.delete("/{loss_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_loss(loss_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)) -> None:
    await declared_losses.cancel_declared_loss(session, ctx, loss_id)
