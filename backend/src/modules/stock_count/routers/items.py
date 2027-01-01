"""Routes of the count items and of the submission (Stock-Count 05 §4). `{item_id}` is the count
item (stock_count_items.id), not the inventory item."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.stock_count.dependencies import (
    StockCountCardContext,
    StockCountMemberContext,
    card_dependency,
)
from src.modules.stock_count.schemas.executions import (
    AssignCardRequest,
    CookExecutionOut,
    ExecutionOut,
    FinalizeRequest,
    SalesDayRequest,
)
from src.modules.stock_count.schemas.items import (
    CountLabelOut,
    CountLabelReadOut,
    CookItemOut,
    CountLabelRequest,
    ExcludeItemRequest,
    ItemOpenOut,
    ItemOut,
    ListItemsQuery,
    SaveMeasurementsRequest,
)
from src.modules.inventory.public import LotListOut
from src.modules.stock_count.schemas.results import BatchRecountRequest, RecountRequest, RoundOut
from src.modules.stock_count.services import cards, count_labels, measurements, recount, review, sales_day

router = APIRouter(prefix="/api/v1/stock-count/executions", tags=["stock-count"], dependencies=[card_dependency])

# The server picks the schema: ItemOpenOut only in an open count being measured (decision 8), CookItemOut
# always for the cook (decision 190). The router takes the cook; each route that is not his keeps its own
# context, which refuses him with FORBIDDEN_ROLE.
AnyItemOut = ItemOpenOut | ItemOut | CookItemOut


@router.get("/{execution_id}/items", response_model=PaginatedResponse[AnyItemOut])
async def list_items(
    execution_id: uuid.UUID,
    ctx: StockCountCardContext,
    query: Annotated[ListItemsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[AnyItemOut]:
    items, total = await measurements.list_items(session, ctx, execution_id, query)
    return PaginatedResponse.build(items, total, query)


@router.post("/{execution_id}/submit", response_model=SuccessResponse[ExecutionOut])
async def submit_execution(
    execution_id: uuid.UUID,
    ctx: AdminContext,
    body: FinalizeRequest | None = None,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ExecutionOut]:
    """The admin's finalization (decision 193): every card submitted, then the count goes to validation.
    A closing may bring its last day of sales (sales decision 205)."""
    return SuccessResponse(data=await measurements.submit(session, ctx, execution_id, body))


@router.patch("/{execution_id}/sales-day", response_model=SuccessResponse[ExecutionOut])
async def set_sales_day(
    execution_id: uuid.UUID, body: SalesDayRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut]:
    """Confirms or corrects the last day of sales of a finalized closing (sales decision 210)."""
    return SuccessResponse(data=await sales_day.set_sales_day(session, ctx, execution_id, body))


@router.post("/{execution_id}/cards/{card_id}/submit", response_model=SuccessResponse[ExecutionOut | CookExecutionOut])
async def submit_card(
    execution_id: uuid.UUID, card_id: uuid.UUID, ctx: StockCountCardContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut | CookExecutionOut]:
    """Send one card (decision 194): its responsible, or an admin in his place (196)."""
    return SuccessResponse(data=await cards.submit_card(session, ctx, execution_id, card_id))


@router.post("/{execution_id}/cards/{card_id}/reopen", response_model=SuccessResponse[ExecutionOut | CookExecutionOut])
async def reopen_card(
    execution_id: uuid.UUID, card_id: uuid.UUID, ctx: StockCountCardContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ExecutionOut | CookExecutionOut]:
    """The responsible (or the admin) takes a submitted card back while the count is not finalized."""
    return SuccessResponse(data=await cards.reopen_card(session, ctx, execution_id, card_id))


@router.post("/{execution_id}/cards/{card_id}/assign", response_model=SuccessResponse[ExecutionOut])
async def assign_card(
    execution_id: uuid.UUID,
    card_id: uuid.UUID,
    body: AssignCardRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ExecutionOut]:
    """Give the card to another responsible, or take it (decision 196)."""
    return SuccessResponse(data=await cards.assign_card(session, ctx, execution_id, card_id, body))


@router.get("/{execution_id}/items/{item_id}", response_model=SuccessResponse[AnyItemOut])
async def get_item(
    execution_id: uuid.UUID, item_id: uuid.UUID, ctx: StockCountCardContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[AnyItemOut]:
    return SuccessResponse(data=await measurements.get_item(session, ctx, execution_id, item_id))


@router.patch("/{execution_id}/items/{item_id}", response_model=SuccessResponse[AnyItemOut])
async def save_measurements(
    execution_id: uuid.UUID,
    item_id: uuid.UUID,
    body: SaveMeasurementsRequest,
    ctx: StockCountCardContext,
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


# --- labels (Stock-Count 15) ------------------------------------------------------------------


@router.get("/{execution_id}/items/{item_id}/labels", response_model=SuccessResponse[list[CountLabelOut]])
async def list_item_labels(
    execution_id: uuid.UUID, item_id: uuid.UUID, ctx: StockCountCardContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[CountLabelOut]]:
    return SuccessResponse(data=await count_labels.list_labels(session, ctx, execution_id, item_id))


@router.post(
    "/{execution_id}/labels",
    response_model=SuccessResponse[CountLabelReadOut],
    status_code=status.HTTP_201_CREATED,
)
async def read_label(
    execution_id: uuid.UUID,
    body: CountLabelRequest,
    ctx: StockCountCardContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[CountLabelReadOut]:
    """One reading for the whole count: the label finds its item (Stock-Count 15, revision 1)."""
    return SuccessResponse(data=await count_labels.read_label(session, ctx, execution_id, body))


@router.delete("/{execution_id}/items/{item_id}/labels/{portion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def undo_item_label(
    execution_id: uuid.UUID,
    item_id: uuid.UUID,
    portion_id: uuid.UUID,
    ctx: StockCountCardContext,
    session: AsyncSession = Depends(get_db),
) -> None:
    await count_labels.undo_label(session, ctx, execution_id, item_id, portion_id)


# --- lots, rounds and recount (Stock-Count 06) ------------------------------------------------


@router.get("/{execution_id}/items/{item_id}/lots", response_model=SuccessResponse[list[LotListOut]])
async def list_item_lots(
    execution_id: uuid.UUID, item_id: uuid.UUID, ctx: StockCountMemberContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[LotListOut]]:
    return SuccessResponse(data=await review.list_lots(session, ctx, execution_id, item_id))


@router.get("/{execution_id}/items/{item_id}/rounds", response_model=SuccessResponse[list[RoundOut]])
async def list_item_rounds(
    execution_id: uuid.UUID, item_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[RoundOut]]:
    return SuccessResponse(data=await review.list_rounds(session, ctx, execution_id, item_id))


@router.post("/{execution_id}/items/{item_id}/recount", response_model=SuccessResponse[AnyItemOut])
async def recount_item(
    execution_id: uuid.UUID,
    item_id: uuid.UUID,
    body: RecountRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[AnyItemOut]:
    return SuccessResponse(data=await recount.request_recount(session, ctx, execution_id, item_id, body))


@router.post("/{execution_id}/recount", response_model=SuccessResponse[list[AnyItemOut]])
async def recount_items(
    execution_id: uuid.UUID, body: BatchRecountRequest, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[AnyItemOut]]:
    """Several items to recount at once, with one reason (all or none)."""
    return SuccessResponse(data=await recount.request_recount_batch(session, ctx, execution_id, body))
