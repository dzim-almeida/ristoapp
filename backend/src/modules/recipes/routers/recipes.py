import asyncio
import uuid
from collections.abc import AsyncGenerator
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Query, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import Response
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from pydantic import Field, TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, PaginationParams, SuccessResponse
from src.modules.auth.public import AdminContext, CurrentContext
from src.modules.recipes import errors
from src.modules.recipes.constants import IMPORT_MAX_BYTES
from src.modules.recipes.dependencies import RecipeWriterContext
from src.modules.recipes.schemas.history import RecipeHistoryEntryOut
from src.modules.recipes.schemas.imports import ImportConfirmOut, ImportPreviewOut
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
    SingleDishPreviewOut,
    SingleDishRequest,
    UpdateRecipeRequest,
    UpdateRecipeStatusRequest,
)
from src.modules.recipes.services import deletion, history, import_template, imports, listing, recipes, single_dish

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
async def recipe_import_template(ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)) -> Response:
    """The approved model with the active lists of the company (Tech-spec 25)."""
    lists = await import_template.load_lists(session, ctx)
    content = await asyncio.to_thread(import_template.build_template, lists)  # CPU: off the event loop
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="modelo-fichas-tecnicas.xlsx"'},
    )


class _ImportTooLarge(MultiPartException):
    pass


async def _limit_upload(stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[bytes, None]:
    size = 0
    async for chunk in stream:
        size += len(chunk)
        if size > IMPORT_MAX_BYTES + 256 * 1024:
            raise _ImportTooLarge("Recipe import exceeds the upload limit.")
        yield chunk


async def _import_form(request: Request, fields: frozenset[str] = frozenset()) -> tuple[bytes, dict[str, str]]:
    """The file and exactly the text `fields` of the form, each once (api-contract §7.1)."""
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise errors.import_request_invalid()
    try:
        form = await MultiPartParser(
            request.headers, _limit_upload(request.stream()), max_files=1, max_fields=3, max_part_size=256 * 1024
        ).parse()
    except _ImportTooLarge:
        raise errors.import_file_too_large() from None
    except MultiPartException:
        raise errors.import_request_invalid() from None
    try:
        sent = form.multi_items()
        file = form.get("file")
        if file is None or file == "":  # the browser sends an empty part when nothing was chosen
            raise errors.import_file_required()
        texts = {name: value for name, value in sent if isinstance(value, str)}
        if not isinstance(file, UploadFile) or texts.keys() != fields or len(sent) != len(fields) + 1:
            raise errors.import_request_invalid()
        return await file.read(IMPORT_MAX_BYTES + 1), texts
    finally:
        await form.close()


@router.post("/recipes/import/preview", response_model=SuccessResponse[ImportPreviewOut])
async def preview_recipe_import(
    request: Request, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ImportPreviewOut]:
    data, _ = await _import_form(request)
    return SuccessResponse(data=await imports.preview(session, ctx, data))


_import_ids = TypeAdapter(list[Annotated[int, Field(strict=True, ge=1)]])


@router.post(
    "/recipes/import/confirm", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[ImportConfirmOut]
)
async def confirm_recipe_import(
    request: Request, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[ImportConfirmOut]:
    data, form = await _import_form(request, frozenset({"file_hash", "ids"}))
    try:
        ids = _import_ids.validate_json(form["ids"])
    except ValidationError:
        raise errors.import_request_invalid() from None
    if len(form["file_hash"]) != 64:
        raise errors.import_request_invalid()
    return SuccessResponse(data=await imports.confirm(session, ctx, data, form["file_hash"], ids))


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


@router.post("/recipes/{recipe_id}/single-dish/preview", response_model=SuccessResponse[SingleDishPreviewOut])
async def preview_single_dish(
    recipe_id: uuid.UUID, payload: SingleDishRequest, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[SingleDishPreviewOut]:
    return SuccessResponse(data=await single_dish.preview_single_dish(session, ctx, recipe_id, payload))


@router.post("/recipes/{recipe_id}/single-dish", response_model=SuccessResponse[RecipeOut])
async def apply_single_dish(
    recipe_id: uuid.UUID, payload: SingleDishRequest, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeOut]:
    return SuccessResponse(data=await single_dish.apply_single_dish(session, ctx, recipe_id, payload))
