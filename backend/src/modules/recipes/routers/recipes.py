import json
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.errors import BadRequestError
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.recipes.dependencies import RecipeWriterContext
from src.modules.recipes.schemas.history import RecipeHistoryEntryOut
from src.modules.recipes.schemas.recipes import (
    CreateRecipeRequest,
    ListRecipesQuery,
    RecipeByItemOut,
    RecipeCookOut,
    RecipeCostingOut,
    RecipeCostingRequest,
    RecipeListOut,
    RecipeOut,
    RecipesSummaryOut,
    RecipesSummaryQuery,
    RecipeUsagesOut,
    UpdateRecipeRequest,
    UpdateRecipeStatusRequest,
)
from src.modules.recipes.services import deletion, history, imports, listing, recipes

# The resource "recipe" of the module recipes: /api/v1/recipes/recipes (Tech-spec 03 §4)
router = APIRouter(prefix="/api/v1/recipes", tags=["recipes"])

_create_recipe = TypeAdapter(CreateRecipeRequest)
_RECIPE_TAGS = frozenset({"final_dish", "sub_recipe"})


def create_recipe_body(body: Annotated[dict[str, Any], Body()]) -> CreateRecipeRequest:
    """The body discriminated by recipe_type. Pydantic puts the tag in the error path
    ("sub_recipe.name"); the contract names the field alone ("name"), the one the screen
    maps (as create_movement_body, Transactions 02 revision 2)."""
    try:
        return _create_recipe.validate_python(body)
    except ValidationError as exc:
        errors = []
        for error in exc.errors():
            loc = tuple(error["loc"])
            if loc and loc[0] in _RECIPE_TAGS:
                loc = loc[1:]
            errors.append({**error, "loc": ("body", *loc)})
        raise RequestValidationError(errors) from None


@router.post("/recipes", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[RecipeOut])
async def create_recipe(
    payload: Annotated[CreateRecipeRequest, Depends(create_recipe_body)],
    ctx: RecipeWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipeOut]:
    return SuccessResponse(data=await recipes.create_recipe(session, ctx, payload))


