import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import CurrentContext
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.history import HistoryEntryOut
from src.modules.inventory.schemas.items import (
    BaseUnitChangeRequest,
    CreateItemRequest,
    ItemCookOut,
    ItemListOut,
    ItemOut,
    ItemsSummaryOut,
    ItemsSummaryQuery,
    ListItemsQuery,
    SimilarItemOut,
    SimilarItemsQuery,
    UpdateItemRequest,
    UpdateItemStatusRequest,
)
from src.modules.inventory.services import history, items

# Reads for every role (cooks without values in R$); writes for admins and stockists (decision 16)
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/items", response_model=PaginatedResponse[ItemListOut | ItemCookOut])
async def list_items(
    ctx: CurrentContext,
    query: Annotated[ListItemsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ItemListOut | ItemCookOut]:
    page, total = await items.list_items(session, ctx, query)
    return PaginatedResponse.build(page, total, query)


# Static paths come before any /items/{item_id} route
@router.get("/items/summary", response_model=SuccessResponse[ItemsSummaryOut])
async def get_items_summary(
    ctx: InventoryWriterContext,  # cooks see no stock (count decision 122)
    query: Annotated[ItemsSummaryQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemsSummaryOut]:
    return SuccessResponse(data=await items.get_summary(session, ctx, query))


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


@router.get("/items/{item_id}", response_model=SuccessResponse[ItemOut | ItemCookOut])
async def get_item(
    item_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ItemOut | ItemCookOut]:
    return SuccessResponse(data=await items.get_item_out(session, ctx, item_id))


@router.patch("/items/{item_id}", response_model=SuccessResponse[ItemOut])
async def update_item(
    item_id: uuid.UUID,
    payload: UpdateItemRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(data=await items.update_item(session, ctx, item_id, payload))


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: uuid.UUID, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await items.delete_item(session, ctx, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/items/{item_id}/history", response_model=PaginatedResponse[HistoryEntryOut])
async def get_item_history(
    item_id: uuid.UUID,
    ctx: InventoryWriterContext,
    params: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[HistoryEntryOut]:
    entries, total = await history.list_history(session, ctx, item_id, params)
    return PaginatedResponse.build(entries, total, params)


@router.patch("/items/{item_id}/status", response_model=SuccessResponse[ItemOut])
async def set_item_status(
    item_id: uuid.UUID,
    payload: UpdateItemStatusRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(data=await items.set_item_status(session, ctx, item_id, payload))


@router.post("/items/{item_id}/base-unit-change", response_model=SuccessResponse[ItemOut])
async def change_base_unit(
    item_id: uuid.UUID,
    payload: BaseUnitChangeRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(data=await items.change_base_unit(session, ctx, item_id, payload))
