"""Routes of the count items and of the submission (Stock-Count 05 §4). `{item_id}` is the count
item (stock_count_items.id), not the inventory item."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.stock_count.dependencies import StockCountMemberContext, member_dependency
from src.modules.stock_count.schemas.executions import ExecutionOut
from src.modules.stock_count.schemas.items import (
    ExcludeItemRequest,
    ItemOpenOut,
    ItemOut,
    ListItemsQuery,
    SaveMeasurementsRequest,
)
from src.modules.stock_count.services import measurements

router = APIRouter(prefix="/api/v1/stock-count/executions", tags=["stock-count"], dependencies=[member_dependency])

# The server picks the schema: ItemOpenOut only in an open count being measured (decision 8)
AnyItemOut = ItemOpenOut | ItemOut


@router.get("/{execution_id}/items", response_model=PaginatedResponse[AnyItemOut])
async def list_items(
    execution_id: uuid.UUID,
    ctx: StockCountMemberContext,
    query: Annotated[ListItemsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[AnyItemOut]:
    items, total = await measurements.list_items(session, ctx, execution_id, query)
    return PaginatedResponse.build(items, total, query)


@router.post("/{execution_id}/submit", response_model=SuccessResponse[ExecutionOut])
async def submit_execution(
    execution_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    return SuccessResponse(data=await measurements.submit(session, ctx, execution_id))


@router.get("/{execution_id}/items/{item_id}", response_model=SuccessResponse[AnyItemOut])
async def get_item(
    execution_id: uuid.UUID, item_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AnyItemOut]:
    return SuccessResponse(data=await measurements.get_item(session, ctx, execution_id, item_id))


@router.patch("/{execution_id}/items/{item_id}", response_model=SuccessResponse[AnyItemOut])
async def save_measurements(
    execution_id: uuid.UUID,
    item_id: uuid.UUID,
    body: SaveMeasurementsRequest,
    ctx: StockCountMemberContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AnyItemOut]:
    return SuccessResponse(data=await measurements.save_measurements(session, ctx, execution_id, item_id, body))


@router.post("/{execution_id}/items/{item_id}/exclude", response_model=SuccessResponse[AnyItemOut])
async def exclude_item(
    execution_id: uuid.UUID,
    item_id: uuid.UUID,
    body: ExcludeItemRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AnyItemOut]:
    return SuccessResponse(data=await measurements.exclude_item(session, ctx, execution_id, item_id, body))