@router.get("/recipes", response_model=PaginatedResponse[RecipeListOut])
async def list_recipes(
    ctx: CurrentContext,
    query: Annotated[ListRecipesQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[RecipeListOut]:
    items, total = await listing.list_recipes(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/recipes/import/template")
async def recipe_import_template(_: RecipeWriterContext) -> Response:
    return Response(imports.template(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="modelo-ficha-tecnica.xlsx"'})


class _ImportTooLarge(MultiPartException):
    pass


async def _limit_upload(stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[bytes, None]:
    size = 0
    async for chunk in stream:
        size += len(chunk)
        if size > imports.MAX_BYTES + 256 * 1024:
            raise _ImportTooLarge("Recipe import exceeds the upload limit.")
        yield chunk


async def _import_upload(request: Request) -> tuple[str, bytes, dict[str, str], str | None, list[int]]:
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise BadRequestError(message="Envie o arquivo usando o formulário de importação.")
    try:
        form = await MultiPartParser(
            request.headers, _limit_upload(request.stream()), max_files=1, max_fields=3, max_part_size=256 * 1024,
        ).parse()
    except _ImportTooLarge:
        raise imports.FileErrors().import_file_too_large() from None
    except MultiPartException:
        raise BadRequestError(message="Envio de ficha técnica inválido.") from None
    try:
        file = form.get("file")
        if not isinstance(file, UploadFile):
            raise BadRequestError(message="Selecione um arquivo Excel.")
        mapping = json.loads(str(form.get("mapping", "{}")))
        ids = json.loads(str(form.get("ids", "[]")))
        fingerprint = form.get("file_hash")
        if fingerprint is not None and (not isinstance(fingerprint, str) or len(fingerprint) != 64):
            raise ValueError
        if not isinstance(mapping, dict) or any(key not in imports.FIELDS or not isinstance(value, str)
                                                for key, value in mapping.items()):
            raise ValueError
        if not isinstance(ids, list) or any(type(value) is not int or value < 1 for value in ids):
            raise ValueError
        return file.filename or "", await file.read(imports.MAX_BYTES + 1), mapping, fingerprint, ids
    except (TypeError, ValueError):
        raise BadRequestError(message="Associação ou seleção inválida.") from None
    finally:
        await form.close()


@router.post("/recipes/import/preview", response_model=SuccessResponse[dict])
async def preview_recipe_import(request: Request, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)):
    name, data, mapping, _, _ = await _import_upload(request)
    result, _ = await imports.preview(session, ctx, name, data, mapping)
    return SuccessResponse(data=result)


@router.post("/recipes/import/confirm", response_model=SuccessResponse[dict])
async def confirm_recipe_import(request: Request, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)):
    name, data, mapping, fingerprint, ids = await _import_upload(request)
    return SuccessResponse(data=await imports.confirm(session, ctx, name, data, mapping, fingerprint, ids))


# Fixed paths before any path with {recipe_id}
@router.get("/recipes/summary", response_model=SuccessResponse[RecipesSummaryOut])
async def get_summary(
    ctx: CurrentContext,
    query: Annotated[RecipesSummaryQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipesSummaryOut]:
    return SuccessResponse(data=await listing.get_summary(session, ctx, query))


@router.get("/recipes/by-item/{item_id}", response_model=SuccessResponse[RecipeByItemOut])
async def get_by_item(
    item_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeByItemOut]:
    return SuccessResponse(data=await listing.get_by_item(session, ctx, item_id))


@router.post("/recipes/costing", response_model=SuccessResponse[RecipeCostingOut])
async def costing_preview(
    payload: RecipeCostingRequest, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeCostingOut]:
    return SuccessResponse(data=await recipes.costing_preview(session, ctx, payload))


@router.get("/recipes/serving-containers", response_model=SuccessResponse[list[str]])
async def list_serving_containers(
    ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[str]]:
    return SuccessResponse(data=await recipes.list_serving_containers(session, ctx))


@router.get("/recipes/{recipe_id}", response_model=SuccessResponse[RecipeOut | RecipeCookOut])
async def get_recipe(
    recipe_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeOut | RecipeCookOut]:
    return SuccessResponse(data=await recipes.get_recipe_out(session, ctx, recipe_id))


@router.patch("/recipes/{recipe_id}", response_model=SuccessResponse[RecipeOut])
async def update_recipe(
    recipe_id: uuid.UUID,
    payload: UpdateRecipeRequest,
    ctx: RecipeWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipeOut]:
    return SuccessResponse(data=await recipes.update_recipe(session, ctx, recipe_id, payload))


@router.patch("/recipes/{recipe_id}/status", response_model=SuccessResponse[RecipeOut])
async def set_recipe_status(
    recipe_id: uuid.UUID,
    payload: UpdateRecipeStatusRequest,
    ctx: RecipeWriterContext,
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipeOut]:
    return SuccessResponse(data=await recipes.set_recipe_status(session, ctx, recipe_id, payload))


@router.delete("/recipes/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_recipe(
    recipe_id: uuid.UUID, ctx: AdminContext, session: AsyncSession = Depends(get_db)
) -> Response:
    await deletion.delete_recipe(session, ctx, recipe_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Admin and stockist: the entries have values in R$
@router.get("/recipes/{recipe_id}/history", response_model=PaginatedResponse[RecipeHistoryEntryOut])
async def recipe_history(
    recipe_id: uuid.UUID,
    ctx: RecipeWriterContext,
    query: Annotated[PaginationParams, Query()],
    session: AsyncSession = Depends(get_db),
) -> PaginatedResponse[RecipeHistoryEntryOut]:
    items, total = await history.list_history(session, ctx, recipe_id, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/recipes/{recipe_id}/usages", response_model=SuccessResponse[RecipeUsagesOut])
async def recipe_usages(
    recipe_id: uuid.UUID, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeUsagesOut]:
    return SuccessResponse(data=await recipes.recipe_usages(session, ctx, recipe_id))
