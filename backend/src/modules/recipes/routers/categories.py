import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.recipes.schemas.categories import (
    CreateRecipeCategoryRequest,
    LinkRecipeCategoryGroupRequest,
    ListRecipeCategoriesQuery,
    RecipeCategoryOptionOut,
    RecipeCategoryOptionsQuery,
    RecipeCategoryOut,
    SuggestedRecipeCategoriesOut,
    UpdateRecipeCategoryRequest,
    UpdateRecipeCategoryStatusRequest,
)
from src.modules.recipes.database.model import RecipeGroup
from src.modules.recipes.services import categories

# Reads for every role; category writes only for admins (tech-spec decision 31)
router = APIRouter(prefix="/api/v1/recipes", tags=["recipes"])


# --- categories (Tech-spec 01) ----------------------------------------------------------------


@router.get("/categories", response_model=PaginatedResponse[RecipeCategoryOut])
async def list_categories(
    ctx: CurrentContext,
    query: Annotated[ListRecipeCategoriesQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[RecipeCategoryOut]:
    items, total = await categories.list_categories(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


# Static paths come before any /categories/{category_id} route
@router.get("/categories/options", response_model=SuccessResponse[list[RecipeCategoryOptionOut]])
async def list_category_options(
    ctx: CurrentContext,
    query: Annotated[RecipeCategoryOptionsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[list[RecipeCategoryOptionOut]]:
    return SuccessResponse(data=await categories.list_category_options(session, ctx, query))


@router.post(
    "/categories", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[RecipeCategoryOut]
)
async def create_category(
    payload: CreateRecipeCategoryRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeCategoryOut]:
    return SuccessResponse(data=await categories.create_category(session, ctx, payload))


# 200, not 201: the action may create nothing
@router.post("/categories/suggested", response_model=SuccessResponse[SuggestedRecipeCategoriesOut])
async def create_suggested_categories(
    ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SuggestedRecipeCategoriesOut]:
    return SuccessResponse(data=await categories.create_suggested_categories(session, ctx))


@router.patch("/categories/{category_id}", response_model=SuccessResponse[RecipeCategoryOut])
async def rename_category(
    category_id: uuid.UUID,
    payload: UpdateRecipeCategoryRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipeCategoryOut]:
    return SuccessResponse(data=await categories.rename_category(session, ctx, category_id, payload))


@router.patch("/categories/{category_id}/status", response_model=SuccessResponse[RecipeCategoryOut])
async def set_category_status(
    category_id: uuid.UUID,
    payload: UpdateRecipeCategoryStatusRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipeCategoryOut]:
    return SuccessResponse(data=await categories.set_category_status(session, ctx, category_id, payload))


@router.post(
    "/categories/{category_id}/groups",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[RecipeCategoryOut],
)
async def link_category_group(
    category_id: uuid.UUID,
    payload: LinkRecipeCategoryGroupRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipeCategoryOut]:
    return SuccessResponse(data=await categories.link_category(session, ctx, category_id, payload))


@router.delete("/categories/{category_id}/groups/{group}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_category_group(
    category_id: uuid.UUID, group: RecipeGroup, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await categories.unlink_category(session, ctx, category_id, group)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await categories.delete_category(session, ctx, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
