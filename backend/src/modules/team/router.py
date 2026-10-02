import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.team import service
from src.modules.team.schema import (
    CheckEmailOut,
    CheckEmailRequest,
    CreatedMemberOut,
    CreateMemberRequest,
    IssuedPasswordOut,
    ListMembersQuery,
    TeamMemberOut,
    TeamSummaryOut,
    UpdateProfileRequest,
    UpdateRoleRequest,
    UpdateStatusRequest,
)

# Every route is for admins of the token's company (AdminContext)
router = APIRouter(prefix="/api/v1/team", tags=["team"])


@router.get("/members", response_model=PaginatedResponse[TeamMemberOut])
async def list_members(
    ctx: AdminContext,
    query: Annotated[ListMembersQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[TeamMemberOut]:
    items, total = await service.list_members(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before any /members/{member_id} route (Team 03)
@router.get("/members/summary", response_model=SuccessResponse[TeamSummaryOut])
async def get_summary(
    ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[TeamSummaryOut]:
    return SuccessResponse(data=await service.get_summary(session, ctx))


# POST with the e-mail in the body: it stays out of URLs and access logs (decision 7)
@router.post("/members/check-email", response_model=SuccessResponse[CheckEmailOut])
async def check_email(
    data: CheckEmailRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CheckEmailOut]:
    return SuccessResponse(data=await service.check_email(session, ctx, data))


@router.post(
    "/members",
    response_model=SuccessResponse[CreatedMemberOut],
    status_code=status.HTTP_201_CREATED,
)
async def create_member(
    data: CreateMemberRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CreatedMemberOut]:
    return SuccessResponse(data=await service.create_member(session, ctx, data))


# --- routes with {member_id}: after every static /members/... path ---------------------------


@router.patch("/members/{member_id}/role", response_model=SuccessResponse[TeamMemberOut])
async def change_role(
    member_id: uuid.UUID,
    data: UpdateRoleRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[TeamMemberOut]:
    return SuccessResponse(data=await service.change_role(session, ctx, member_id, data))


@router.patch("/members/{member_id}/status", response_model=SuccessResponse[TeamMemberOut])
async def change_status(
    member_id: uuid.UUID,
    data: UpdateStatusRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[TeamMemberOut]:
    return SuccessResponse(data=await service.change_status(session, ctx, member_id, data))


@router.patch("/members/{member_id}", response_model=SuccessResponse[TeamMemberOut])
async def update_profile(
    member_id: uuid.UUID,
    data: UpdateProfileRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[TeamMemberOut]:
    return SuccessResponse(data=await service.update_profile(session, ctx, member_id, data))


@router.post(
    "/members/{member_id}/temporary-password", response_model=SuccessResponse[IssuedPasswordOut]
)
async def reset_password(
    member_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[IssuedPasswordOut]:
    return SuccessResponse(data=await service.reset_password(session, ctx, member_id))


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    member_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await service.delete_member(session, ctx, member_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
