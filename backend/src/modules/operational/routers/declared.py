"""Writes of the device without PIN, with a declared cook (Operational 04; decisions 42, 46, 50).

The body is the app's plus operator_id; the answer is the app's. The business rules are the
other module's, unchanged (decision 28)."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.auth.public import verify_origin
from src.modules.inventory import public as inventory
from src.modules.operational.dependencies import DeviceContext
from src.modules.operational.schemas import (
    DeclaredLabelPrintRequest,
    DeclaredOrderSelectionRequest,
    DeclaredReturnRequest,
    DeclaredSeparateRequest,
)
from src.modules.operational.services import actions
from src.modules.production import public as production

# Every write of the device checks the origin, as the cookie routes of the auth (decision 38)
router = APIRouter(prefix="/api/v1/operational", tags=["operational"], dependencies=[Depends(verify_origin)])


@router.post(
    "/production/orders",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[list[production.CreatedOrderOut]],
)
async def open_orders(
    payload: DeclaredOrderSelectionRequest, device: DeviceContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[production.CreatedOrderOut]]:
    """Opening, one order per recipe: the declared cook is the author (decisions 13 and 47)."""
    author = await actions.declared(
        session, device, payload.operator_id, "open_orders", recipe_ids=[line.recipe_id for line in payload.lines]
    )
    created = await production.open_orders(session, author.security, payload, device_id=author.device_id)
    return SuccessResponse(data=created)


@router.post(
    "/inventory/separations",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[inventory.SeparationResultOut],
)
async def separate(
    payload: DeclaredSeparateRequest, device: DeviceContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[inventory.SeparationResultOut]:
    """Each QR reading is one call, with the cook declared in the dialog (decisions 42 and 46)."""
    author = await actions.declared(
        session,
        device,
        payload.operator_id,
        "separate",
        lot_id=payload.lot_id,
        item_id=payload.item_id,
        portion_numbers=payload.portion_numbers,
    )
    return SuccessResponse(data=await inventory.separate(session, author.security, payload))


@router.post(
    "/inventory/separations/returns",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[inventory.ReturnResultOut],
)
async def return_separated(
    payload: DeclaredReturnRequest, device: DeviceContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[inventory.ReturnResultOut]:
    author = await actions.declared(
        session,
        device,
        payload.operator_id,
        "return",
        lot_id=payload.lot_id,
        item_id=payload.item_id,
        portion_ids=[portion.portion_id for portion in payload.portions] if payload.portions else None,
    )
    return SuccessResponse(data=await inventory.return_separated(session, author.security, payload))


@router.post(
    "/inventory/lots/{lot_id}/label-prints",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[inventory.LotLabelsOut],
)
async def register_label_prints(
    lot_id: uuid.UUID, payload: DeclaredLabelPrintRequest, device: DeviceContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[inventory.LotLabelsOut]:
    author = await actions.declared(
        session, device, payload.operator_id, "label_prints", lot_id=lot_id, portion_ids=payload.portion_ids
    )
    return SuccessResponse(data=await inventory.register_label_prints(session, author.security, lot_id, payload))
