import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.suppliers import (
    CreateSupplierRequest,
    ItemSupplierOut,
    LinkSupplierItemRequest,
    ListSupplierItemsQuery,
    ListSuppliersQuery,
    SupplierItemOptionOut,
    SupplierItemOptionsQuery,
    SupplierItemOut,
    SupplierListOut,
    SupplierOut,
    SupplierPriceRequest,
    UpdateSupplierRequest,
)
from src.modules.inventory.services import supplier_items, suppliers

# Admin and stockist on every route; the cook has no access to purchasing (decision 3)
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.get("/suppliers", response_model=PaginatedResponse[SupplierListOut])
async def list_suppliers(
    ctx: InventoryWriterContext,
    query: Annotated[ListSuppliersQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[SupplierListOut]:
    items, total = await suppliers.list_suppliers(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.post("/suppliers", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[SupplierOut])
async def create_supplier(
    payload: CreateSupplierRequest, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SupplierOut]:
    return SuccessResponse(data=await suppliers.create_supplier(session, ctx, payload))


@router.get("/suppliers/{supplier_id}", response_model=SuccessResponse[SupplierOut])
async def get_supplier(
    supplier_id: uuid.UUID, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SupplierOut]:
    return SuccessResponse(data=await suppliers.get_supplier_out(session, ctx, supplier_id))


@router.patch("/suppliers/{supplier_id}", response_model=SuccessResponse[SupplierOut])
async def save_supplier(
    supplier_id: uuid.UUID,
    payload: UpdateSupplierRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[SupplierOut]:
    return SuccessResponse(data=await suppliers.save_supplier(session, ctx, supplier_id, payload))


# --- links and prices (Inventory 53). Static paths before the {item_id} ones -----------------------


@router.get("/suppliers/{supplier_id}/items", response_model=PaginatedResponse[SupplierItemOut])
async def list_supplier_items(
    supplier_id: uuid.UUID,
    ctx: InventoryWriterContext,
    query: Annotated[ListSupplierItemsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[SupplierItemOut]:
    items, total = await supplier_items.list_supplier_items(session, ctx, supplier_id, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/suppliers/{supplier_id}/item-options", response_model=SuccessResponse[list[SupplierItemOptionOut]])
async def list_item_options(
    supplier_id: uuid.UUID,
    ctx: InventoryWriterContext,
    query: Annotated[SupplierItemOptionsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[list[SupplierItemOptionOut]]:
    return SuccessResponse(data=await supplier_items.list_item_options(session, ctx, supplier_id, query))


@router.post(
    "/suppliers/{supplier_id}/items", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[SupplierItemOut]
)
async def link_item(
    supplier_id: uuid.UUID,
    payload: LinkSupplierItemRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[SupplierItemOut]:
    return SuccessResponse(data=await supplier_items.link_item(session, ctx, supplier_id, payload))


@router.patch("/suppliers/{supplier_id}/items/{item_id}", response_model=SuccessResponse[SupplierItemOut])
async def set_item_price(
    supplier_id: uuid.UUID,
    item_id: uuid.UUID,
    payload: SupplierPriceRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[SupplierItemOut]:
    return SuccessResponse(data=await supplier_items.set_price(session, ctx, supplier_id, item_id, payload))


@router.delete("/suppliers/{supplier_id}/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_item(
    supplier_id: uuid.UUID, item_id: uuid.UUID, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await supplier_items.unlink_item(session, ctx, supplier_id, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/items/{item_id}/suppliers", response_model=SuccessResponse[list[ItemSupplierOut]])
async def list_item_suppliers(
    item_id: uuid.UUID, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[ItemSupplierOut]]:
    return SuccessResponse(data=await supplier_items.list_item_suppliers(session, ctx, item_id))
