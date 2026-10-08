import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import CurrentContext
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.items import (
    CreateItemRequest,
    ItemListOut,
    ItemOut,
    ItemsSummaryOut,
    ListItemsQuery,
    SimilarItemOut,
    SimilarItemsQuery,
)
from src.modules.inventory.services import items

# Reads for every role (cooks without values in R$); writes for admins and stockists (decision 16)
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/items", response_model=PaginatedResponse[ItemListOut])
async def list_items(
    ctx: CurrentContext,
    query: Annotated[ListItemsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ItemListOut]:
    page, total = await items.list_items(session, ctx, query)
    return PaginatedResponse.build(page, total, query)


# Static paths come before any /items/{item_id} route
@router.get("/items/summary", response_model=SuccessResponse[ItemsSummaryOut])
async def get_items_summary(
    ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ItemsSummaryOut]:
    return SuccessResponse(data=await items.get_summary(session, ctx))


@router.get("/items/similar", response_model=SuccessResponse[list[SimilarItemOut]])
async def find_similar_items(
    ctx: CurrentContext,
    query: Annotated[SimilarItemsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[list[SimilarItemOut]]:
    return SuccessResponse(data=await items.find_similar(session, ctx, query))


@router.post("/items", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ItemOut])
async def create_item(
    payload: CreateItemRequest, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(data=await items.create_item(session, ctx, payload))


# --- routes with {item_id}: after every static /items/... path --------------------------------


@router.get("/items/{item_id}", response_model=SuccessResponse[ItemOut])
async def get_item(
    item_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(data=await items.get_item_out(session, ctx, item_id))
