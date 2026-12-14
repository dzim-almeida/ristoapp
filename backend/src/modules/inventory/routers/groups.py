import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.inventory.schemas.groups import (
    CreateGroupRequest,
    GroupCmvRequest,
    GroupDetailOut,
    GroupOptionOut,
    GroupOut,
    LinkGroupCategoryRequest,
    ListGroupsQuery,
    UpdateGroupRequest,
)
from src.modules.inventory.services import groups

# Reads for every role; group writes only for admins (groups decision 15)
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


# --- item groups (Inventory 46) ---------------------------------------------------------------


@router.get("/groups", response_model=PaginatedResponse[GroupOut])
async def list_groups(
    ctx: CurrentContext,
    query: Annotated[ListGroupsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[GroupOut]:
    items, total = await groups.list_groups(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before any /groups/{group_id} route
@router.get("/groups/options", response_model=SuccessResponse[list[GroupOptionOut]])
async def list_group_options(
    ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[GroupOptionOut]]:
    return SuccessResponse(data=await groups.list_group_options(session, ctx))


@router.get("/groups/{group_id}", response_model=SuccessResponse[GroupDetailOut])
async def get_group(
    group_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupDetailOut]:
    return SuccessResponse(data=await groups.get_group_detail(session, ctx, group_id))


@router.post("/groups", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[GroupOut])
async def create_group(
    payload: CreateGroupRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupOut]:
    return SuccessResponse(data=await groups.create_group(session, ctx, payload))


@router.patch("/groups/{group_id}", response_model=SuccessResponse[GroupOut])
async def rename_group(
    group_id: uuid.UUID, payload: UpdateGroupRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupOut]:
    return SuccessResponse(data=await groups.rename_group(session, ctx, group_id, payload))


@router.patch("/groups/{group_id}/cmv", response_model=SuccessResponse[GroupOut])
async def set_group_counts_in_cmv(
    group_id: uuid.UUID, payload: GroupCmvRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupOut]:
    return SuccessResponse(data=await groups.set_counts_in_cmv(session, ctx, group_id, payload))


@router.delete("/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(group_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)) -> Response:
    await groups.delete_group(session, ctx, group_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/groups/{group_id}/categories",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[GroupDetailOut],
)
async def link_group_category(
    group_id: uuid.UUID,
    payload: LinkGroupCategoryRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[GroupDetailOut]:
    return SuccessResponse(data=await groups.link_category(session, ctx, group_id, payload))


@router.delete("/groups/{group_id}/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_group_category(
    group_id: uuid.UUID, category_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await groups.unlink_category(session, ctx, group_id, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
