"""Conservation mode routes (Inventory 16 §4). Reads for every role; writes only for admins (D2)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.inventory.schemas.conservation_modes import (
    ConservationModeOptionOut,
    ConservationModeOut,
    CreateConservationModeRequest,
    ListConservationModesQuery,
    SuggestedConservationModesOut,
    UpdateConservationModeRequest,
    UpdateConservationModeStatusRequest,
)
from src.modules.inventory.services import conservation_modes

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/conservation-modes", response_model=PaginatedResponse[ConservationModeOut])
async def list_conservation_modes(
    ctx: CurrentContext,
    query: Annotated[ListConservationModesQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ConservationModeOut]:
    items, total = await conservation_modes.list_conservation_modes(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before any /conservation-modes/{mode_id} route
@router.get("/conservation-modes/options", response_model=SuccessResponse[list[ConservationModeOptionOut]])
async def list_conservation_mode_options(
    ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[ConservationModeOptionOut]]:
    return SuccessResponse(data=await conservation_modes.list_conservation_mode_options(session, ctx))


@router.post(
    "/conservation-modes", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ConservationModeOut]
)
async def create_conservation_mode(
    payload: CreateConservationModeRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ConservationModeOut]:
    return SuccessResponse(data=await conservation_modes.create_conservation_mode(session, ctx, payload))


# 200, not 201: the action may create nothing
@router.post("/conservation-modes/suggested", response_model=SuccessResponse[SuggestedConservationModesOut])
async def create_suggested_conservation_modes(
    ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SuggestedConservationModesOut]:
    return SuccessResponse(data=await conservation_modes.create_suggested_conservation_modes(session, ctx))


@router.patch("/conservation-modes/{mode_id}", response_model=SuccessResponse[ConservationModeOut])
async def update_conservation_mode(
    mode_id: uuid.UUID,
    payload: UpdateConservationModeRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ConservationModeOut]:
    return SuccessResponse(data=await conservation_modes.update_conservation_mode(session, ctx, mode_id, payload))


@router.patch("/conservation-modes/{mode_id}/status", response_model=SuccessResponse[ConservationModeOut])
async def set_conservation_mode_status(
    mode_id: uuid.UUID,
    payload: UpdateConservationModeStatusRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ConservationModeOut]:
    return SuccessResponse(
        data=await conservation_modes.set_conservation_mode_status(session, ctx, mode_id, payload)
    )


@router.delete("/conservation-modes/{mode_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conservation_mode(
    mode_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await conservation_modes.delete_conservation_mode(session, ctx, mode_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
