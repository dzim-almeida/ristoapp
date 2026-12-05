"""Reads of the shared device (Operational 03; decisions 8, 9 and 51).

Each route mirrors the app route of the same path, with the same query and the same answer, and
calls the other module's public.py with the device's cook profile. The app routes never accept
the device cookie (decision 52)."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.session import get_db
from src.core.schemas import PaginatedResponse, SuccessResponse
from src.modules.auth.public import verify_origin
from src.modules.inventory import public as inventory
from src.modules.operational.dependencies import DeviceContext, DeviceReadCtx
from src.modules.operational.constants import DEVICE_MOVEMENTS_WINDOW
from src.modules.operational.schemas import DeviceMovementsQuery, OperatorOut
from src.modules.operational.services import operators
from src.modules.production import public as production
from src.modules.recipes import public as recipes

router = APIRouter(prefix="/api/v1/operational", tags=["operational"])


@router.get("/operators", response_model=SuccessResponse[list[OperatorOut]])
async def list_operators(device: DeviceContext, session: AsyncSession = Depends(get_db)) -> SuccessResponse[list[OperatorOut]]:
    """Cooks with a PIN, in the LIFO order of this device (decisions 22 and 44)."""
    return SuccessResponse(data=await operators.list_operators(session, device))


# --- production (fixed paths before /{order_id}) ------------------------------------------------------


@router.get("/production/orders", response_model=PaginatedResponse[production.OrderListOut])
async def list_orders(
    ctx: DeviceReadCtx, query: Annotated[production.OrdersQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[production.OrderListOut]:
    orders, total = await production.list_orders(session, ctx, query)
    return PaginatedResponse.build(orders, total, query)


@router.get("/production/orders/summary", response_model=SuccessResponse[production.OrdersSummaryOut])
async def orders_summary(
    ctx: DeviceReadCtx, query: Annotated[production.OrdersSummaryQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[production.OrdersSummaryOut]:
    return SuccessResponse(data=await production.get_orders_summary(session, ctx, query))


@router.post(
    "/production/orders/preview",
    response_model=SuccessResponse[production.OrderPreviewOut],
    dependencies=[Depends(verify_origin)],
)
async def preview_orders(
    payload: production.OrderSelectionRequest, ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[production.OrderPreviewOut]:
    """A read with a body: no lock and no write."""
    return SuccessResponse(data=await production.preview_orders(session, ctx, payload))


@router.get("/production/orders/{order_id}", response_model=SuccessResponse[production.AnyOrderOut])
async def get_order(
    order_id: uuid.UUID, ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[production.AnyOrderOut]:
    return SuccessResponse(data=await production.get_order_out(session, ctx, order_id))


# --- lots (fixed paths before /{lot_id}) -----------------------------------------------------------------


@router.get("/inventory/lots", response_model=PaginatedResponse[inventory.LotCookListOut])
async def list_lots(
    ctx: DeviceReadCtx, query: Annotated[inventory.ListLotsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[inventory.LotCookListOut]:
    items, total = await inventory.list_lots(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/inventory/lots/summary", response_model=SuccessResponse[inventory.LotsSummaryOut])
async def lots_summary(ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)) -> SuccessResponse[inventory.LotsSummaryOut]:
    return SuccessResponse(data=await inventory.get_lots_summary(session, ctx))


@router.get("/inventory/lots/by-code", response_model=SuccessResponse[inventory.LotCookOut])
async def lot_by_code(
    ctx: DeviceReadCtx, query: Annotated[inventory.LotByCodeQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[inventory.LotCookOut]:
    return SuccessResponse(data=await inventory.get_lot_by_code_out(session, ctx, query.code))


@router.get("/inventory/lots/{lot_id}", response_model=SuccessResponse[inventory.LotCookOut])
async def get_lot(lot_id: uuid.UUID, ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)) -> SuccessResponse[inventory.LotCookOut]:
    return SuccessResponse(data=await inventory.get_lot_out(session, ctx, lot_id))


@router.get("/inventory/lots/{lot_id}/labels", response_model=SuccessResponse[inventory.LotLabelsOut])
async def lot_labels(
    lot_id: uuid.UUID, ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[inventory.LotLabelsOut]:
    return SuccessResponse(data=await inventory.get_lot_labels(session, ctx, lot_id))


@router.get("/inventory/lots/{lot_id}/inputs", response_model=SuccessResponse[list[inventory.LotInputOut]])
async def lot_inputs(
    lot_id: uuid.UUID, ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[inventory.LotInputOut]]:
    return SuccessResponse(data=await inventory.list_lot_inputs(session, ctx, lot_id))


# --- labels, movements and the items the cook reads (Operational 09) -----------------------------------


@router.get("/inventory/labels", response_model=SuccessResponse[inventory.LabelInfoOut])
async def get_label(
    ctx: DeviceReadCtx, query: Annotated[inventory.LabelQuery, Query()], session: AsyncSession = Depends(get_db)
) -> SuccessResponse[inventory.LabelInfoOut]:
    """What a label is now, before it enters the list of the dialog: reading it writes nothing (141)."""
    return SuccessResponse(data=await inventory.get_label(session, ctx, query))


@router.get("/inventory/kitchen-movements", response_model=PaginatedResponse[inventory.KitchenMovementOut])
async def kitchen_movements(
    ctx: DeviceReadCtx, query: Annotated[DeviceMovementsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[inventory.KitchenMovementOut]:
    """Every cook's actions of the last 12 hours, without PIN (count decision 126)."""
    since = datetime.now(UTC) - DEVICE_MOVEMENTS_WINDOW
    page, total = await inventory.list_kitchen_movements(session, ctx, since=since, params=query, actor_name=query.actor_name)
    return PaginatedResponse.build(page, total, query)


@router.get("/inventory/items", response_model=PaginatedResponse[inventory.ItemCookOut])
async def list_items(
    ctx: DeviceReadCtx, query: Annotated[inventory.ListItemsQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[inventory.ItemCookOut]:
    page, total = await inventory.list_items(session, ctx, query)
    return PaginatedResponse.build(page, total, query)


@router.get("/inventory/categories/options", response_model=SuccessResponse[list[inventory.CategoryOptionOut]])
async def inventory_category_options(
    ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[inventory.CategoryOptionOut]]:
    return SuccessResponse(data=await inventory.list_category_options(session, ctx))


# --- recipes (read only, decision 35) ------------------------------------------------------------------


@router.get("/recipes/recipes", response_model=PaginatedResponse[recipes.RecipeListOut])
async def list_recipes(
    ctx: DeviceReadCtx, query: Annotated[recipes.ListRecipesQuery, Query()], session: AsyncSession = Depends(get_db)
) -> PaginatedResponse[recipes.RecipeListOut]:
    items, total = await recipes.list_recipes(session, ctx, query)
    return PaginatedResponse.build(items, total, query)


@router.get("/recipes/recipes/{recipe_id}", response_model=SuccessResponse[recipes.RecipeOut | recipes.RecipeCookOut])
async def get_recipe(
    recipe_id: uuid.UUID, ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[recipes.RecipeOut | recipes.RecipeCookOut]:
    return SuccessResponse(data=await recipes.get_recipe_out(session, ctx, recipe_id))


@router.get("/recipes/categories/options", response_model=SuccessResponse[list[recipes.RecipeCategoryOptionOut]])
async def recipe_category_options(
    ctx: DeviceReadCtx, session: AsyncSession = Depends(get_db)
) -> SuccessResponse[list[recipes.RecipeCategoryOptionOut]]:
    return SuccessResponse(data=await recipes.list_recipe_category_options(session, ctx))
