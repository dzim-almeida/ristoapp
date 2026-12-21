import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.purchasing.dependencies import PurchasingContext
from src.modules.purchasing.schemas.purchases import PurchaseOut
from src.modules.purchasing.schemas.receipts import (
    CancelReceiptRequest,
    ClosePurchaseRequest,
    CorrectReceiptRequest,
    ReceiveDeliveryRequest,
)
from src.modules.purchasing.services import receipts

# The delivery and "Concluir compra" are the admin's and the stockist's; cancelling a receipt and
# correcting its value are the admin's, with the password (decisions 3 and 16)
router = APIRouter(prefix="/api/v1/purchasing", tags=["purchasing"])


@router.post(
    "/purchases/{purchase_id}/deliveries", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[PurchaseOut]
)
async def receive_delivery(
    purchase_id: uuid.UUID,
    payload: ReceiveDeliveryRequest,
    ctx: PurchasingContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await receipts.receive_delivery(session, ctx, purchase_id, payload))


@router.post("/purchases/{purchase_id}/items/{purchase_item_id}/cancel-receipt", response_model=SuccessResponse[PurchaseOut])
async def cancel_receipt(
    purchase_id: uuid.UUID,
    purchase_item_id: uuid.UUID,
    payload: CancelReceiptRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await receipts.cancel_receipt(session, ctx, purchase_id, purchase_item_id, payload))


@router.post(
    "/purchases/{purchase_id}/items/{purchase_item_id}/correct",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[PurchaseOut],
)
async def correct_receipt(
    purchase_id: uuid.UUID,
    purchase_item_id: uuid.UUID,
    payload: CorrectReceiptRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await receipts.correct_receipt(session, ctx, purchase_id, purchase_item_id, payload))


@router.post("/purchases/{purchase_id}/close", response_model=SuccessResponse[PurchaseOut])
async def close_purchase(
    purchase_id: uuid.UUID,
    payload: ClosePurchaseRequest,
    ctx: PurchasingContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[PurchaseOut]:
    return SuccessResponse(data=await receipts.close_purchase(session, ctx, purchase_id, payload))
