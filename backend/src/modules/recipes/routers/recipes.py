import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Query, status
from fastapi.exceptions import RequestValidationError
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import CurrentContext
from src.modules.recipes.dependencies import RecipeWriterContext
from src.modules.recipes.schemas.recipes import (
    CreateRecipeRequest,
    ListRecipesQuery,
    RecipeByItemOut,
    RecipeCostingOut,
    RecipeCostingRequest,
    RecipeDefaultsOut,
    RecipeListOut,
    RecipeOut,
    RecipesSummaryOut,
    RecipesSummaryQuery,
    RecipeUsagesOut,
    UpdateRecipeRequest,
    UpdateRecipeStatusRequest,
)
from src.modules.recipes.services import defaults, listing, recipes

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


# Fixed paths before any path with {recipe_id}
@router.get("/recipes/summary", response_model=SuccessResponse[RecipesSummaryOut])
async def get_summary(
    ctx: CurrentContext,
    _: Annotated[RecipesSummaryQuery, Query()],
    session: AsyncSession = Depends(get_db),
) -> SuccessResponse[RecipesSummaryOut]:
    return SuccessResponse(data=await listing.get_summary(session, ctx))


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


@router.get("/recipes/defaults", response_model=SuccessResponse[RecipeDefaultsOut])
async def get_recipe_defaults(
    ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeDefaultsOut]:
    """Before /recipes/{recipe_id}: "defaults" is never read as an id (Tech-spec 17)."""
    return SuccessResponse(data=await defaults.get_recipe_defaults(session, ctx))


@router.get("/recipes/serving-containers", response_model=SuccessResponse[list[str]])
async def list_serving_containers(
    ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[str]]:
    return SuccessResponse(data=await recipes.list_serving_containers(session, ctx))


@router.get("/recipes/{recipe_id}", response_model=SuccessResponse[RecipeOut])
async def get_recipe(
    recipe_id: uuid.UUID, ctx: CurrentContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeOut]:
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


@router.get("/recipes/{recipe_id}/usages", response_model=SuccessResponse[RecipeUsagesOut])
async def recipe_usages(
    recipe_id: uuid.UUID, ctx: RecipeWriterContext, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[RecipeUsagesOut]:
    return SuccessResponse(data=await recipes.recipe_usages(session, ctx, recipe_id))
