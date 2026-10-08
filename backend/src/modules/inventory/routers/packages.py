import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import SuccessResponse
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.items import ItemOut
from src.modules.inventory.schemas.packages import (
    CreatePackageRequest,
    UpdatePackageRequest,
    UpdatePackageStatusRequest,
)
from src.modules.inventory.services import packages

# Packages of an item: admins and stockists (decision 16). Answers carry the whole item,
# so the detail screen refreshes stock, packages and in_use at once (Inventory 04 D9).
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.post(
    "/items/{item_id}/packages", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ItemOut]
)
async def create_package(
    item_id: uuid.UUID,
    payload: CreatePackageRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(data=await packages.create_package(session, ctx, item_id, payload))


@router.patch("/items/{item_id}/packages/{package_id}", response_model=SuccessResponse[ItemOut])
async def update_package(
    item_id: uuid.UUID,
    package_id: uuid.UUID,
    payload: UpdatePackageRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(data=await packages.update_package(session, ctx, item_id, package_id, payload))


@router.patch("/items/{item_id}/packages/{package_id}/status", response_model=SuccessResponse[ItemOut])
async def set_package_status(
    item_id: uuid.UUID,
    package_id: uuid.UUID,
    payload: UpdatePackageStatusRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemOut]:
    return SuccessResponse(
        data=await packages.set_package_status(session, ctx, item_id, package_id, payload)
    )


@router.delete("/items/{item_id}/packages/{package_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_package(
    item_id: uuid.UUID,
    package_id: uuid.UUID,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> Response:
    await packages.delete_package(session, ctx, item_id, package_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
