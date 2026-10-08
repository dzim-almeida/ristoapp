import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.inventory.schemas.categories import (
    CategoryOptionOut,
    CategoryOut,
    CreateCategoryRequest,
    ListCategoriesQuery,
    SuggestedCategoriesOut,
    UpdateCategoryRequest,
    UpdateCategoryStatusRequest,
)
from src.modules.inventory.services import categories

# Reads for every role; category writes only for admins (decision 16)
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


# --- categories (Inventory 01) ----------------------------------------------------------------


@router.get("/categories", response_model=PaginatedResponse[CategoryOut])
async def list_categories(
    ctx: CurrentContext,
    query: Annotated[ListCategoriesQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[CategoryOut]:
    items, total = await categories.list_categories(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before any /categories/{category_id} route
@router.get("/categories/options", response_model=SuccessResponse[list[CategoryOptionOut]])
async def list_category_options(
    ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[CategoryOptionOut]]:
    return SuccessResponse(data=await categories.list_category_options(session, ctx))


@router.post(
    "/categories", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[CategoryOut]
)
async def create_category(
    payload: CreateCategoryRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[CategoryOut]:
    return SuccessResponse(data=await categories.create_category(session, ctx, payload))


# 200, not 201: the action may create nothing
@router.post("/categories/suggested", response_model=SuccessResponse[SuggestedCategoriesOut])
async def create_suggested_categories(
    ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SuggestedCategoriesOut]:
    return SuccessResponse(data=await categories.create_suggested_categories(session, ctx))


@router.patch("/categories/{category_id}", response_model=SuccessResponse[CategoryOut])
async def rename_category(
    category_id: uuid.UUID,
    payload: UpdateCategoryRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[CategoryOut]:
    return SuccessResponse(data=await categories.rename_category(session, ctx, category_id, payload))


@router.patch("/categories/{category_id}/status", response_model=SuccessResponse[CategoryOut])
async def set_category_status(
    category_id: uuid.UUID,
    payload: UpdateCategoryStatusRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[CategoryOut]:
    return SuccessResponse(data=await categories.set_category_status(session, ctx, category_id, payload))


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await categories.delete_category(session, ctx, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
