import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.suppliers import (
    CreateSupplierRequest,
    ListSuppliersQuery,
    SupplierListOut,
    SupplierOut,
    UpdateSupplierRequest,
)
from src.modules.inventory.services import suppliers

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
