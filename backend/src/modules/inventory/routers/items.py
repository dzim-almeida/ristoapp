import json
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.inventory import errors
from src.modules.inventory.dependencies import InventoryWriterContext
from src.modules.inventory.schemas.history import HistoryEntryOut
from src.modules.inventory.schemas.items import (
    CostAdjustmentRequest,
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
from src.modules.inventory.schemas.unit_change import (
    UnitChangedOut,
    UnitChangeIn,
    UnitChangePreviewIn,
    UnitChangePreviewOut,
)
from src.modules.inventory.services import cost_adjustment, history, items, unit_change
from src.modules.inventory.services import imports as item_imports

# Reads for every role (cooks without values in R$); writes for admins and stockists (decision 16)
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


async def _limited(stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[bytes, None]:
    total = 0
    async for chunk in stream:
        total += len(chunk)
        if total > item_imports.MAX_BYTES + 64 * 1024:
            raise errors.import_file_too_large()
        yield chunk


async def _upload(request: Request, *, fields=item_imports.FIELDS) -> tuple[str, bytes, dict[str, str], str | None, list[int] | None]:
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise errors.import_file_unsupported()
    try:
        form = await MultiPartParser(request.headers, _limited(request.stream()), max_files=1, max_fields=4).parse()
    except MultiPartException:
        raise errors.import_file_unsupported("Formulário de importação inválido.") from None
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise errors.import_file_unsupported("Selecione um arquivo.")
        data = await file.read()
        if len(data) > item_imports.MAX_BYTES:
            raise errors.import_file_too_large()
        try:
            mapping = json.loads(str(form.get("mapping") or "{}"))
            lines = json.loads(str(form.get("lines"))) if form.get("lines") is not None else None
        except (ValueError, TypeError):
            raise errors.import_selection("Dados de importação inválidos.") from None
        if not isinstance(mapping, dict) or any(
            k not in fields or not isinstance(v, str) for k, v in mapping.items()
        ):
            raise errors.import_headers("Associação de colunas inválida.")
        if lines is not None and (not isinstance(lines, list) or any(type(n) is not int or n < 2 for n in lines)):
            raise errors.import_selection("Linhas selecionadas inválidas.")
        file_hash = form.get("file_hash")
        if file_hash is not None and (not isinstance(file_hash, str) or len(file_hash) != 64):
            raise errors.import_selection("Identificação do arquivo inválida.")
        return file.filename or "", data, mapping, file_hash, lines
    finally:
        await form.close()


IMPORT_OPENAPI = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["file"],
                    "properties": {
                        "file": {"type": "string", "format": "binary"},
                        "mapping": {"type": "string"},
                        "file_hash": {"type": "string"},
                        "lines": {"type": "string"},
                    },
                }
            }
        },
    }
}


@router.get("/items", response_model=PaginatedResponse[ItemListOut | ItemCookOut])
async def list_items(
    ctx: CurrentContext,
    query: Annotated[ListItemsQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[ItemListOut | ItemCookOut]:
    page, total = await items.list_items(session, ctx, query)
    return PaginatedResponse.build(page, total, query)


# Static paths come before any /items/{item_id} route
@router.get("/items/import/template")
async def import_template(ctx: InventoryWriterContext) -> StreamingResponse:
    return StreamingResponse(
        iter([item_imports.template()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="modelo-insumos.csv"'},
    )


@router.post("/items/import/preview", response_model=SuccessResponse[dict], openapi_extra=IMPORT_OPENAPI)
async def preview_import(
    request: Request, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[dict]:
    name, data, mapping, _, _ = await _upload(request)
    result = await item_imports.preview(session, ctx, name, data, mapping)
    return SuccessResponse(data=item_imports.public_preview(result))


@router.post("/items/import/confirm", response_model=SuccessResponse[dict], openapi_extra=IMPORT_OPENAPI)
async def confirm_import(
    request: Request, ctx: InventoryWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[dict]:
    name, data, mapping, file_hash, lines = await _upload(request)
    if file_hash is None or lines is None:
        raise errors.import_selection("Faça a prévia antes de confirmar.")
    return SuccessResponse(data=await item_imports.confirm(session, ctx, name, data, mapping, file_hash, lines))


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


@router.post("/items/{item_id}/unit-change/preview", response_model=SuccessResponse[UnitChangePreviewOut])
async def preview_unit_change(
    item_id: uuid.UUID,
    payload: UnitChangePreviewIn,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[UnitChangePreviewOut]:
    """Inventory 63: what the change of the unit will do, for the person to check. Writes nothing."""
    return SuccessResponse(data=await unit_change.preview_unit_change(session, ctx, item_id, payload))


@router.post(
    "/items/{item_id}/unit-change",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[UnitChangedOut],
)
async def change_unit(
    item_id: uuid.UUID,
    payload: UnitChangeIn,
    ctx: AdminContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[UnitChangedOut]:
    """Inventory 63: a new item in the new unit takes the place of this one; admins, with the password."""
    return SuccessResponse(data=await unit_change.change_unit(session, ctx, item_id, payload))


@router.post("/items/{item_id}/cost-adjustment", response_model=SuccessResponse[ItemOut])
async def adjust_item_cost(
    item_id: uuid.UUID,
    payload: CostAdjustmentRequest,
    ctx: InventoryWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[ItemOut]:
    """Inventory 60: a new average cost by hand, with a reason; admins and stockists."""
    return SuccessResponse(data=await cost_adjustment.adjust_cost(session, ctx, item_id, payload))
