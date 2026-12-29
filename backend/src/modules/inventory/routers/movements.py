"""Routes of the stock movements (Transactions 02 to 04): admins and stockists only
(decisions 18 and 32); reversals by admins only (decision 8)."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import AdminContext
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.routers.items import _upload
from src.modules.inventory.schemas.movements import (
    CreateMovementRequest,
    ListMovementsQuery,
    MovementOut,
    MovementsSummaryOut,
    MovementsSummaryQuery,
    ReversalPreviewOut,
    ReversalRequest,
)
from src.modules.inventory.services import movement_imports, movements

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])

_create_movement = TypeAdapter(CreateMovementRequest)
_MOVEMENT_TAGS = frozenset({"purchase", "production_use", "waste", "stock_adjustment"})


def create_movement_body(body: Annotated[dict[str, Any], Body()]) -> CreateMovementRequest:
    """The body discriminated by movement_type. Pydantic puts the tag in the error path
    ("stock_adjustment.unit_price"); the contract names the field alone ("unit_price"), the
    one the screen maps (Transactions 02, revision 2)."""
    try:
        return _create_movement.validate_python(body)
    except ValidationError as exc:
        errors = []
        for error in exc.errors():
            loc = tuple(error["loc"])
            if loc and loc[0] in _MOVEMENT_TAGS:
                loc = loc[1:]
            errors.append({**error, "loc": ("body", *loc)})
        raise RequestValidationError(errors) from None


@router.get("/movements/import/template")
async def movement_import_template(_: InventoryWriterContext) -> Response:
    return Response(movement_imports.template(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="modelo-movimentacoes.csv"'})


@router.post("/movements/import/preview", response_model=SuccessResponse[dict])
async def preview_movement_import(request: Request, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)):
    filename, data, mapping, _, _ = await _upload(request, fields=movement_imports.HEADERS)
    return SuccessResponse(data=await movement_imports.preview(session, ctx, filename, data, mapping))


@router.post("/movements/import/confirm", response_model=SuccessResponse[dict])
async def confirm_movement_import(request: Request, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)):
    filename, data, mapping, fingerprint, lines = await _upload(request, fields=movement_imports.HEADERS)
    return SuccessResponse(data=await movement_imports.confirm(session, ctx, filename, data, mapping, fingerprint, lines))


# Fixed paths before any path with {movement_id}
@router.get("/movements/summary", response_model=SuccessResponse[MovementsSummaryOut])
async def get_summary(
    ctx: InventoryWriterContext,
    query: Annotated[MovementsSummaryQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[MovementsSummaryOut]:
    return SuccessResponse(data=await movements.get_summary(session, ctx, query))


@router.get("/movements", response_model=PaginatedResponse[MovementOut])
async def list_movements(
    ctx: InventoryWriterContext,
    query: Annotated[ListMovementsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[MovementOut]:
    page, total = await movements.list_movements(session, ctx, query)
    return PaginatedResponse.build(page, total, query)


@router.post("/movements", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[MovementOut])
async def create_movement(
    ctx: InventoryWriterContext,  # before the body: the role is refused first
    payload: Annotated[CreateMovementRequest, Depends(create_movement_body)],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[MovementOut]:
    return SuccessResponse(data=await movements.create_movement(session, ctx, payload))


@router.get("/movements/{movement_id}/reversal/preview", response_model=SuccessResponse[ReversalPreviewOut])
async def preview_reversal(
    movement_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ReversalPreviewOut]:
    return SuccessResponse(data=await movements.preview_reversal(session, ctx, movement_id))


# Only admins reverse, with their own password (decisions 8 and 9)
@router.post(
    "/movements/{movement_id}/reversal",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[MovementOut],
)
async def reverse_movement(
    movement_id: uuid.UUID,
    payload: ReversalRequest,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[MovementOut]:
    return SuccessResponse(data=await movements.reverse_movement(session, ctx, movement_id, payload))
