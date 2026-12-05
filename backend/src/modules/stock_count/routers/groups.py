"""Routes of the groups (Stock-Count 02 §4). Reads: admin and stockist; writes: admin."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.stock_count.dependencies import StockCountMemberContext, member_dependency
from src.modules.stock_count.schemas.groups import (
    CreateGroupRequest,
    GroupListOut,
    GroupOptionOut,
    GroupOut,
    GroupStatusRequest,
    ListGroupsQuery,
    UpdateGroupRequest,
)
from src.modules.stock_count.services import groups

router = APIRouter(prefix="/api/v1/stock-count/groups", tags=["stock-count"], dependencies=[member_dependency])


@router.get("", response_model=PaginatedResponse[GroupListOut])
async def list_groups(
    ctx: StockCountMemberContext,
    query: Annotated[ListGroupsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[GroupListOut]:
    items, total = await groups.list_groups(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before /groups/{group_id}
@router.get("/options", response_model=SuccessResponse[list[GroupOptionOut]])
async def list_group_options(
    ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[GroupOptionOut]]:
    return SuccessResponse(data=await groups.list_options(session, ctx))


@router.get("/{group_id}", response_model=SuccessResponse[GroupOut])
async def get_group(
    group_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupOut]:
    return SuccessResponse(data=await groups.get_group(session, ctx, group_id))


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[GroupOut])
async def create_group(
    body: CreateGroupRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupOut]:
    return SuccessResponse(data=await groups.create_group(session, ctx, body))


@router.patch("/{group_id}", response_model=SuccessResponse[GroupOut])
async def update_group(
    group_id: uuid.UUID, body: UpdateGroupRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupOut]:
    return SuccessResponse(data=await groups.update_group(session, ctx, group_id, body))


@router.patch("/{group_id}/status", response_model=SuccessResponse[GroupOut])
async def set_group_status(
    group_id: uuid.UUID, body: GroupStatusRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[GroupOut]:
    return SuccessResponse(data=await groups.set_status(session, ctx, group_id, body))
